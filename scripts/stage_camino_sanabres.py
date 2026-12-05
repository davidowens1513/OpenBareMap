#!/usr/bin/env python3
"""Stage or publish the complete Camino Sanabrés edition."""

from openbaremap import ROOT
from regions import CAMINO_SANABRES
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = CAMINO_SANABRES
COUNTRIES = dict.fromkeys(REGIONS, 'Spain')
GROUPS = {'western-europe': ('Western Europe', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/prepare_camino_sanabres.py', 'scripts/build_camino_sanabres.py',
        'scripts/stage_camino_sanabres.py', 'scripts/stage_map_collection.py',
        'scripts/collection_delivery.py',
        'scripts/detailed_coverage_maps.py', 'tests/test_camino_sanabres.py',
        'tests/test_collection_publication.py', 'tests/test_preview_publication.py',
        'regions/camino-sanabres', 'releases/camino-sanabres',
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT/'work/camino-sanabres-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
