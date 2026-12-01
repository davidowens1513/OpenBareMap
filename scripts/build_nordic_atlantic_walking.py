#!/usr/bin/env python3
"""Lock source inputs or build the Nordic and Atlantic walking editions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from fcntl import LOCK_EX, LOCK_NB, flock
from threading import Lock
import subprocess

from audit_nordic_atlantic_routes import audit
from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from prepare_nordic_atlantic_walking import CACHE
from regions import NORDIC_ATLANTIC_WALKING


WORK = ROOT / 'work/nordic-atlantic-walking'


def process(region, sources_only, source_lock):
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
    print(f'{region}: {phase} checks passed', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--wait-for-lock', action='store_true',
                        help='Wait if another run is still using the source cache')
    parser.add_argument('--jobs', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or NORDIC_ATLANTIC_WALKING))
    if unknown := set(regions) - set(NORDIC_ATLANTIC_WALKING):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK / 'batch.lock').open('a') as guard:
        try:
            flock(guard, LOCK_EX | LOCK_NB)
        except BlockingIOError:
            if not args.wait_for_lock:
                parser.exit(1, 'The Nordic and Atlantic batch is already running.\n')
            print('Waiting for the current Nordic and Atlantic batch to finish.', flush=True)
            flock(guard, LOCK_EX)
        cache_inputs(regions, CACHE)
        source_lock = Lock()
        with ThreadPoolExecutor(max_workers=1 if args.sources_only else args.jobs) as pool:
            results = list(pool.map(lambda region: process(region, args.sources_only, source_lock), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
