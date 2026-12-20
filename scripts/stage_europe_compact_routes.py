#!/usr/bin/env python3
"""Stage or publish the licence-cleared compact European route wave."""

import json
import sys

from openbaremap import ROOT
from regions import EUROPE_COMPACT_ROUTES, profile, region_path
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = EUROPE_COMPACT_ROUTES
COUNTRIES = {'mullerthal-trail': 'Luxembourg'}


def verify_release_audits():
    for region in REGIONS:
        ice = json.loads(region_path(region, 'permanent-ice-audit.json').read_text())
        if ice.get('status') != 'reviewed' or not ice.get('enabled'):
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        detected = sorted(kind for kind, count in ice['deliveredCounts'].items() if count)
        if detected != sorted(profile(region).get('requiredPermanentIce', [])):
            raise ValueError(f'Permanent-ice policy mismatch: {region}')
        summit = json.loads(region_path(region, 'named-summits-audit.json').read_text())
        if summit.get('status') != 'reviewed':
            raise ValueError(f'Unresolved named-summit audit: {region}')
        if profile(region).get('requireSummitFeatures') and not sum(
                summit['namedCounts'].values()):
            raise ValueError(f'No reviewed named summits: {region}')


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'docs/route-gpx-expansion-audit-2026-12-20.md',
        'distribution/route-gpx-v1.json', 'distribution/r2-assets.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
        'scripts/regions.py', 'scripts/explore_pages.py',
        'scripts/catalogue_presentation.py', 'scripts/detailed_coverage_maps.py',
        'scripts/route_narratives.py', 'scripts/stage_map_collection.py',
        'scripts/prepare_europe_compact_routes.py',
        'scripts/build_europe_compact_routes.py',
        'scripts/stage_europe_compact_routes.py',
        'tests/test_europe_compact_routes.py', 'tests/test_route_gpx.py',
        'tests/test_explore_pages.py', 'tests/test_area_groups.py',
        'tests/test_catalogue_presentation.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    if REGIONS != ('mullerthal-trail',):
        raise ValueError('Prepared and registered compact routes differ')
    if '--preflight' not in sys.argv:
        verify_release_audits()
    collection_cli(
        __doc__, ROOT / 'work/europe-compact-routes-publication',
        REGIONS, COUNTRIES, {}, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
