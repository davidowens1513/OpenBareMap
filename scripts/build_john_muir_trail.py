#!/usr/bin/env python3
"""Lock sources or build the John Muir Trail edition."""

import argparse
import subprocess

from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from regions import JOHN_MUIR_TRAIL


WORK = ROOT / 'work/john-muir-trail'
CACHE = 'pacific-crest-trail-inputs'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(JOHN_MUIR_TRAIL, CACHE)
    region = JOHN_MUIR_TRAIL[0]
    phase = 'sources' if args.sources_only else 'build'
    log_path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            fetch(region, log)
            if not args.sources_only:
                build(region, log)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'{region}: {error}. See {log_path}', flush=True)
        return 1
    print(f'{region}: {phase} checks passed', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
