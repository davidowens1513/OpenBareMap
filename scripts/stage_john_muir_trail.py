#!/usr/bin/env python3
"""Stage or publish the John Muir Trail edition."""

from openbaremap import ROOT
from regions import JOHN_MUIR_TRAIL
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = JOHN_MUIR_TRAIL
COUNTRIES = {'john-muir-trail': 'United States'}
GROUPS = {'north-america': ('North America', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/detailed_coverage_maps.py', 'scripts/acquire_john_muir_trail.py',
        'scripts/prepare_john_muir_trail.py', 'scripts/build_john_muir_trail.py',
        'scripts/stage_john_muir_trail.py', 'scripts/collection_delivery.py',
        'tests/test_john_muir_trail.py', 'tests/test_preview_publication.py',
        'regions/john-muir-trail', 'releases/john-muir-trail',
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/john-muir-trail-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
