#!/usr/bin/env python3
"""Stage or publish the UK and Ireland National Parks collection."""

from openbaremap import ROOT
from prepare_uk_ireland_national_parks import COUNTRIES, GROUPS
from regions import UK_IRELAND_NATIONAL_PARKS
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = UK_IRELAND_NATIONAL_PARKS


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'garmin/InspectMap.java',
        'scripts/build_region_garmin.py', 'scripts/validate_region.py', 'scripts/regions.py',
        'scripts/detailed_coverage_maps.py', 'scripts/explore_pages.py',
        'scripts/prepare_uk_ireland_national_parks.py',
        'scripts/build_uk_ireland_national_parks.py',
        'scripts/stage_uk_ireland_national_parks.py',
        'tests/test_explore_pages.py',
        'tests/test_uk_ireland_national_parks.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/uk-ireland-national-parks-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
