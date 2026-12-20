#!/usr/bin/env python3
"""Stage or publish ten additional Scotland and Ireland trail editions."""

import json

from openbaremap import ROOT
from prepare_uk_ireland_route_expansion import EDITIONS
from regions import UK_IRELAND_ROUTE_EXPANSION, profile, region_path
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = UK_IRELAND_ROUTE_EXPANSION
COUNTRIES = {slug: spec['country'] for slug, spec in EDITIONS.items()}
GROUPS = {'ireland-british-isles': ('Ireland & British Isles', REGIONS)}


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
        if profile(region).get('requireSummitFeatures') and not sum(summit['namedCounts'].values()):
            raise ValueError(f'No reviewed named summits: {region}')


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'docs/route-gpx-expansion-audit-2026-12-20.md',
        'maintenance/permanent-ice-audit-2026-12-20.json',
        'distribution/route-gpx-v1.json', 'distribution/r2-assets.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
        'garmin/InspectMap.java', 'scripts/regions.py', 'scripts/map_sets.py',
        'scripts/explore_pages.py', 'scripts/catalogue_presentation.py',
        'scripts/detailed_coverage_maps.py', 'scripts/route_narratives.py',
        'scripts/build_map_set_packages.py', 'scripts/collection_delivery.py',
        'scripts/build_region_garmin.py', 'scripts/build_app_legend.py',
        'scripts/stage_map_collection.py',
        'scripts/prepare_ireland_uk_trail_tranche.py',
        'scripts/prepare_uk_ireland_route_expansion.py',
        'scripts/build_uk_ireland_route_expansion.py',
        'scripts/stage_uk_ireland_route_expansion.py',
        'tests/test_uk_ireland_route_expansion.py', 'tests/test_map_sets.py',
        'tests/test_explore_pages.py', 'tests/test_route_gpx.py',
        'tests/test_catalogue_presentation.py', 'tests/test_area_groups.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    if tuple(EDITIONS) != REGIONS:
        raise ValueError('Prepared and registered route maps differ')
    verify_release_audits()
    collection_cli(
        __doc__, ROOT / 'work/uk-ireland-route-expansion-publication',
        REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
