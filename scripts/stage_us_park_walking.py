#!/usr/bin/env python3
"""Stage six US park walking editions in the North America collection."""

from openbaremap import ROOT
from prepare_us_park_walking import GROUPS
from regions import US_PARK_WALKING
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = US_PARK_WALKING
COUNTRIES = dict.fromkeys(REGIONS, 'United States')


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/detailed_coverage_maps.py', 'scripts/prepare_us_park_walking.py',
        'scripts/build_us_park_walking.py', 'scripts/stage_us_park_walking.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/us-park-walking-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
