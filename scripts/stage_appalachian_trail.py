#!/usr/bin/env python3
"""Stage or publish the complete eight-map Appalachian Trail collection."""

from openbaremap import ROOT
from regions import APPALACHIAN_TRAIL
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = APPALACHIAN_TRAIL
COUNTRIES = dict.fromkeys(REGIONS, 'United States')
GROUPS = {'north-america': ('North America', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/detailed_coverage_maps.py', 'scripts/acquire_appalachian_trail.py',
        'scripts/prepare_appalachian_trail.py', 'scripts/build_appalachian_trail.py',
        'scripts/stage_appalachian_trail.py', 'tests/test_appalachian_trail.py',
        'tests/test_preview_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/appalachian-trail-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
