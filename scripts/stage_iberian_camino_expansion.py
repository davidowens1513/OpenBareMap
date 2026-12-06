#!/usr/bin/env python3
"""Stage or publish the nine-map Iberian Camino expansion."""

from openbaremap import ROOT
from regions import IBERIAN_CAMINO_EXPANSION
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = IBERIAN_CAMINO_EXPANSION
COUNTRIES = dict.fromkeys(REGIONS, 'Spain')
GROUPS = {'western-europe': ('Western Europe', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/detailed_coverage_maps.py', 'scripts/prepare_iberian_camino_expansion.py',
        'scripts/build_iberian_camino_expansion.py', 'scripts/stage_iberian_camino_expansion.py',
        'tests/test_iberian_camino_expansion.py',
        'tests/test_preview_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/iberian-camino-expansion-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
