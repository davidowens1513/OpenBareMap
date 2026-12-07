#!/usr/bin/env python3
"""Build and publish one complete iOS, Android and Garmin ZIP for every map set."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import zipfile

from map_sets import MAP_SETS, MAP_SET_PACKAGE_VERSION
from openbaremap import ROOT, digest, write


PUBLIC = 'https://downloads.appsbyonzy.dev/'
REMOTE = 'r2:baregps-production-assets/'
OUTPUT = ROOT / 'work/map-sets-publication'
MANIFEST = ROOT / 'distribution/map-sets-v1.json'
ASSET_INVENTORY = ROOT / 'distribution/r2-assets.json'
PLATFORMS = {'ios': 'iOS', 'android': 'Android', 'garmin': 'Garmin'}
CHUNK = 4 * 1024 * 1024
STAMP = (2026, 12, 7, 0, 0, 0)


def zip_info(name):
    info = zipfile.ZipInfo(name, date_time=STAMP)
    info.compress_type = zipfile.ZIP_STORED
    info.external_attr = 0o100644 << 16
    return info


def local_candidates(region, platform, filename, declared=None):
    if declared:
        yield ROOT / declared
    if platform == 'garmin':
        yield ROOT / 'regions' / region / 'garmin/dist' / filename
        if region == 'ireland':
            yield ROOT / 'garmin/dist' / filename
    for pattern in (
        f'work/*/kits/{region}/{platform}/{filename}',
        f'work/*/{region}/{platform}/{filename}',
        f'work/*/app-bundles-v1/{region}/{platform}/{filename}',
    ):
        yield from ROOT.glob(pattern)


def checked_local(candidates, expected_bytes, expected_sha):
    for path in candidates:
        if not path.is_file() or path.stat().st_size != expected_bytes:
            continue
        if digest(path) == expected_sha:
            return path
    return None


def sources_for(item, platform, app_catalogue):
    for region in item['members']:
        if platform in ('ios', 'android'):
            source = app_catalogue[region][platform]
            url = source['url']
            filename = Path(urlsplit(url).path).name
            local = checked_local(
                local_candidates(region, platform, filename, source.get('localPath')),
                source['bytes'], source['sha256'],
            )
            yield {
                'region': region, 'name': filename, 'url': url, 'local': local,
                'bytes': source['bytes'], 'sha256': source['sha256'],
            }
            continue

        manifest_path = ROOT / 'distribution/app-bundles-v1/garmin' / region / 'manifest.json'
        source = json.loads(manifest_path.read_text())
        image_url = source.get('downloadURL', source['url'])
        image_name = Path(urlsplit(image_url).path).name
        image_local = checked_local(
            local_candidates(region, 'garmin', image_name), source['bytes'], source['imageSHA256'],
        )
        yield {
            'region': region, 'name': image_name, 'url': image_url, 'local': image_local,
            'bytes': source['bytes'], 'sha256': source['imageSHA256'],
        }
        guide_name = region + '-instructions.txt'
        guide_url = source['instructionsURL']
        guide_candidates = [ROOT / 'regions' / region / 'garmin/dist/INSTALL.txt']
        guide_candidates.extend(local_candidates(region, 'garmin', 'instructions.txt'))
        guide_local = None
        for path in guide_candidates:
            if path.is_file() and digest(path) == source['instructionsSHA256']:
                guide_local = path
                break
        yield {
            'region': region, 'name': guide_name, 'url': guide_url, 'local': guide_local,
            'bytes': guide_local.stat().st_size if guide_local else None,
            'sha256': source['instructionsSHA256'],
        }


def copy_source(source, destination):
    sha = hashlib.sha256()
    total = 0
    if source['local']:
        stream = source['local'].open('rb')
        origin = str(source['local'].relative_to(ROOT))
    else:
        stream = urlopen(Request(source['url'], headers={'User-Agent': 'OpenBareMap publisher'}), timeout=300)
        origin = source['url']
    with stream:
        while chunk := stream.read(CHUNK):
            destination.write(chunk)
            sha.update(chunk)
            total += len(chunk)
    if source['bytes'] is not None and total != source['bytes']:
        raise ValueError(f'Unexpected byte count for {source["name"]}: {total}')
    if sha.hexdigest() != source['sha256']:
        raise ValueError(f'Checksum mismatch for {source["name"]}')
    print(f'  added {source["name"]} from {origin}', flush=True)


def readme(item, platform):
    members = '\n'.join(f'{index}. {region}' for index, region in enumerate(item['members'], 1))
    instructions = {
        'ios': 'Each enclosed ZIP is a ready-made iOS integration bundle. Extract and install every member bundle required for the set.',
        'android': 'Each enclosed ZIP is a ready-made Android integration bundle. Extract and install every member bundle required for the set.',
        'garmin': 'Copy every enclosed .img file to the Garmin device. The matching instructions files contain device guidance.',
    }[platform]
    return (
        f'OpenBareMap — {item["title"]} complete {PLATFORMS[platform]} set\n'
        f'Package version: {MAP_SET_PACKAGE_VERSION}\n\n{instructions}\n\nIncluded maps:\n{members}\n'
    ).encode()


def build_package(item, platform, app_catalogue):
    directory = OUTPUT / item['slug'] / MAP_SET_PACKAGE_VERSION
    directory.mkdir(parents=True, exist_ok=True)
    filename = f'OpenBareMap-{item["packageName"]}-{PLATFORMS[platform]}.zip'
    output = directory / filename
    temporary = output.with_suffix('.zip.part')
    temporary.unlink(missing_ok=True)
    sources = list(sources_for(item, platform, app_catalogue))
    print(f'Building {item["title"]} {PLATFORMS[platform]} ({len(sources)} files)', flush=True)
    try:
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
            archive.writestr(zip_info('README.txt'), readme(item, platform))
            for source in sources:
                with archive.open(zip_info(source['name']), 'w', force_zip64=(source['bytes'] or 0) >= 2**31) as target:
                    copy_source(source, target)
        with zipfile.ZipFile(temporary) as archive:
            expected = {'README.txt', *(source['name'] for source in sources)}
            if set(archive.namelist()) != expected:
                raise ValueError(f'Unexpected archive inventory for {filename}')
            if any(info.file_size <= 0 for info in archive.infolist()):
                raise ValueError(f'Empty archive member in {filename}')
        temporary.replace(output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    key = f'OpenBareMap/map-sets/{item["slug"]}/{MAP_SET_PACKAGE_VERSION}/{filename}'
    return {
        'platform': PLATFORMS[platform], 'key': key, 'url': PUBLIC + key,
        'path': str(output.relative_to(ROOT)), 'bytes': output.stat().st_size,
        'sha256': digest(output),
    }


def upload(asset):
    source = ROOT / asset['path']
    print('Publishing ' + asset['key'], flush=True)
    subprocess.run([
        'rclone', 'copyto', str(source), REMOTE + asset['key'], '--checksum', '--s3-no-check-bucket',
        '--metadata', '--metadata-set', 'content-type=application/zip',
        '--metadata-set', 'cache-control=public, max-age=31536000, immutable',
        '--s3-no-system-metadata=false',
    ], check=True, cwd=ROOT)
    error = None
    for attempt in range(6):
        request = Request(asset['url'], headers={
            'Range': 'bytes=0-0', 'Cache-Control': 'no-cache',
            'User-Agent': 'OpenBareMap publisher',
        })
        try:
            with urlopen(request, timeout=120) as response:
                content_range = response.headers.get('Content-Range', '')
                if (
                    response.status == 206
                    and content_range.endswith('/' + str(asset['bytes']))
                    and len(response.read()) == 1
                ):
                    error = None
                    break
                error = ValueError('Unexpected public range response: ' + content_range)
        except (HTTPError, URLError, TimeoutError) as caught:
            error = caught
        if attempt < 5:
            time.sleep(min(2 ** attempt, 10))
    if error:
        raise ValueError('Public size readback differs: ' + asset['key']) from error
    print('  verified public range and size', flush=True)


def update_inventory(assets):
    inventory = json.loads(ASSET_INVENTORY.read_text())
    by_url = {entry['url']: entry for entry in inventory['assets']}
    for asset in assets:
        by_url[asset['url']] = {key: asset[key] for key in ('bytes', 'path', 'sha256', 'url')}
    inventory['assets'] = sorted(by_url.values(), key=lambda entry: entry['path'])
    write(ASSET_INVENTORY, inventory)


def legacy_us_set_record():
    inventory = {entry['url']: entry for entry in json.loads(ASSET_INVENTORY.read_text())['assets']}
    item = next(item for item in MAP_SETS if item['slug'] == 'us-national-parks')
    return item['slug'], {
        'title': item['title'], 'members': list(item['members']),
        'packages': {
            platform: {
                'platform': platform,
                'key': urlsplit(url).path.lstrip('/'),
                **inventory[url],
            }
            for platform, url in item['packages'].items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sets', nargs='+', help='Set slugs; defaults to every set except the already-published US collection')
    parser.add_argument('--upload', action='store_true', help='Publish and publicly verify the final packages')
    parser.add_argument('--skip-build', action='store_true', help='Publish already-built packages from the tracked manifest')
    parser.add_argument('--upload-workers', type=int, default=3, help='Concurrent R2 uploads (default: 3)')
    args = parser.parse_args()
    selected = [item for item in MAP_SETS if item['slug'] != 'us-national-parks']
    if args.sets:
        requested = set(args.sets)
        selected = [item for item in selected if item['slug'] in requested]
        unknown = requested - {item['slug'] for item in selected}
        if unknown:
            parser.error('Unknown or pre-existing set: ' + ', '.join(sorted(unknown)))
    if args.skip_build:
        if not args.upload or args.sets:
            parser.error('--skip-build requires --upload and cannot be combined with --sets')
        manifest = json.loads(MANIFEST.read_text())
        slug, record = legacy_us_set_record()
        manifest['sets'][slug] = record
        assets = [
            asset for item in manifest['sets'].values() for asset in item['packages'].values()
            if '/map-sets/' in asset['key']
        ]
        for asset in assets:
            path = ROOT / asset['path']
            if not path.is_file() or path.stat().st_size != asset['bytes'] or digest(path) != asset['sha256']:
                raise ValueError('Built package does not match manifest: ' + asset['path'])
    else:
        app_catalogue = json.loads((ROOT / 'distribution/app-bundles-v1/catalog.json').read_text())['regions']
        assets = []
        for item in selected:
            for platform in PLATFORMS:
                assets.append(build_package(item, platform, app_catalogue))
        manifest = {
            'format': 'openbaremap-map-sets-v1', 'version': MAP_SET_PACKAGE_VERSION,
            'builtUTC': datetime.now(timezone.utc).isoformat(),
            'sets': {item['slug']: {
                'title': item['title'], 'members': list(item['members']),
                'packages': {asset['platform']: asset for asset in assets if f'/map-sets/{item["slug"]}/' in asset['key']},
            } for item in selected},
        }
        if not args.sets:
            slug, record = legacy_us_set_record()
            manifest['sets'][slug] = record
        write(MANIFEST, manifest)
    if args.upload:
        with ThreadPoolExecutor(max_workers=args.upload_workers) as pool:
            list(pool.map(upload, assets))
        update_inventory(assets)
        manifest['publishedUTC'] = datetime.now(timezone.utc).isoformat()
        write(MANIFEST, manifest)
    print(f'Complete: {len(assets)} packages, {sum(asset["bytes"] for asset in assets) / 1e9:.2f} GB', flush=True)


if __name__ == '__main__':
    main()
