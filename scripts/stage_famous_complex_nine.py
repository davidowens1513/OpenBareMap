#!/usr/bin/env python3
"""Stage or publish the nine E5, Turkey and Peru trail editions."""

from openbaremap import ROOT
from prepare_famous_complex_nine import EDITIONS
from regions import FAMOUS_COMPLEX_NINE
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = FAMOUS_COMPLEX_NINE
COUNTRIES = {slug: spec['country'] for slug, spec in EDITIONS.items()}
GROUPS = {
    'european-alps': ('European Alps', tuple(
        slug for slug, spec in EDITIONS.items() if spec['group'] == 'European Alps')),
    'asia-africa': ('Asia & Africa', tuple(
        slug for slug, spec in EDITIONS.items() if spec['group'] == 'Asia & Africa')),
    'south-america': ('South America', tuple(
        slug for slug, spec in EDITIONS.items() if spec['group'] == 'South America')),
}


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
        'scripts/prepare_famous_complex_nine.py',
        'scripts/build_famous_complex_nine.py',
        'scripts/stage_famous_complex_nine.py',
        'tests/test_famous_complex_nine.py', 'tests/test_map_sets.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_area_groups.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/famous-complex-nine-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
