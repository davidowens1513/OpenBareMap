#!/usr/bin/env python3
"""Stage five Western Europe walking editions."""

from openbaremap import ROOT
from regions import WESTERN_EUROPE_WALKING
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


COUNTRIES = {
    'camino-ingles': 'Spain',
    'camino-de-invierno': 'Spain',
    'serra-da-estrela': 'Portugal',
    'montserrat-sant-llorenc-del-munt': 'Spain',
    'vosges-hautes-chaumes': 'France',
}
REGIONS = WESTERN_EUROPE_WALKING
GROUPS = {'western-europe': ('Western Europe', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'scripts/prepare_western_europe_walking.py', 'scripts/stage_western_europe_walking.py',
        'scripts/build_western_europe_walking.py', 'scripts/detailed_coverage_maps.py',
        'scripts/regions.py', 'config/preview-region-groups.json', 'garmin/map-identities.json', 'garmin/prepare_inputs.py',
        'garmin/CheckRegionalBackgrounds.java',
        'scripts/collection_delivery.py', 'scripts/stage_map_collection.py',
        'scripts/stage_mediterranean_islands_batch.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/western-europe-walking-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS, record_project=record_project,
                   record_staged_project=True)
