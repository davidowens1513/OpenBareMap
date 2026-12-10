#!/usr/bin/env python3
"""Stage or publish eight further UK and Ireland long-distance trails."""

from openbaremap import ROOT
from prepare_uk_ireland_next_trails import EDITIONS
from regions import UK_IRELAND_NEXT_TRAILS
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = UK_IRELAND_NEXT_TRAILS
COUNTRIES = {slug: spec['country'] for slug, spec in EDITIONS.items()}
GROUPS = {'ireland-british-isles': ('Ireland & British Isles', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'distribution/map-sets-v1.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
        'garmin/InspectMap.java', 'scripts/regions.py', 'scripts/map_sets.py',
        'scripts/explore_pages.py', 'scripts/catalogue_presentation.py',
        'scripts/detailed_coverage_maps.py', 'scripts/build_map_set_packages.py',
        'scripts/collection_delivery.py', 'scripts/build_region_garmin.py',
        'scripts/build_app_legend.py', 'scripts/stage_map_collection.py',
        'scripts/prepare_ireland_uk_trail_tranche.py',
        'scripts/prepare_uk_ireland_next_trails.py',
        'scripts/build_uk_ireland_next_trails.py',
        'scripts/stage_uk_ireland_next_trails.py',
        'tests/test_uk_ireland_next_trails.py', 'tests/test_map_sets.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_area_groups.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/uk-ireland-next-trails-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
