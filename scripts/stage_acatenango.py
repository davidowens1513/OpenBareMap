#!/usr/bin/env python3
"""Stage or publish the standalone Acatenango Trail map release."""

import json
import sys

from openbaremap import ROOT
from regions import ACATENANGO_RELEASE, profile, region_path
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = ACATENANGO_RELEASE
COUNTRIES = {region: profile(region)['country'] for region in REGIONS}


def verify_release_audits():
    for region in REGIONS:
        ice = json.loads(region_path(region, 'permanent-ice-audit.json').read_text())
        if ice.get('status') != 'reviewed' or not ice.get('enabled'):
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        summit = json.loads(region_path(region, 'named-summits-audit.json').read_text())
        if summit.get('status') != 'reviewed' or not sum(summit['namedCounts'].values()):
            raise ValueError(f'Unresolved named-summit audit: {region}')


def record_project(output):
    return record_editions(output, REGIONS) + [
        'README.md', 'docs/regional-editions.md',
        'docs/acatenango-release-2026-12-21.md',
        'maintenance/permanent-ice-audit-2026-12-21.json',
        'distribution/route-gpx-v1.json', 'distribution/r2-assets.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
        'scripts/regions.py', 'scripts/detailed_coverage_maps.py',
        'scripts/catalogue_presentation.py',
        'scripts/route_narratives.py', 'scripts/prepare_german_pyrenees_trails.py',
        'scripts/prepare_acatenango.py', 'scripts/build_acatenango.py',
        'scripts/stage_acatenango.py', 'tests/test_acatenango.py',
        'tests/test_area_groups.py', 'tests/test_catalogue_presentation.py',
        'tests/test_route_gpx.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    if '--preflight' not in sys.argv:
        verify_release_audits()
    collection_cli(
        __doc__, ROOT / 'work/acatenango-publication', REGIONS, COUNTRIES, {},
        refresh_coverage=REGIONS, record_project=record_project,
        record_staged_project=True,
    )
