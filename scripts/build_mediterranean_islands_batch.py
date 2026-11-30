#!/usr/bin/env python3
"""Acquire missing inputs, build and validate the Mediterranean island editions."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys

from shapely.geometry import Point
from shapely.ops import unary_union

from fetch_copernicus import cell_name
from garmin_render_coverage import read_poly
from openbaremap import ROOT
from regions import MEDITERRANEAN_ISLANDS_BATCH, profile, region_path


WORK = ROOT / 'work/mediterranean-islands-batch'
DATA = ROOT / 'data/regions'
CACHE = DATA / 'mediterranean-islands-inputs'


def cache_existing_inputs(regions):
    """Hard-link complete inputs already acquired and keep the pinned checks in fetch_region."""
    centro = ROOT / 'work/next-walking-maps-release/git-openbaremap/data/regions/chianti-via-romea-sanese'
    cache = CACHE / 'copernicus'
    cache.mkdir(parents=True, exist_ok=True)
    for name in ('centro-261127.osm.pbf', 'centro-261127.osm.pbf.md5', 'centro.poly'):
        source = centro / name
        target = CACHE / name
        if source.is_file() and not target.exists():
            os.link(source, target)
    wanted = {'tileList.txt'}
    for region in regions:
        west, south, east, north = profile(region)['terrainBounds']
        wanted.update(cell_name(lat, lon, copernicus=True) + '.tif'
                      for lat in range(south - 1, north + 1) for lon in range(west - 1, east + 1))
    previous_caches = sorted((ROOT / 'work').glob('*/git-openbaremap/data/regions/*/copernicus'))
    for folder in [centro / 'copernicus', *sorted(DATA.glob('*/copernicus')), *previous_caches]:
        if folder == cache or not folder.is_dir():
            continue
        for source in folder.iterdir():
            target = cache / source.name
            if source.name in wanted and source.is_file() and not target.exists():
                os.link(source, target)
    for region in regions:
        edition = profile(region)
        source_root = DATA / edition['sourceCacheRegion']
        work = DATA / region
        work.mkdir(parents=True, exist_ok=True)
        for slug in edition['sourceSlugs']:
            name = slug + '.poly'
            if (source_root / name).is_file() and not (work / name).exists():
                os.link(source_root / name, work / name)


def run(log, *args):
    subprocess.run([sys.executable, '-u', *map(str, args)], cwd=ROOT,
                   stdout=log, stderr=subprocess.STDOUT, check=True)


def fetch(region):
    with (WORK / f'{region}-sources.log').open('w') as log:
        run(log, 'scripts/fetch_region.py', '--region', region, '--stage', 'osm')
        lock = json.loads(region_path(region, 'sources.lock.json').read_text())
        footprint = unary_union([read_poly(ROOT / entry['path']) for entry in lock['polygons']])
        missing = [name for name, (lon, lat) in profile(region)['islandValidationAnchors'].items()
                   if not footprint.covers(Point(lon, lat))]
        if missing:
            print('The locked OSM extract does not cover: ' + ', '.join(missing), file=log)
            raise ValueError(f'{region}: incomplete source coverage')
        for step in ('terrain', 'padding'):
            run(log, 'scripts/fetch_region.py', '--region', region, '--stage', step)


def build(region):
    output = ROOT / 'work' / f'{region}-release'
    with (WORK / f'{region}-build.log').open('w') as log:
        run(log, 'scripts/run_full_region.py', '--region', region)
        if not (output / 'catalog.json').is_file():
            run(log, 'scripts/build_app_distribution.py', '--regions', region, '--output', output / 'kits',
                '--catalog', output / 'catalog.json')
        if not (output / 'preview/manifest.json').is_file():
            run(log, 'scripts/build_web_previews.py', '--regions', region, '--output', output / 'preview',
                '--cached-preview', ROOT / 'work/camino-primitivo-release/preview',
                '--origin', f'https://downloads.appsbyonzy.dev/OpenBareMap/{region}/2.0.0/preview')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    args = parser.parse_args()
    regions = args.regions or MEDITERRANEAN_ISLANDS_BATCH
    if unknown := set(regions) - set(MEDITERRANEAN_ISLANDS_BATCH):
        parser.error('Unknown Mediterranean island editions: ' + ', '.join(sorted(unknown)))
    WORK.mkdir(parents=True, exist_ok=True)
    guard = WORK / 'running'
    try:
        guard.mkdir()
    except FileExistsError:
        parser.exit(1, 'The Mediterranean batch already has a running job.\n')
    failures = []
    try:
        cache_existing_inputs(regions)
        builds = {}
        with ThreadPoolExecutor(max_workers=1) as worker:
            for region in dict.fromkeys(regions):
                print(f'{region}: acquiring or checking locked sources', flush=True)
                try:
                    fetch(region)
                except (subprocess.CalledProcessError, ValueError):
                    print(f'{region}: sources incomplete. See {WORK / (region + "-sources.log")}', flush=True)
                    failures.append(region)
                    continue
                print(f'{region}: source checks passed', flush=True)
                if not args.sources_only:
                    builds[region] = worker.submit(build, region)
            for region, result in builds.items():
                try:
                    result.result()
                except subprocess.CalledProcessError:
                    print(f'{region}: build incomplete. See {WORK / (region + "-build.log")}', flush=True)
                    failures.append(region)
                else:
                    print(f'{region}: iOS, Android, Garmin and preview validated', flush=True)
    finally:
        guard.rmdir()
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
