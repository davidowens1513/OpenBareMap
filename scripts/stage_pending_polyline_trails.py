#!/usr/bin/env python3
"""Stage or publish polyline-trail downloads and pages with app catalogues deferred."""

from openbaremap import ROOT
from regions import PENDING_POLYLINE_TRAILS, profile
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = PENDING_POLYLINE_TRAILS
COUNTRIES = {
    region: profile(region)['country']
    for region in REGIONS
}
GROUPS = {}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'docs/baregps-worldwide-2.0.2-release-handover.md',
        'distribution/map-sets-v1.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/prepare_inputs.py',
        'garmin/CheckRegionalBackgrounds.java',
        'scripts/regions.py', 'scripts/map_sets.py', 'scripts/explore_pages.py',
        'scripts/catalogue_presentation.py', 'scripts/detailed_coverage_maps.py',
        'scripts/openbaremap.py',
        'scripts/build_map_set_packages.py', 'scripts/build_region_garmin.py',
        'scripts/stage_map_collection.py', 'scripts/collection_delivery.py',
        'scripts/stage_us_national_parks.py',
        'scripts/prepare_pending_polyline_trails.py',
        'scripts/prepare_japanese_glyphs.py',
        'scripts/requirements-regions.txt',
        'scripts/fetch_osm_relation_family.py',
        'scripts/promote_pending_polyline_trails.py',
        'scripts/build_pending_polyline_trails.py',
        'scripts/stage_pending_polyline_trails.py',
        'tests/test_area_groups.py', 'tests/test_map_sets.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_validation.py',
        'regions/lake-waikaremoana-track', 'regions/paparoa-track',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(
        __doc__, ROOT / 'work/pending-polyline-trails-publication',
        REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
