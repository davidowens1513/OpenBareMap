#!/usr/bin/env python3
"""Acquire, audit, build and package worldwide trail priorities 7–14."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import subprocess
from threading import Lock

from build_global_gap_maps import audit_named_summits, audit_permanent_ice
from build_western_europe_walking import build, cache_inputs, fetch
from fetch_osm_relation_family import fetch as fetch_relation
from openbaremap import ROOT
from prepare_worldwide_trails_7_14 import (
    EDITIONS, ROUTE_SOURCES, main as prepare_maps)
from regions import FULL_JORDAN_TRAIL, WORLDWIDE_TRAILS_7_14, region_path


WORK = ROOT / 'work/worldwide-trails-7-14'
REGIONS = tuple(dict.fromkeys((*WORLDWIDE_TRAILS_7_14, FULL_JORDAN_TRAIL[1])))


def acquire_route_sources():
    ROUTE_SOURCES.mkdir(parents=True, exist_ok=True)
    for identifier in sorted({identifier for spec in EDITIONS.values()
                              for identifier in spec['relations']}):
        path = ROUTE_SOURCES / f'{identifier}.osm'
        if not path.is_file():
            fetch_relation(identifier, path)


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
    regions = tuple(dict.fromkeys(args.regions or REGIONS))
    if unknown := set(regions) - set(REGIONS):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    acquire_route_sources()
    if not args.resume:
        prepare_maps()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='worldwide-trails-7-14-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock),
            regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
