#!/usr/bin/env python3
"""Stage or publish the 24-map Europe and Torres del Paine route wave."""

import json
import sys

from openbaremap import ROOT
from regions import NEXT_ROUTE_WAVE, profile, region_path
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = NEXT_ROUTE_WAVE
COUNTRIES = {region: profile(region)['country'] for region in REGIONS}


def verify_release_audits():
    for region in REGIONS:
        ice = json.loads(region_path(region, 'permanent-ice-audit.json').read_text())
        if ice.get('status') != 'reviewed' or not ice.get('enabled'):
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        summit = json.loads(region_path(region, 'named-summits-audit.json').read_text())
        if summit.get('status') != 'reviewed':
            raise ValueError(f'Unresolved named-summit audit: {region}')
        if profile(region).get('requireSummitFeatures') and not sum(summit['namedCounts'].values()):
            raise ValueError(f'No reviewed named summits: {region}')


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'docs/route-gpx-expansion-audit-2026-12-21.md',
        'maintenance/permanent-ice-audit-2026-12-21.json',
        'distribution/route-gpx-v1.json', 'distribution/map-sets-v1.json',
        'distribution/r2-assets.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
        'scripts/regions.py', 'scripts/map_sets.py', 'scripts/explore_pages.py',
        'scripts/catalogue_presentation.py', 'scripts/detailed_coverage_maps.py',
        'scripts/route_narratives.py', 'scripts/national_park_routes.py',
        'scripts/stage_map_collection.py', 'scripts/collection_delivery.py',
        'scripts/route_gpx.py', 'scripts/publish_route_gpx.py',
        'scripts/audit_catalogue_permanent_ice.py',
        'scripts/build_map_set_packages.py',
        'scripts/prepare_german_pyrenees_trails.py',
        'scripts/prepare_next_route_wave.py', 'scripts/build_next_route_wave.py',
        'scripts/stage_next_route_wave.py',
        'tests/test_next_route_wave.py', 'tests/test_next_route_programme.py',
        'tests/test_route_gpx.py', 'tests/test_map_sets.py',
        'tests/test_collection_publication.py', 'tests/test_area_groups.py',
        'tests/test_permanent_ice_catalogue_audit.py',
        'tests/test_explore_pages.py', 'tests/test_area_groups.py',
        'tests/test_catalogue_presentation.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    if len(REGIONS) != 24:
        raise ValueError('Prepared and registered route wave differs')
    if '--preflight' not in sys.argv:
        verify_release_audits()
    collection_cli(
        __doc__, ROOT / 'work/next-route-wave-publication', REGIONS, COUNTRIES, {},
        refresh_coverage=REGIONS, record_project=record_project,
        record_staged_project=True,
    )
