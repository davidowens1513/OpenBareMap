#!/usr/bin/env python3
"""Lock source inputs or build the six US park walking editions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import subprocess

from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from prepare_us_park_walking import CACHE
from regions import US_PARK_WALKING


WORK = ROOT / 'work/us-park-walking'


def process(region, sources_only, source_lock):
    guard = WORK / f'{region}.running'
    try:
        guard.mkdir()
    except FileExistsError:
        print(f'{region}: already running', flush=True)
        return False
    phase = 'sources' if sources_only else 'build'
    path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {path}', flush=True)
    try:
        with path.open('a') as log:
            with source_lock:
                fetch(region, log)
            if not sources_only:
                build(region, log)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'{region}: {error}. See {path}', flush=True)
        return False
    finally:
        guard.rmdir()
    print(f'{region}: {phase} checks passed', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or US_PARK_WALKING))
    if unknown := set(regions) - set(US_PARK_WALKING):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, CACHE)
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=1 if args.sources_only else 2) as pool:
        results = list(pool.map(lambda region: process(region, args.sources_only, source_lock), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
