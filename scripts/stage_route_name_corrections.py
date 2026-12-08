#!/usr/bin/env python3
"""Stage or publish corrected sortable route names and collection membership."""

from openbaremap import ROOT
from catalogue_presentation import website_countries
from relabel_app_packages import REGIONS
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


COUNTRIES = website_countries(
    ROOT / 'work/release-2.0.2/AppsByOnzy-Website/openbaremap/maps')
GROUPS = {}


def record_project(output):
    return record_editions(output, REGIONS) + [
        'README.md',
        'config/preview-region-groups.json',
        'config/preview-regions.json',
        'distribution/map-sets-v1.json',
        'scripts/build_app_distribution.py',
        'scripts/build_map_set_packages.py',
        'scripts/correct_route_set_names.py',
        'scripts/map_sets.py',
        'scripts/prepare_pending_polyline_trails.py',
        'scripts/prepare_transcaucasian_trail.py',
        'scripts/promote_pending_polyline_trails.py',
        'scripts/publish_route_name_assets.py',
        'scripts/relabel_app_packages.py',
        'scripts/stage_mountain_editions.py',
        'scripts/stage_route_name_corrections.py',
        'tests/test_area_groups.py',
        'tests/test_map_sets.py',
        *(f'regions/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(
        __doc__, ROOT / 'work/route-name-corrections/publication',
        REGIONS, COUNTRIES, GROUPS,
        record_project=record_project, record_staged_project=True,
    )
