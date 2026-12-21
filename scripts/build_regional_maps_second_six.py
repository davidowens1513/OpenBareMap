#!/usr/bin/env python3
"""Acquire, audit and build the four unpublished second-six regional maps."""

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
from openbaremap import ROOT, write
from prepare_regional_maps_second_six import (
    BOUNDARY_SOURCES, EDITIONS, SOURCE_CACHE, configure_base,
    main as prepare_maps,
)
from regions import REGIONAL_MAPS_SECOND_SIX_NEW, region_path


WORK = ROOT / 'work/regional-maps-second-six-build'


def get_json(url):
    request = Request(url, headers={
        'User-Agent': 'OpenBareMap/2.0 (+https://appsbyonzy.dev)'})
    with urlopen(request, timeout=180) as response:
        return json.loads(response.read())


def acquire_boundaries():
    BOUNDARY_SOURCES.mkdir(parents=True, exist_ok=True)
    for slug, spec in EDITIONS.items():
        path = BOUNDARY_SOURCES / f'{slug}.json'
        if path.is_file():
            continue
        objects = spec['osmObjects']
        osm_ids = ','.join(
            ('R' if kind == 'relation' else 'W') + str(identifier)
            for kind, identifier in objects)
        url = 'https://nominatim.openstreetmap.org/lookup?' + urlencode({
            'osm_ids': osm_ids, 'format': 'jsonv2', 'polygon_geojson': 1,
        })
        data = get_json(url)
        expected = {(kind, identifier) for kind, identifier in objects}
        actual = {(row.get('osm_type'), row.get('osm_id')) for row in data}
        if len(data) != len(objects) or actual != expected:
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
    regions = tuple(dict.fromkeys(args.regions or REGIONAL_MAPS_SECOND_SIX_NEW))
    if unknown := set(regions) - set(REGIONAL_MAPS_SECOND_SIX_NEW):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    configure_base()
    acquire_boundaries()
    if not args.resume:
        prepare_maps()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region=SOURCE_CACHE)
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
