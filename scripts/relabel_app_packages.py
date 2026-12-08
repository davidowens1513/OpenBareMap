#!/usr/bin/env python3
"""Refresh app-package display metadata without rebuilding unchanged map databases."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import zipfile

from correct_route_set_names import COLLECTION, ROUTE_SETS
from map_sets import MAP_SETS_BY_SLUG
from openbaremap import ROOT, digest, write
from regions import profile


ST_OLAV = 'st-olav-ways'
REGIONS = tuple(dict.fromkeys(
    region
    for slug in (*ROUTE_SETS, ST_OLAV, COLLECTION)
    for region in MAP_SETS_BY_SLUG[slug]['members']
))
STAMP = (2026, 12, 8, 0, 0, 0)


def checksums(root):
    files = sorted(path for path in root.rglob('*')
                   if path.is_file() and path.name != 'SHA256SUMS.txt')
    (root / 'SHA256SUMS.txt').write_text(''.join(
        f'{digest(path)}  {path.relative_to(root).as_posix()}\n' for path in files))


def update_metadata(package, region, inventory=False):
    metadata = profile(region)
    manifest_path = package / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['displayName'] = metadata['label']
    write(manifest_path, manifest)
    shutil.copyfile(ROOT / 'regions' / region / 'region.json',
                    package / 'provenance/region.json')
    if inventory:
        inventory_path = package / 'resource-inventory.json'
        document = json.loads(inventory_path.read_text())
        by_path = {entry['path']: entry for entry in document['files']}
        for relative in ('manifest.json', 'provenance/region.json'):
            path = package / relative
            by_path[relative].update(bytes=path.stat().st_size, sha256=digest(path))
        write(inventory_path, document)
    checksums(package)


def android_zip(output):
    package = output / 'OpenBareMap'
    archive_path = output / 'OpenBareMap-Android.zip'
    temporary = archive_path.with_suffix('.zip.part')
    temporary.unlink(missing_ok=True)
    with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_STORED,
                         allowZip64=True) as archive:
        for path in sorted(package.rglob('*')):
            if not path.is_file():
                continue
            info = zipfile.ZipInfo(path.relative_to(package).as_posix(), date_time=STAMP)
            info.external_attr = 0o100644 << 16
            with path.open('rb') as source, archive.open(
                    info, 'w', force_zip64=path.stat().st_size >= 2 ** 31) as target:
                shutil.copyfileobj(source, target, 1024 * 1024)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip():
            raise ValueError(f'CRC failure in {temporary}')
    temporary.replace(archive_path)
    validation_path = output / 'validation.json'
    validation = json.loads(validation_path.read_text())
    validation['zip'] = {
        'name': archive_path.name,
        'bytes': archive_path.stat().st_size,
        'sha256': digest(archive_path),
    }
    write(validation_path, validation)


def relabel(region):
    ios = ROOT / 'regions' / region / 'ios/OpenBareMap.bundle'
    android = ROOT / 'regions' / region / 'android/OpenBareMap'
    if not ios.is_dir() or not android.is_dir():
        raise FileNotFoundError(f'Missing native app package for {region}')
    update_metadata(ios, region, inventory=True)
    update_metadata(android, region)
    android_zip(android.parent)
    print(region, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--regions', nargs='+', choices=REGIONS, default=REGIONS)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(relabel, args.regions))
    print(f'Relabelled {len(args.regions)} iOS and Android resource packages.')


if __name__ == '__main__':
    main()
