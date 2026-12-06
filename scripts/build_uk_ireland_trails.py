#!/usr/bin/env python3
"""Acquire sources, build and validate the UK and Ireland trail collection."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import subprocess
from threading import Lock

from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from prepare_uk_ireland_trails import CACHE
from regions import UK_IRELAND_TRAILS


WORK = ROOT / 'work/uk-ireland-trails'


def process(region, sources_only, source_lock):
    phase = 'sources' if sources_only else 'build'
    log_path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            with source_lock:
                fetch(region, log)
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
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or UK_IRELAND_TRAILS))
    if unknown := set(regions) - set(UK_IRELAND_TRAILS):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, CACHE)
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda region: process(region, args.sources_only, source_lock), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
