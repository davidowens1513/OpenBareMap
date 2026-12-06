#!/usr/bin/env python3
"""Stage or publish five pilgrimage routes and four geographic area maps."""

from openbaremap import ROOT
from regions import PILGRIMAGE_AND_AREA_MAPS
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = PILGRIMAGE_AND_AREA_MAPS
COUNTRIES = {
    'via-podiensis': 'France',
    'via-tolosana-camino-aragones': 'France & Spain',
    'via-di-francesco': 'Italy',
    'camino-ignaciano': 'Spain',
    'fatima-ways': 'Portugal',
    'quebrada-de-humahuaca': 'Argentina',
    'mount-kenya': 'Kenya',
    'mount-fuji-five-lakes': 'Japan',
    'tiger-leaping-gorge': 'China',
}
GROUPS = {
    'western-europe': ('Western Europe', REGIONS[:5]),
    'south-america': ('South America', (REGIONS[5],)),
    'africa': ('Africa', (REGIONS[6],)),
    'asia': ('Asia', REGIONS[7:]),
}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/detailed_coverage_maps.py', 'scripts/explore_pages.py',
        'scripts/prepare_pilgrimage_and_area_maps.py',
        'scripts/build_pilgrimage_and_area_maps.py',
        'scripts/stage_pilgrimage_and_area_maps.py',
        'scripts/stage_map_collection.py', 'scripts/collection_delivery.py',
        'tests/test_pilgrimage_and_area_maps.py', 'tests/test_explore_pages.py',
        'tests/test_preview_publication.py', 'tests/test_collection_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/pilgrimage-and-area-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
