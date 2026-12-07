#!/usr/bin/env python3
"""Stage or publish the Australia and New Zealand trail batch."""

from openbaremap import ROOT
from regions import OCEANIA_TRAILS
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = OCEANIA_TRAILS
COUNTRIES = {
    **dict.fromkeys((region for region in REGIONS if not region.startswith('te-araroa-')
                     and region not in {'paparoa-track', 'lake-waikaremoana-track',
                                        'rakiura-stewart-island', 'queen-charlotte-track'}),
                    'Australia'),
    **dict.fromkeys((region for region in REGIONS if region.startswith('te-araroa-')
                     or region in {'paparoa-track', 'lake-waikaremoana-track',
                                   'rakiura-stewart-island', 'queen-charlotte-track'}),
                    'New Zealand'),
}
GROUPS = {'oceania': ('Oceania', REGIONS)}


def record_project(output):
    generated = record_editions(output, REGIONS)
    return generated + [
        '.gitignore', 'README.md', 'docs/regional-editions.md',
        'distribution/map-sets-v1.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json', 'garmin/prepare_inputs.py',
        'garmin/CheckRegionalBackgrounds.java',
        'scripts/regions.py', 'scripts/map_sets.py', 'scripts/explore_pages.py',
        'scripts/catalogue_presentation.py', 'scripts/prepare_oceania_trails.py',
        'scripts/build_oceania_trails.py', 'scripts/stage_oceania_trails.py',
        'scripts/collection_delivery.py',
        'scripts/detailed_coverage_maps.py', 'scripts/build_map_set_packages.py',
        'scripts/prepare_transcaucasian_trail.py', 'scripts/build_region_garmin.py',
        'scripts/build_app_legend.py', 'scripts/stage_map_collection.py',
        'tests/test_oceania_trails.py', 'tests/test_map_sets.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_transcaucasian_trail.py', 'tests/test_area_groups.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
        *(f'regions/{region}' for region in (
            'transcaucasian-dilijan', 'transcaucasian-gegham-mountains',
            'transcaucasian-vayots-dzor', 'transcaucasian-upper-svaneti',
            'transcaucasian-imereti-racha', 'transcaucasian-samtskhe-javakheti',
            'transcaucasian-siyazan', 'transcaucasian-guba',
            'transcaucasian-gabala-oghuz', 'transcaucasian-sheki',
            'transcaucasian-gakh', 'transcaucasian-zagatala')),
        *(f'releases/{region}' for region in (
            'transcaucasian-dilijan', 'transcaucasian-gegham-mountains',
            'transcaucasian-vayots-dzor', 'transcaucasian-upper-svaneti',
            'transcaucasian-imereti-racha', 'transcaucasian-samtskhe-javakheti',
            'transcaucasian-siyazan', 'transcaucasian-guba',
            'transcaucasian-gabala-oghuz', 'transcaucasian-sheki',
            'transcaucasian-gakh', 'transcaucasian-zagatala')),
    ]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/oceania-trails-publication',
                   REGIONS, COUNTRIES, GROUPS, refresh_coverage=REGIONS,
                   record_project=record_project, record_staged_project=True)
