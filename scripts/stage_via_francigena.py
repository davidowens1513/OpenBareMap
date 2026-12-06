#!/usr/bin/env python3
"""Stage or publish the complete nine-map Via Francigena collection."""

from openbaremap import ROOT
from regions import VIA_FRANCIGENA
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = VIA_FRANCIGENA
COUNTRIES = {
    REGIONS[0]: 'United Kingdom & France',
    REGIONS[1]: 'France',
    REGIONS[2]: 'France & Switzerland',
    REGIONS[3]: 'Switzerland & Italy',
    **dict.fromkeys(REGIONS[4:], 'Italy'),
}
GROUPS = {'western-europe': ('Western Europe', REGIONS)}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'garmin/CheckRegionalBackgrounds.java', 'scripts/regions.py',
        'scripts/detailed_coverage_maps.py', 'scripts/acquire_via_francigena.py',
        'scripts/prepare_via_francigena.py', 'scripts/build_via_francigena.py',
        'scripts/stage_via_francigena.py', 'scripts/stage_map_collection.py',
        'tests/test_via_francigena.py',
        'tests/test_preview_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/via-francigena-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
