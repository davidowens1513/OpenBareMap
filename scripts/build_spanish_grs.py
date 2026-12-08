#!/usr/bin/env python3
"""Lock sources and build the GR92 set and six standalone Spanish GR maps."""

import argparse

from build_western_europe_walking import build, cache_inputs, fetch
from collection_delivery import check_cloudflare, check_geofabrik
from openbaremap import ROOT
from regions import SPANISH_GRS


WORK = ROOT / 'work/spanish-grs'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or SPANISH_GRS))
    if unknown := set(regions) - set(SPANISH_GRS):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='spanish-gr-inputs')
    for region in regions:
        guard = WORK / f'{region}.running'
        guard.mkdir()
        try:
            phase = 'sources' if args.sources_only else 'build'
            log_path = WORK / f'{region}-{phase}.log'
            print(f'{region}: {phase}. Log: {log_path}', flush=True)
            with log_path.open('a') as log:
                fetch(region, log)
                if not args.sources_only:
                    build(region, log)
            print(f'{region}: {phase} checks passed', flush=True)
        finally:
            guard.rmdir()


if __name__ == '__main__':
    main()
