#!/usr/bin/env python3
"""Lock sources and build Alta Via 1/2, Via degli Dei and GR10/GR11/HRP."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess
from threading import Lock
from urllib.request import Request, urlopen

from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT
from prepare_alta_via_via_degli_dei_hrp import (
    RELATIONS, RELATION_ROOTS, main as prepare_routes,
)
from regions import ALTA_VIA_VIA_DEGLI_DEI_HRP, ITALIAN_ROUTE_TRAILS, region_path


WORK = ROOT / 'work/alta-via-via-degli-dei-hrp'
USER_AGENT = 'OpenBareMap/2.0 (+https://openbaremap.com)'


def acquire_relations():
    RELATIONS.mkdir(parents=True, exist_ok=True)
    for identifier in RELATION_ROOTS:
        path = RELATIONS / f'{identifier}.osm'
        if path.is_file():
            continue
        temporary = path.with_suffix('.osm.part')
        temporary.unlink(missing_ok=True)
        url = f'https://api.openstreetmap.org/api/0.6/relation/{identifier}/full'
        print(f'Downloading pinned route relation {identifier}', flush=True)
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
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or ALTA_VIA_VIA_DEGLI_DEI_HRP))
    if unknown := set(regions) - set(ALTA_VIA_VIA_DEGLI_DEI_HRP):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    acquire_relations()
    if not args.resume:
        prepare_routes()
    WORK.mkdir(parents=True, exist_ok=True)
    italian = tuple(region for region in regions if region in ITALIAN_ROUTE_TRAILS)
    if italian:
        cache_inputs(italian, cache_region='italian-route-trails-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock),
            regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
