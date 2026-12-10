#!/usr/bin/env python3
"""Stage or publish the complete Sentiero Italia map set."""

from openbaremap import ROOT
from regions import SENTIERO_ITALIA, profile
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = SENTIERO_ITALIA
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
        'scripts/prepare_sentiero_italia.py', 'scripts/build_sentiero_italia.py',
        'scripts/stage_sentiero_italia.py', 'tests/test_sentiero_italia.py',
        'tests/test_map_sets.py', 'tests/test_area_groups.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_collection_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(
        __doc__, ROOT / 'work/sentiero-italia-publication', REGIONS,
        COUNTRIES, {}, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
