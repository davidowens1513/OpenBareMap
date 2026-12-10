#!/usr/bin/env python3
"""Stage or publish eight editions covering seven global catalogue gaps."""

import json
import sys

from openbaremap import ROOT
from prepare_global_gap_maps import EDITIONS
from regions import GLOBAL_GAP_MAPS, profile
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = GLOBAL_GAP_MAPS
COUNTRIES = {region: profile(region)['country'] for region in REGIONS}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'coast-sources.lock.json',
        'docs/regional-editions.md',
        'distribution/map-sets-v1.json', 'distribution/r2-assets.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
        'garmin/ValidateMapSet.java', 'scripts/regions.py',
        'scripts/area_groups.py', 'scripts/map_sets.py',
        'scripts/explore_pages.py', 'scripts/catalogue_presentation.py',
        'scripts/detailed_coverage_maps.py', 'scripts/build_map_set_packages.py',
        'scripts/stage_map_collection.py', 'scripts/collection_delivery.py',
        'scripts/validate_region.py', 'scripts/build_app_legend.py',
        'scripts/build_region_garmin.py',
        'scripts/prepare_global_gap_maps.py',
        'scripts/prepare_ethiopic_glyphs.py',
        'scripts/build_global_gap_maps.py',
        'scripts/stage_global_gap_maps.py',
        'tests/test_global_gap_maps.py', 'tests/test_map_sets.py',
        'tests/test_area_groups.py', 'tests/test_explore_pages.py',
        'tests/test_catalogue_presentation.py',
        'tests/test_collection_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


def verify_release_audits():
    for region in REGIONS:
        ice_path = ROOT / 'regions' / region / 'permanent-ice-audit.json'
        if not ice_path.is_file():
            raise ValueError(f'Missing permanent-ice audit: {region}')
        ice = json.loads(ice_path.read_text())
        if (ice.get('status') != 'reviewed' or not ice.get('enabled') or
                set(ice.get('deliveredCounts', {})) != {
                    'glacier', 'permanent_snow'}):
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        detected = sorted(
            kind for kind, count in ice['deliveredCounts'].items() if count)
        required = sorted(profile(region).get('requiredPermanentIce', []))
        if detected != required:
            raise ValueError(
                f'Permanent-ice policy mismatch: {region}; '
                f'detected {detected}, required {required}')

        summit_path = ROOT / 'regions' / region / 'named-summits-audit.json'
        if not summit_path.is_file():
            raise ValueError(f'Missing named-summits audit: {region}')
        summit = json.loads(summit_path.read_text())
        if (summit.get('status') != 'reviewed' or
                not sum(summit.get('namedCounts', {}).values())):
            raise ValueError(f'No reviewed named summits: {region}')
        report_path = ROOT / 'regions' / region / 'garmin/build-report.json'
        if not report_path.is_file():
            raise ValueError(f'Missing Garmin build report: {region}')
        report = json.loads(report_path.read_text())
        rendered = report.get('inspection', {}).get(
            'pointInstancesAtHighestDetail', {}).get('0x6616', 0)
        if not rendered:
            raise ValueError(f'Missing Garmin summit features: {region}')


if __name__ == '__main__':
    if tuple(EDITIONS) != REGIONS:
        raise ValueError('Prepared and registered global gap maps differ')
    if '--preflight' not in sys.argv:
        verify_release_audits()
    collection_cli(
        __doc__, ROOT / 'work/global-gap-maps-publication', REGIONS,
        COUNTRIES, {}, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
