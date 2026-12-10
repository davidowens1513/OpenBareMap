#!/usr/bin/env python3
"""Lock sources and build the Western Europe walking editions."""

import argparse
import json
import os

from shapely import Point, union_all
from shapely.geometry import box

from build_mediterranean_islands_batch import run
from fetch_copernicus import cell_name
from garmin_render_coverage import read_poly
from openbaremap import ROOT
from regions import WESTERN_EUROPE_WALKING, profile, region_path


DATA = ROOT / 'data/regions'
WORK = ROOT / 'work/western-europe-walking'


def link_input(source, target):
    if source.is_file() and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(source, target)
        except FileExistsError:
            pass


def cache_inputs(regions, cache_region='western-europe-walking-inputs'):
    cache = DATA / cache_region / 'copernicus'
    wanted = {'tileList.txt'}
    for region in regions:
        edition = profile(region)
        west, south, east, north = edition['terrainBounds']
        wanted.update(cell_name(lat, lon, copernicus=True) + '.tif'
                      for lat in range(south - 1, north + 1) for lon in range(west - 1, east + 1))
        if source_cache := edition.get('sourceCacheRegion'):
            for slug in edition['sourceSlugs']:
                name = slug + '.poly'
                link_input(DATA / source_cache / name, DATA / region / name)
    for folder in sorted(DATA.glob('*/copernicus')):
        if folder != cache:
            for name in wanted:
                link_input(folder / name, cache / name)


def fetch(region, log):
    run(log, 'scripts/fetch_region.py', '--region', region, '--stage', 'osm')
    lock = json.loads(region_path(region, 'sources.lock.json').read_text())
    source_outline = union_all([read_poly(ROOT / item['path']) for item in lock['polygons']])
    edition = profile(region)
    missing = [key for key, coord in edition['validationAnchors'].items()
               if not source_outline.covers(Point(*coord))]
    if missing:
        raise ValueError(f'{region}: OSM extract does not cover {", ".join(missing)}')
    if region == 'vosges-hautes-chaumes':
        remainder = box(*edition['bounds']).difference(source_outline)
        if not remainder.is_empty and remainder.area > 1e-8:
            raise ValueError(f'{region}: regional source union leaves gaps in the selected footprint')
    for stage in ('terrain', 'padding'):
        run(log, 'scripts/fetch_region.py', '--region', region, '--stage', stage)


def build(region, log):
    output = ROOT / 'work' / f'{region}-release'
    run(log, 'scripts/run_full_region.py', '--region', region)
    if not (output / 'catalog.json').is_file():
        run(log, 'scripts/build_app_distribution.py', '--regions', region, '--output', output / 'kits',
            '--catalog', output / 'catalog.json')
    if not (output / 'preview/manifest.json').is_file():
        arguments = [
            'scripts/build_web_previews.py', '--regions', region,
            '--output', output / 'preview',
            '--origin', (f'https://downloads.appsbyonzy.dev/OpenBareMap/{region}/'
                         f'{profile(region)["mapVersion"]}/preview'),
        ]
        cached = ROOT / 'work/camino-primitivo-release/preview'
        if (cached / 'manifest.json').is_file():
            arguments.extend(['--cached-preview', cached])
        run(log, *arguments)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--check-network', action='store_true',
                        help='Check Geofabrik and authenticated Cloudflare after fetching in GitHub Desktop')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or WESTERN_EUROPE_WALKING))
    if unknown := set(regions) - set(WESTERN_EUROPE_WALKING):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions)
    for region in regions:
        guard = WORK / f'{region}.running'
        guard.mkdir()
        try:
            phase = 'sources' if args.sources_only else 'build'
            path = WORK / f'{region}-{phase}.log'
            print(f'{region}: {phase}. Log: {path}', flush=True)
            with path.open('a') as log:
                fetch(region, log)
                if not args.sources_only:
                    build(region, log)
            print(f'{region}: {phase} checks passed', flush=True)
        finally:
            guard.rmdir()


if __name__ == '__main__':
    main()
