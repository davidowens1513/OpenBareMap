#!/usr/bin/env python3
"""Lock sources and build the 42-map next European routes release."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
from threading import Lock

from audit_catalogue_permanent_ice import audit_region
from build_western_europe_walking import build, cache_inputs, fetch
from openbaremap import ROOT, write
from prepare_next_european_routes import main as prepare_routes
from regions import NEXT_EUROPEAN_ROUTES, profile, region_path


WORK = ROOT / 'work/next-european-routes'


def sources_ready(region):
    return all(region_path(region, name).is_file()
               for name in ('sources.lock.json', 'terrain-sources.lock.json'))


def audit_permanent_ice(region):
    """Record explicit glacier and permanent-snow counts before building."""
    record = audit_region(region)
    if record.get('status') != 'reviewed' or not record.get('enabled'):
        raise ValueError(
            f'{region}: permanent-ice audit did not pass: '
            f'{json.dumps(record, sort_keys=True)}')
    counts = record.get('deliveredCounts', {})
    if set(counts) != {'glacier', 'permanent_snow'}:
        raise ValueError(f'{region}: permanent-ice audit omitted a class count')
    write(region_path(region, 'permanent-ice-audit.json'), record)
    detected = sorted(kind for kind, count in counts.items() if count)
    required = sorted(profile(region).get('requiredPermanentIce', []))
    if detected != required:
        raise ValueError(
            f'{region}: permanent-ice policy requires {required}, but the '
            f'locked source audit detected {detected}; review every feature '
            'and update the explicit policy before building')
    print(
        f'{region}: permanent ice audited '
        f'(glacier={counts["glacier"]}, snow={counts["permanent_snow"]})',
        flush=True,
    )


def process(region, sources_only, source_lock):
    phase = 'sources' if sources_only else 'build'
    log_path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            if sources_only or not sources_ready(region):
                # Shared Geofabrik and Copernicus caches are write-once. Keep
                # acquisition serial while allowing two full builds to overlap.
                with source_lock:
                    fetch(region, log)
            else:
                print('Reusing the verified source and terrain locks.',
                      file=log, flush=True)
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
                        help='Reuse the already-prepared route profiles')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or NEXT_EUROPEAN_ROUTES))
    if unknown := set(regions) - set(NEXT_EUROPEAN_ROUTES):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    if not args.resume:
        prepare_routes()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='next-european-routes-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock),
            regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
