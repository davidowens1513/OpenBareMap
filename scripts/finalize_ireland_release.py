#!/usr/bin/env python3
"""Promote one verified Ireland Garmin build and refresh 2.0.2 release records."""
import argparse
import json
import shutil
from datetime import date
from pathlib import Path

from build_distribution_instructions import build as build_instructions
from openbaremap import ROOT, digest, write
from package_resources import copy_map_file
from regions import profile


def record(path):
    return {
        'path': str(path.relative_to(ROOT)),
        'bytes': path.stat().st_size,
        'sha256': digest(path),
    }


def main(work):
    edition = profile('ireland')
    revision = edition['garminPackageRevision']
    build = work / revision
    source = build / 'gmapsupp.img'
    report = json.loads((build / 'release.json').read_text())
    prepared = json.loads((work / 'prepared.json').read_text())
    config = json.loads((ROOT / 'garmin/config.json').read_text())

    if edition['mapVersion'] != '2.0.2' or revision != '2.0.2-national-trails-r1':
        raise ValueError('This promotion requires Ireland 2.0.2 and its visible National Trails Garmin revision')
    if report['garminPackageRevision'] != revision or report['region'] != 'ireland':
        raise ValueError('Wrong Garmin build record')
    if prepared.get('national_trails') != 55:
        raise ValueError('Garmin overlay does not contain all 55 National Trails / Ways')
    if digest(source) != report['output']['sha256']:
        raise ValueError('Garmin image checksum changed')
    if report['configSHA256'] != digest(ROOT / 'garmin/config.json'):
        raise ValueError('Garmin config changed after compilation')

    image = ROOT / 'garmin/dist/OpenBareMap-Ireland.img'
    pending = image.with_suffix('.img.next')
    copy_map_file(source, pending)
    if digest(pending) != report['output']['sha256']:
        raise ValueError('Promoted Garmin image changed')
    pending.replace(image)
    for name in ['inspection.json', 'hiking-validation.txt', 'background-validation.txt']:
        shutil.copyfile(build / name, ROOT / 'garmin' / name)

    report['output'] = record(image)
    report['nationalTrails'] = {
        'features': 55,
        'overlaySHA256': prepared['overlay_sha256'],
        'source': record(ROOT / 'national-trails.geojson'),
        'sourceRecord': record(ROOT / 'national-trails-sources.json'),
    }
    write(ROOT / 'garmin/build-report.json', report)

    archive = ROOT / 'garmin/releases' / revision
    archive.mkdir(parents=True, exist_ok=True)
    for source_path in [
        ROOT / 'garmin/config.json', ROOT / 'garmin/inputs.lock.json',
        ROOT / 'national-trails-sources.json', ROOT / 'national-trails-summary.json',
        work / 'prepared.json', build / 'release.json', build / 'build.json',
        build / 'inspection.json', build / 'hiking-validation.txt',
        build / 'background-validation.txt', build / 'tiles.args',
    ]:
        shutil.copyfile(source_path, archive / source_path.name)

    build_instructions(('ireland',))
    garmin_manifest_path = ROOT / 'distribution/app-bundles-v1/garmin/ireland/manifest.json'
    garmin_manifest = json.loads(garmin_manifest_path.read_text())
    garmin_manifest.update({
        'mapVersion': edition['mapVersion'],
        'garminPackageRevision': revision,
        'downloadURL': 'https://downloads.appsbyonzy.dev/Garmin/OpenBareMap-Ireland.img?v=' + revision,
        'nationalTrails': 55,
        'imageSHA256': digest(image),
    })
    write(garmin_manifest_path, garmin_manifest)

    r2_assets_path = ROOT / 'distribution/r2-assets.json'
    r2_assets = json.loads(r2_assets_path.read_text())
    image_assets = [item for item in r2_assets['assets']
                    if item['path'] == 'garmin/dist/OpenBareMap-Ireland.img']
    if len(image_assets) != 1:
        raise ValueError('Expected one Ireland Garmin R2 asset')
    image_assets[0].update({
        'bytes': image.stat().st_size,
        'sha256': digest(image),
        'url': garmin_manifest['downloadURL'],
    })
    write(r2_assets_path, r2_assets)

    manifest = {
        'format': 'openbaremap-ireland-release-v1',
        'region': 'ireland',
        'mapVersion': edition['mapVersion'],
        'garminPackageRevision': revision,
        'releaseDate': date.today().isoformat(),
        'scope': 'Ireland and Northern Ireland with the complete suite of 55 National Trails / Ways',
        'nationalTrails': {
            'features': 55,
            'summary': record(ROOT / 'national-trails-summary.json'),
            'sources': record(ROOT / 'national-trails-sources.json'),
        },
        'mobile': {
            'ios': record(ROOT / 'ios/package/OpenBareMap.bundle/manifest.json'),
            'android': record(ROOT / 'android/package/OpenBareMap/manifest.json'),
            'catalog': record(ROOT / 'distribution/app-bundles-v1/catalog.json'),
        },
        'garmin': {
            **record(image),
            'familyId': config['familyId'],
            'tileCount': report['inspection']['tiles'],
            'routing': False,
            'validation': record(ROOT / 'garmin/build-report.json'),
            'downloadURL': garmin_manifest['downloadURL'],
        },
    }
    release = ROOT / 'releases' / edition['mapVersion']
    release.mkdir(parents=True, exist_ok=True)
    write(release / 'manifest.json', manifest)

    preservation = ROOT / 'regions/ireland/preservation-baseline.json'
    baseline = json.loads(preservation.read_text())
    baseline['files']['ios/package/OpenBareMap.bundle/manifest.json'] = digest(
        ROOT / 'ios/package/OpenBareMap.bundle/manifest.json')
    baseline['files']['android/package/OpenBareMap/manifest.json'] = digest(
        ROOT / 'android/package/OpenBareMap/manifest.json')
    baseline['files']['garmin/dist/OpenBareMap-Ireland.img'] = digest(image)
    baseline['garminPackageRevision'] = revision
    write(preservation, baseline)
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    main(args.work.resolve())
