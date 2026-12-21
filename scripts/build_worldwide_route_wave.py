#!/usr/bin/env python3
"""Acquire, audit and build the Sunshine, Chilkoot, Jirisan and Mayab wave."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
from threading import Lock
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from build_global_gap_maps import audit_named_summits, audit_permanent_ice
from build_western_europe_walking import build, cache_inputs, fetch
from fetch_osm_relation_family import fetch as fetch_relation
from openbaremap import ROOT, write
from prepare_worldwide_route_wave import (
    CAMINO_GROUPS, CHILKOOT_ROOT, EDITIONS, JIRISAN_ROOT, ROUTE_SOURCES,
    SUNSHINE_ROOT, main as prepare_maps,
)
from regions import WORLDWIDE_ROUTE_WAVE, region_path


WORK = ROOT / 'work/worldwide-route-wave-build'
VALHALLA = 'https://valhalla1.openstreetmap.de/route'


def acquire_valhalla():
    for index, group in enumerate(CAMINO_GROUPS, 1):
        path = ROUTE_SOURCES / f'camino-del-mayab-{index}.json'
        if path.is_file():
            continue
        payload = {
            'locations': [{'lat': lat, 'lon': lon} for lat, lon in group],
            'costing': 'pedestrian',
            'directions_options': {'units': 'kilometers'},
        }
        url = VALHALLA + '?' + urlencode({
            'json': json.dumps(payload, separators=(',', ':'))})
        request = Request(url, headers={
            'User-Agent': 'OpenBareMap/2.0 (+https://appsbyonzy.dev)'})
        with urlopen(request, timeout=180) as response:
            write(path, json.loads(response.read()))


def acquire_route_sources():
    ROUTE_SOURCES.mkdir(parents=True, exist_ok=True)
    for root in (SUNSHINE_ROOT, CHILKOOT_ROOT, JIRISAN_ROOT):
        path = ROUTE_SOURCES / f'{root}.osm'
        if not path.is_file():
            fetch_relation(root, path)
    acquire_valhalla()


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
    regions = tuple(dict.fromkeys(args.regions or WORLDWIDE_ROUTE_WAVE))
    if unknown := set(regions) - set(WORLDWIDE_ROUTE_WAVE):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    acquire_route_sources()
    if not args.resume:
        prepare_maps()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='worldwide-route-wave-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
