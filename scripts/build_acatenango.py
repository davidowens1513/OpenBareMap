#!/usr/bin/env python3
"""Lock sources, audit and build the Acatenango Trail edition."""

import argparse
import json
import subprocess

from audit_catalogue_permanent_ice import audit_region
from build_global_gap_maps import audit_named_summits
from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT, write
from prepare_acatenango import main as prepare_route
from regions import ACATENANGO_RELEASE, profile, region_path


REGION = ACATENANGO_RELEASE[0]
WORK = ROOT / 'work/acatenango'


def sources_ready():
    return all(region_path(REGION, name).is_file()
               for name in ('sources.lock.json', 'terrain-sources.lock.json'))


def audit_permanent_ice():
    record = audit_region(REGION)
    if record.get('status') != 'reviewed' or not record.get('enabled'):
        raise ValueError(f'{REGION}: permanent-ice audit failed')
    expected = sorted(kind for kind, count in record['deliveredCounts'].items() if count)
    if expected != sorted(profile(REGION).get('requiredPermanentIce', [])):
        raise ValueError(f'{REGION}: permanent-ice policy mismatch: {expected}')
    write(region_path(REGION, 'permanent-ice-audit.json'), record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if not args.resume:
        prepare_route()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs((REGION,), cache_region='acatenango-inputs')
    phase = 'sources' if args.sources_only else 'build'
    log_path = WORK / f'{REGION}-{phase}.log'
    print(f'{REGION}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            if args.sources_only or not sources_ready():
                fetch(REGION, log)
            else:
                print('Reusing the verified source and terrain locks.', file=log, flush=True)
            audit_named_summits(REGION)
            audit_permanent_ice()
            if not args.sources_only:
                build(REGION, log)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'{REGION}: {error}. See {log_path}', flush=True)
        return 1
    print(f'{REGION}: {phase} checks passed', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
