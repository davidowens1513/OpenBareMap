#!/usr/bin/env python3
"""Lock sources, audit and build the 24-map Europe and Torres route wave."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
from threading import Lock

from audit_catalogue_permanent_ice import audit_region
from build_global_gap_maps import audit_named_summits
from build_western_europe_walking import build, cache_inputs, fetch
from fetch_osm_relation_family import fetch as fetch_relation
from openbaremap import ROOT, write
from prepare_next_route_wave import (BALTIC, FAMILIES, ROUTE_SOURCES, STANDALONE,
                                     main as prepare_routes)
from regions import NEXT_ROUTE_WAVE, profile, region_path


WORK = ROOT / 'work/next-route-wave'


def acquire_route_sources():
    ROUTE_SOURCES.mkdir(parents=True, exist_ok=True)
    roots = sorted({spec['root'] for spec in (*BALTIC, *FAMILIES.values(), *STANDALONE)})
    for root in roots:
        path = ROUTE_SOURCES / f'{root}.osm'
        if not path.is_file():
            fetch_relation(root, path)


def sources_ready(region):
    return all(region_path(region, name).is_file()
               for name in ('sources.lock.json', 'terrain-sources.lock.json'))


def audit_permanent_ice(region):
    record = audit_region(region)
    if record.get('status') != 'reviewed' or not record.get('enabled'):
        raise ValueError(f'{region}: permanent-ice audit failed')
    expected = sorted(kind for kind, count in record['deliveredCounts'].items() if count)
    if expected != sorted(profile(region).get('requiredPermanentIce', [])):
        raise ValueError(f'{region}: permanent-ice policy mismatch: {expected}')
    write(region_path(region, 'permanent-ice-audit.json'), record)


def process(region, sources_only, lock):
    phase = 'sources' if sources_only else 'build'
    log_path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            if sources_only or not sources_ready(region):
                with lock:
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
    parser.add_argument('regions', nargs='*')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--jobs', type=int, choices=(1, 2), default=2)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or NEXT_ROUTE_WAVE))
    if unknown := set(regions) - set(NEXT_ROUTE_WAVE):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    acquire_route_sources()
    if not args.resume:
        prepare_routes()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='next-route-wave-inputs')
    lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda region: process(region, args.sources_only, lock),
                                regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
