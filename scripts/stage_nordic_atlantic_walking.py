#!/usr/bin/env python3
"""Stage and publish the reviewed Nordic and Atlantic walking editions."""

from openbaremap import ROOT
from prepare_nordic_atlantic_walking import EDITIONS, GROUPS
from regions import NORDIC_ATLANTIC_WALKING
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = NORDIC_ATLANTIC_WALKING
COUNTRIES = {slug: edition['country'] for slug, edition in EDITIONS.items()}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/audit_nordic_atlantic_routes.py', 'scripts/detailed_coverage_maps.py',
        'scripts/prepare_western_europe_walking.py',
        'scripts/prepare_nordic_atlantic_walking.py', 'scripts/build_nordic_atlantic_walking.py',
        'scripts/stage_nordic_atlantic_walking.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/nordic-atlantic-walking-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
