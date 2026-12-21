#!/usr/bin/env python3
"""Acquire, audit and build the next worldwide route and regional-map wave."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
from threading import Lock
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from build_global_gap_maps import audit_named_summits, audit_permanent_ice
from build_western_europe_walking import build, cache_inputs, fetch
from fetch_osm_relation_family import fetch as fetch_relation
from openbaremap import ROOT, write
from prepare_next_worldwide_route_wave import (
    BENTON_ROOT, BOUNDARY_SOURCES, EDITIONS, FISH_RIVER_ROOT, MST_SERVICE,
    MST_SOURCE, REGIONAL_EDITIONS, ROUTE_SOURCES, SOUTH_COAST_APPROACHES,
    SOUTH_COAST_ROOT,
    TRAVESSIA_ROOT, main as prepare_maps,
)
from regions import NEXT_WORLDWIDE_ROUTE_WAVE, region_path


WORK = ROOT / 'work/next-worldwide-route-wave-build'
VALHALLA = 'https://valhalla1.openstreetmap.de/route'


def get_json(url):
    request = Request(url, headers={
        'User-Agent': 'OpenBareMap/2.0 (+https://appsbyonzy.dev)'})
    with urlopen(request, timeout=180) as response:
        return json.loads(response.read())


def acquire_route_sources():
    ROUTE_SOURCES.mkdir(parents=True, exist_ok=True)
    for root in (SOUTH_COAST_ROOT, TRAVESSIA_ROOT, FISH_RIVER_ROOT, BENTON_ROOT):
        path = ROUTE_SOURCES / f'{root}.osm'
        if not path.is_file():
            fetch_relation(root, path)
    for index, locations in enumerate(SOUTH_COAST_APPROACHES, 1):
        path = ROUTE_SOURCES / f'south-coast-track-approach-{index}.json'
        if path.is_file():
            continue
        payload = {
            'locations': [{'lat': lat, 'lon': lon} for lat, lon in locations],
            'costing': 'pedestrian',
            'directions_options': {'units': 'kilometers'},
        }
        data = get_json(VALHALLA + '?' + urlencode({
            'json': json.dumps(payload, separators=(',', ':'))}))
        if not data.get('trip', {}).get('legs'):
            raise ValueError(f'Incomplete South Coast approach {index}')
        write(path, data)
    if not MST_SOURCE.is_file():
        url = MST_SERVICE + '/query?' + urlencode({
            'where': '1=1', 'outFields': '*', 'returnGeometry': 'true',
            'outSR': 4326, 'f': 'geojson',
        })
        data = get_json(url)
        if data.get('type') != 'FeatureCollection' or len(data.get('features', ())) < 300:
            raise ValueError('Incomplete official Mountains-to-Sea route response')
        write(MST_SOURCE, data)


def acquire_boundaries():
    BOUNDARY_SOURCES.mkdir(parents=True, exist_ok=True)
    for slug, spec in REGIONAL_EDITIONS.items():
        path = BOUNDARY_SOURCES / f'{slug}.json'
        if path.is_file():
            continue
        url = 'https://nominatim.openstreetmap.org/lookup?' + urlencode({
            'osm_ids': f'R{spec["relation"]}', 'format': 'jsonv2',
            'polygon_geojson': 1,
        })
        data = get_json(url)
        if len(data) != 1 or data[0].get('osm_id') != spec['relation']:
            raise ValueError(f'Incomplete boundary response: {slug}')
        write(path, data)
        time.sleep(1.05)


def sources_ready(region):
    return all(region_path(region, name).is_file()
               for name in ('sources.lock.json', 'terrain-sources.lock.json'))


def process(region, sources_only, source_lock):
    phase = 'sources' if sources_only else 'build'
    log_path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            if sources_only or not sources_ready(region):
                with source_lock:
                    fetch(region, log)
            else:
                print('Reusing the verified source and terrain locks.',
                      file=log, flush=True)
            audit_named_summits(region)
            audit_permanent_ice(region)
            if not sources_only:
                build(region, log)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'{region}: {error}. See {log_path}', flush=True)
        return False
    print(f'{region}: {phase} checks passed', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--jobs', type=int, choices=(1, 2), default=2)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or NEXT_WORLDWIDE_ROUTE_WAVE))
    if unknown := set(regions) - set(NEXT_WORLDWIDE_ROUTE_WAVE):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    acquire_route_sources()
    acquire_boundaries()
    if not args.resume:
        prepare_maps()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='next-worldwide-route-wave-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
