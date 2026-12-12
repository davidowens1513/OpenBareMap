#!/usr/bin/env python3
"""Stage or publish Israel National Trail, Via Adriatica and Tokai Nature Trail."""

from openbaremap import ROOT
from regions import ISRAEL_NATIONAL_TRAIL, THREE_MAJOR_TRAILS, TOKAI_NATURE_TRAIL, VIA_ADRIATICA
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = THREE_MAJOR_TRAILS
COUNTRIES = {
    **{slug: 'Israel' for slug in ISRAEL_NATIONAL_TRAIL},
    **{slug: 'Croatia' for slug in VIA_ADRIATICA},
    **{slug: 'Japan' for slug in TOKAI_NATURE_TRAIL},
}
GROUPS = {
    'eastern-europe': ('Eastern Europe', VIA_ADRIATICA),
    'asia-africa': ('Asia & Africa', ISRAEL_NATIONAL_TRAIL + TOKAI_NATURE_TRAIL),
}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'distribution/map-sets-v1.json', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'garmin/InspectMap.java',
        'scripts/regions.py', 'scripts/map_sets.py', 'scripts/explore_pages.py',
        'scripts/national_park_routes.py',
        'scripts/catalogue_presentation.py', 'scripts/detailed_coverage_maps.py',
        'scripts/build_map_set_packages.py', 'scripts/collection_delivery.py',
        'scripts/build_region_garmin.py', 'scripts/build_app_legend.py',
        'scripts/stage_map_collection.py', 'scripts/prepare_three_major_trails.py',
        'scripts/build_three_major_trails.py', 'scripts/stage_three_major_trails.py',
        'tests/test_three_major_trails.py', 'tests/test_map_sets.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_collection_publication.py',
        'tests/test_area_groups.py', 'tests/test_global_gap_maps.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/three-major-trails-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
