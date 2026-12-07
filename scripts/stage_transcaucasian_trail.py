#!/usr/bin/env python3
"""Stage or publish the implemented Transcaucasian Trail editions."""

from openbaremap import ROOT
from regions import TRANSCAUCASIAN_TRAIL
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = TRANSCAUCASIAN_TRAIL
COUNTRIES = {
    **dict.fromkeys(REGIONS[:3], 'Armenia'),
    **dict.fromkeys(REGIONS[3:6], 'Georgia'),
    **dict.fromkeys(REGIONS[6:], 'Azerbaijan'),
}
GROUPS = {'caucasus': ('Caucasus', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'scripts/regions.py', 'scripts/map_sets.py',
        'scripts/explore_pages.py', 'scripts/catalogue_presentation.py',
        'scripts/prepare_transcaucasian_trail.py', 'scripts/build_transcaucasian_trail.py',
        'scripts/stage_transcaucasian_trail.py', 'scripts/prepare_armenian_glyphs.py',
        'garmin/CheckRegionalBackgrounds.java', 'garmin/InspectMap.java',
        'scripts/build_region_garmin.py',
        'scripts/detailed_coverage_maps.py',
        'scripts/stage_map_collection.py',
        'tests/test_transcaucasian_trail.py',
        'tests/test_map_sets.py', 'tests/test_explore_pages.py', 'regions/transcaucasian-dilijan',
        'regions/transcaucasian-gegham-mountains', 'regions/transcaucasian-vayots-dzor',
        'regions/transcaucasian-upper-svaneti', 'regions/transcaucasian-imereti-racha',
        'regions/transcaucasian-samtskhe-javakheti', 'regions/transcaucasian-siyazan',
        'regions/transcaucasian-guba', 'regions/transcaucasian-gabala-oghuz',
        'regions/transcaucasian-sheki', 'regions/transcaucasian-gakh',
        'regions/transcaucasian-zagatala',
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/transcaucasian-trail-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
