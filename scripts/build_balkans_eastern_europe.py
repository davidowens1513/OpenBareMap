#!/usr/bin/env python3
"""Lock sources and build the Balkans, Türkiye and Eastern Europe walking maps."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import subprocess

from acquire_balkans_eastern_europe import SOURCE_CACHE
from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from regions import BALKANS_EASTERN_EUROPE, profile


WORK = ROOT / 'work/balkans-eastern-europe'


def process(region, sources_only):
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
    parser.add_argument('--jobs', type=int, choices=range(1, 5))
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or BALKANS_EASTERN_EUROPE))
    if unknown := set(regions) - set(BALKANS_EASTERN_EUROPE):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if ('via-transilvanica-terra-saxonum' in regions
            and not profile('via-transilvanica-terra-saxonum').get('routeCorridor')):
        parser.error('Prepare the checked Terra Saxonum route corridor before locking its sources')
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, SOURCE_CACHE)
    jobs = args.jobs or (1 if args.sources_only else 2)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(lambda region: process(region, args.sources_only), regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
