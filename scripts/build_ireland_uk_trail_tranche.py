#!/usr/bin/env python3
"""Acquire, audit, build and package the Ireland and UK trail tranche."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
from threading import Lock
from urllib.request import Request, urlopen

from build_global_gap_maps import audit_named_summits, audit_permanent_ice
from build_western_europe_walking import build, cache_inputs, fetch
from fetch_osm_relation_family import fetch as fetch_relation
from openbaremap import ROOT
from prepare_ireland_uk_trail_tranche import (
    EDITIONS, ROUTE_SOURCES, SPORT_IRELAND_LAYER, main as prepare_maps)
from regions import IRELAND_UK_TRAIL_TRANCHE, region_path


WORK = ROOT / 'work/ireland-uk-trail-tranche'
USER_AGENT = 'OpenBareMap/2.0 (+https://openbaremap.com)'


def acquire_route_sources():
    ROUTE_SOURCES.mkdir(parents=True, exist_ok=True)
    roots = sorted({root for spec in EDITIONS.values() for root in spec['roots']})
    for root in roots:
        path = ROUTE_SOURCES / f'{root}.osm'
        if not path.is_file():
            fetch_relation(root, path)
    for slug, spec in EDITIONS.items():
        trail_id = spec['trailId']
        if trail_id is None:
            continue
        path = ROUTE_SOURCES / f'{slug}.geojson'
        if path.is_file():
            continue
        query = (SPORT_IRELAND_LAYER + '/query?where=TrailID%3D' +
                 str(trail_id) + '&outFields=*&returnGeometry=true&outSR=4326&f=geojson')
        request = Request(query, headers={'User-Agent': USER_AGENT})
        with urlopen(request, timeout=120) as response:
            raw = response.read()
        source = json.loads(raw)
        if len(source.get('features', ())) != 1:
            raise ValueError(f'{slug}: Sport Ireland did not return one route')
        path.write_bytes(raw)
        print(f'{slug}: pinned Sport Ireland trail {trail_id}', flush=True)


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
    parser.add_argument('--resume', action='store_true',
                        help='Reuse already-prepared route profiles')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or IRELAND_UK_TRAIL_TRANCHE))
    if unknown := set(regions) - set(IRELAND_UK_TRAIL_TRANCHE):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    acquire_route_sources()
    if not args.resume:
        prepare_maps()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='ireland-uk-trail-tranche-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock),
            regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
