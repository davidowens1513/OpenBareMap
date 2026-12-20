#!/usr/bin/env python3
"""Acquire, audit and build the licence-cleared compact European routes."""

import argparse
import json
import subprocess

import requests

from build_global_gap_maps import audit_named_summits, audit_permanent_ice
from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from prepare_europe_compact_routes import (
    ROUTE_SOURCES, SOURCE, SOURCE_URL, main as prepare_routes,
)
from regions import EUROPE_COMPACT_ROUTES, region_path


WORK = ROOT / 'work/europe-compact-routes'


def acquire_route_source():
    ROUTE_SOURCES.mkdir(parents=True, exist_ok=True)
    if not SOURCE.is_file():
        response = requests.get(
            SOURCE_URL,
            headers={'User-Agent': 'OpenBareMap route build (https://appsbyonzy.dev)'},
            timeout=180,
        )
        response.raise_for_status()
        document = response.json()
        if document.get('type') != 'FeatureCollection':
            raise ValueError('Mullerthal source is not GeoJSON')
        SOURCE.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n')


def sources_ready(region):
    return all(region_path(region, name).is_file()
               for name in ('sources.lock.json', 'terrain-sources.lock.json'))


def process(region, sources_only):
    phase = 'sources' if sources_only else 'build'
    log_path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            if sources_only or not sources_ready(region):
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
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or EUROPE_COMPACT_ROUTES))
    if unknown := set(regions) - set(EUROPE_COMPACT_ROUTES):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    acquire_route_source()
    if not args.resume:
        prepare_routes()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='europe-compact-routes-inputs')
    return not all(process(region, args.sources_only) for region in regions)


if __name__ == '__main__':
    raise SystemExit(main())
