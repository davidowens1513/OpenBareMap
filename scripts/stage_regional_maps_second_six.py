#!/usr/bin/env python3
"""Stage or publish the four unpublished second-six regional priorities."""

from datetime import datetime, timezone
import json
import sys

from openbaremap import ROOT, digest, write
from prepare_regional_maps_second_six import EDITIONS
from regions import REGIONAL_MAPS_SECOND_SIX_NEW, region_path
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = REGIONAL_MAPS_SECOND_SIX_NEW
COUNTRIES = {slug: spec['country'] for slug, spec in EDITIONS.items()}
GROUPS = {}


def verify_release_audits():
    for region in REGIONS:
        ice = json.loads(region_path(region, 'permanent-ice-audit.json').read_text())
        if ice.get('status') != 'reviewed' or not ice.get('enabled'):
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        summit = json.loads(region_path(region, 'named-summits-audit.json').read_text())
        if summit.get('status') != 'reviewed':
            raise ValueError(f'Unresolved named-summit audit: {region}')


def record_permanent_ice_audit(output):
    path = ROOT / 'maintenance/permanent-ice-audit-2026-12-21.json'
    report = json.loads(path.read_text())
    for region in REGIONS:
        record = json.loads(region_path(region, 'permanent-ice-audit.json').read_text())
        if record.get('status') != 'reviewed':
            raise ValueError(f'Unresolved permanent-ice audit: {region}')
        report['regions'][region] = record
    report['regions'] = dict(sorted(report['regions'].items()))
    report['catalogueSHA256'] = digest(output / 'app-bundles-catalog.json')
    report['createdUTC'] = datetime.now(timezone.utc).isoformat()
    report['summary'] = {
        'publishedEditions': len(report['regions']),
        'reviewed': sum(row['status'].startswith('reviewed')
                        for row in report['regions'].values()),
        'needsRebuild': sum(row['status'] == 'needs-rebuild'
                            for row in report['regions'].values()),
        'sourceProblems': sum(row['status'] in {
            'missing-source-lock', 'missing-osm-source', 'source-hash-mismatch',
            'audit-error',
        } for row in report['regions'].values()),
    }
    write(path, report)
    return str(path.relative_to(ROOT))


def record_project(output):
    ice_audit = record_permanent_ice_audit(output)
    return record_editions(output, REGIONS) + [
        'README.md', 'docs/regional-editions.md',
        'docs/regional-maps-second-six-2026-12-21.md', ice_audit,
        'distribution/r2-assets.json', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/explore_pages.py', 'scripts/catalogue_presentation.py',
        'scripts/detailed_coverage_maps.py',
        'scripts/prepare_regional_maps_first_six.py',
        'scripts/prepare_regional_maps_second_six.py',
        'scripts/build_regional_maps_second_six.py',
        'scripts/stage_regional_maps_second_six.py',
        'tests/test_regional_maps_second_six.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_area_groups.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    if '--preflight' not in sys.argv:
        verify_release_audits()
    collection_cli(
        __doc__, ROOT / 'work/regional-maps-second-six-publication',
        REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
