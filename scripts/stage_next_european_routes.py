#!/usr/bin/env python3
"""Stage or publish the 42-map next European routes release."""

import json
import sys

from openbaremap import ROOT
from prepare_next_european_routes import EDITIONS
from regions import NEXT_EUROPEAN_ROUTES, profile
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = NEXT_EUROPEAN_ROUTES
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
        'scripts/prepare_next_european_routes.py',
        'scripts/build_next_european_routes.py',
        'scripts/stage_next_european_routes.py',
        'tests/test_next_european_routes.py', 'tests/test_map_sets.py',
        'tests/test_area_groups.py', 'tests/test_explore_pages.py',
        'tests/test_catalogue_presentation.py',
        'tests/test_collection_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


def verify_permanent_ice_audits():
    for region in REGIONS:
        audit_path = ROOT / 'regions' / region / 'permanent-ice-audit.json'
        if not audit_path.is_file():
            raise ValueError(f'Missing permanent-ice audit: {region}')
        audit = json.loads(audit_path.read_text())
        if (audit.get('status') != 'reviewed' or not audit.get('enabled') or
                set(audit.get('deliveredCounts', {})) != {
                    'glacier', 'permanent_snow'}):
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        detected = sorted(
            kind for kind, count in audit['deliveredCounts'].items() if count)
        required = sorted(profile(region).get('requiredPermanentIce', []))
        if detected != required:
            raise ValueError(
                f'Permanent-ice policy mismatch: {region}; '
                f'detected {detected}, required {required}')
        if profile(region).get('requireSummitFeatures', True):
            report_path = ROOT / 'regions' / region / 'garmin/build-report.json'
            if not report_path.is_file():
                raise ValueError(f'Missing Garmin build report: {region}')
            report = json.loads(report_path.read_text())
            summits = report.get('inspection', {}).get(
                'pointInstancesAtHighestDetail', {}).get('0x6616', 0)
            if not summits:
                raise ValueError(f'Missing Garmin summit features: {region}')


if __name__ == '__main__':
    if tuple(EDITIONS) != REGIONS:
        raise ValueError('Prepared and registered European routes differ')
    if '--preflight' not in sys.argv:
        verify_permanent_ice_audits()
    collection_cli(
        __doc__, ROOT / 'work/next-european-routes-publication', REGIONS,
        COUNTRIES, {}, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
