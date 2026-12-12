#!/usr/bin/env python3
"""Acquire, audit and build seven worldwide pilgrimage-route editions."""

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
from prepare_pilgrimage_routes_2026 import EDITIONS, ROUTE_SOURCES, main as prepare_maps
from regions import PILGRIMAGE_ROUTES_2026, region_path


WORK = ROOT / 'work/pilgrimage-routes-2026-build'
VALHALLA = 'https://valhalla1.openstreetmap.de/route'


def acquire_valhalla(slug, groups):
    for index, group in enumerate(groups, 1):
        path = ROUTE_SOURCES / f'{slug}-{index}.json'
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
    for slug, spec in EDITIONS.items():
        if spec['relation']:
            path = ROUTE_SOURCES / f'{spec["relation"]}.osm'
            if not path.is_file():
                fetch_relation(spec['relation'], path)
        elif spec['valhalla']:
            acquire_valhalla(slug, spec['valhalla'])
    kailash = ROUTE_SOURCES / 'mount-kailash-outer-kora.osm'
    if not kailash.is_file():
        request = Request(
            'https://api.openstreetmap.org/api/0.6/map?bbox=81.22,30.95,81.39,31.12',
            headers={'User-Agent': 'OpenBareMap/2.0 (+https://appsbyonzy.dev)'})
        kailash.write_bytes(urlopen(request, timeout=180).read())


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
                print('Reusing the verified source and terrain locks.', file=log, flush=True)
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
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or PILGRIMAGE_ROUTES_2026))
    if unknown := set(regions) - set(PILGRIMAGE_ROUTES_2026):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    acquire_route_sources()
    if not args.resume:
        prepare_maps()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='pilgrimage-routes-2026-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
