#!/usr/bin/env python3
"""Stage or publish seven worldwide pilgrimage-route editions."""

import json

from openbaremap import ROOT
from prepare_pilgrimage_routes_2026 import EDITIONS
from regions import PILGRIMAGE_ROUTES_2026, profile, region_path
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = PILGRIMAGE_ROUTES_2026
COUNTRIES = {region: profile(region)['country'] for region in REGIONS}


def verify_release_audits():
    for region in REGIONS:
        ice = json.loads(region_path(region, 'permanent-ice-audit.json').read_text())
        if ice.get('status') != 'reviewed' or not ice.get('enabled'):
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        detected = sorted(kind for kind, count in ice['deliveredCounts'].items() if count)
        if detected != sorted(profile(region).get('requiredPermanentIce', [])):
            raise ValueError(f'Permanent-ice policy mismatch: {region}')
        summit = json.loads(region_path(region, 'named-summits-audit.json').read_text())
        if summit.get('status') != 'reviewed' or not sum(summit['namedCounts'].values()):
            raise ValueError(f'No reviewed named summits: {region}')
        report = json.loads(region_path(region, 'garmin/build-report.json').read_text())
        if not report.get('inspection', {}).get(
                'pointInstancesAtHighestDetail', {}).get('0x6616', 0):
            raise ValueError(f'Missing Garmin summit features: {region}')


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'coast-sources.lock.json',
        'docs/regional-editions.md', 'distribution/r2-assets.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
        'scripts/regions.py', 'scripts/area_groups.py', 'scripts/explore_pages.py',
        'scripts/catalogue_presentation.py', 'scripts/detailed_coverage_maps.py',
        'scripts/prepare_pilgrimage_routes_2026.py',
        'scripts/build_pilgrimage_routes_2026.py',
        'scripts/stage_pilgrimage_routes_2026.py',
        'scripts/stage_map_collection.py', 'scripts/collection_delivery.py',
        'tests/test_pilgrimage_routes_2026.py', 'tests/test_explore_pages.py',
        'tests/test_area_groups.py', 'tests/test_catalogue_presentation.py',
        'tests/test_collection_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    if tuple(EDITIONS) != REGIONS:
        raise ValueError('Prepared and registered pilgrimage maps differ')
    verify_release_audits()
    collection_cli(
        __doc__, ROOT / 'work/pilgrimage-routes-2026-publication',
        REGIONS, COUNTRIES, {}, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
