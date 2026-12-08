#!/usr/bin/env python3
"""Publish only changed route-name assets, then atomically replace both catalogues."""

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from openbaremap import ROOT, digest, write
from relabel_app_packages import REGIONS
from map_sets import MAP_SETS_BY_SLUG
from stage_us_national_parks import (
    APP_CATALOGUE, CATALOGUES, PUBLIC, WORLDWIDE_CATALOGUE,
    prepare_catalogues, public_catalogue, record_receipt, transfer_asset,
    upload_release_assets,
)


OUTPUT = ROOT / 'work/route-name-corrections/publication'


def superseded_inventory_item(item, r2_garmin_regions):
    url = item.get('url', '')
    if any(f'/OpenBareMap/{region}/' in url and '/app-bundles-v1/' in url
           for region in REGIONS):
        return True
    marker = '/OpenBareMap/map-sets/'
    if marker in url:
        parts = url.split(marker, 1)[1].split('/')
        if len(parts) >= 2 and parts[0] in MAP_SETS_BY_SLUG:
            current = MAP_SETS_BY_SLUG[parts[0]]['packageVersion']
            if current == '1.0.1' and parts[1] != current:
                return True
    return any(f'/Garmin/{region}/' in url and '-r2/' not in url
               for region in r2_garmin_regions)


def update_inventory(plan):
    r2_garmin_regions = {
        region for region in REGIONS
        if '-r2/' in (ROOT / 'distribution/app-bundles-v1/garmin' /
                      region / 'manifest.json').read_text()
    }
    inventory_path = ROOT / 'distribution/r2-assets.json'
    inventory = json.loads(inventory_path.read_text())
    delivery = {
        item['path']: item for item in inventory['assets']
        if not superseded_inventory_item(item, r2_garmin_regions)
    }
    for item in plan['assets']:
        if item['key'].endswith(('.zip', '.img')):
            delivery[item['path']] = {
                'path': item['path'], 'bytes': item['bytes'], 'sha256': item['sha256'],
                'url': PUBLIC + item['key'],
            }
    inventory['assets'] = sorted(delivery.values(), key=lambda item: item['path'])
    write(inventory_path, inventory)


def main():
    filtered_plan = json.loads((OUTPUT / 'release-plan.json').read_text())
    full_plan_path = OUTPUT / 'release-plan-full.json'
    if not full_plan_path.is_file():
        raise FileNotFoundError(full_plan_path)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    backup = OUTPUT / 'previous-catalogues' / stamp
    backup.mkdir(parents=True)
    catalogues, _count = prepare_catalogues(OUTPUT, REGIONS, backup)
    plan, verified = upload_release_assets(OUTPUT, upload_workers=6)
    receipts = OUTPUT / 'public-verification.json'
    for path, key, previous in catalogues:
        if public_catalogue(key) != previous:
            raise ValueError(f'Live catalogue changed during staging: {key}')
        item = {
            'key': key,
            'path': str(path.relative_to(ROOT)),
            'bytes': path.stat().st_size,
            'sha256': digest(path),
        }
        record_receipt(verified, receipts, *transfer_asset(item, verified))

    shutil.copyfile(OUTPUT / 'app-bundles-catalog.json',
                    ROOT / 'distribution/app-bundles-v1/catalog.json')
    shutil.copyfile(OUTPUT / 'preview-regions.json', ROOT / 'config/preview-regions.json')
    for region in REGIONS:
        target = ROOT / 'distribution/app-bundles-v1/garmin' / region / 'manifest.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OUTPUT / 'garmin-manifests' / region / 'manifest.json', target)

    update_inventory(plan)

    shutil.copyfile(full_plan_path, OUTPUT / 'release-plan.json')
    print(f'Published {len(filtered_plan["assets"])} changed assets and both live catalogues.')


if __name__ == '__main__':
    main()
