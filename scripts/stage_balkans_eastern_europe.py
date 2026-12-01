#!/usr/bin/env python3
"""Stage eight editions in Balkans & Türkiye and Eastern Europe."""

from openbaremap import ROOT
from prepare_balkans_eastern_europe import EDITIONS, GROUPS
from regions import BALKANS_EASTERN_EUROPE
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = BALKANS_EASTERN_EUROPE
COUNTRIES = {slug: edition['country'] for slug, edition in EDITIONS.items()}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py', 'scripts/detailed_coverage_maps.py',
        'scripts/acquire_balkans_eastern_europe.py', 'scripts/prepare_balkans_eastern_europe.py',
        'scripts/build_western_europe_walking.py', 'scripts/build_balkans_eastern_europe.py',
        'scripts/stage_balkans_eastern_europe.py', 'scripts/prepare_terra_saxonum.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/balkans-eastern-europe-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
