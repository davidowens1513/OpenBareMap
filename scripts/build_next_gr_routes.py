#!/usr/bin/env python3
"""Lock sources and build the GR5, GR130, GR131, GR132, GR141 and GR93 maps."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess
from threading import Lock
from urllib.request import Request, urlopen

from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from prepare_next_gr_routes import (EDITIONS, GR5_RELATIONS,
                                    main as prepare_routes, route_paths)
from regions import NEXT_GR_ROUTES, region_path


WORK = ROOT / 'work/next-gr-routes'
USER_AGENT = 'OpenBareMap/2.0 (+https://openbaremap.com)'


def acquire_gr5_relations():
    GR5_RELATIONS.mkdir(parents=True, exist_ok=True)
    identifiers = sorted({
        root for spec in EDITIONS.values() if spec['routeInputs'] == 'gr5'
        for root, _roles in spec['roots']
    })
    for identifier in identifiers:
        path = GR5_RELATIONS / f'{identifier}.osm'
        if path.is_file():
            continue
        url = f'https://api.openstreetmap.org/api/0.6/relation/{identifier}/full'
        temporary = path.with_suffix('.osm.part')
        temporary.unlink(missing_ok=True)
        print(f'Downloading pinned GR5 relation {identifier}', flush=True)
        request = Request(url, headers={'User-Agent': USER_AGENT})
        with urlopen(request, timeout=300) as source, temporary.open('wb') as output:
            shutil.copyfileobj(source, output)
        if temporary.stat().st_size < 1_000:
            temporary.unlink(missing_ok=True)
            raise ValueError(f'Implausibly small OSM relation response: {identifier}')
        temporary.replace(path)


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
                # Source acquisition writes shared caches. Keep it serial while
                # allowing two CPU-heavy map builds to overlap.
                with source_lock:
                    fetch(region, log)
            else:
                print('Reusing the verified source and terrain locks.',
                      file=log, flush=True)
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
                        help='Reuse the already-prepared route profiles')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or NEXT_GR_ROUTES))
    if unknown := set(regions) - set(NEXT_GR_ROUTES):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    acquire_gr5_relations()
    missing = {
        path for region in regions for path in route_paths(EDITIONS[region])
        if not path.is_file()
    }
    if missing:
        raise FileNotFoundError('Missing route inputs: ' + ', '.join(map(str, sorted(missing))))
    if not args.resume:
        prepare_routes()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='next-gr-routes-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock),
            regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
