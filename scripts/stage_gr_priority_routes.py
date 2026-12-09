#!/usr/bin/env python3
"""Stage or publish the ten priority GR route maps."""

from openbaremap import ROOT
from regions import GR_PRIORITY_ROUTES, profile
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = GR_PRIORITY_ROUTES
COUNTRIES = {region: profile(region)['country'] for region in REGIONS}


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'coast-sources.lock.json',
        'docs/regional-editions.md', 'config/preview-regions.json',
        'config/preview-region-groups.json', 'garmin/map-identities.json',
        'scripts/regions.py', 'scripts/area_groups.py',
        'scripts/explore_pages.py', 'scripts/catalogue_presentation.py',
        'scripts/detailed_coverage_maps.py',
        'scripts/stage_map_collection.py', 'scripts/collection_delivery.py',
        'scripts/validate_region.py',
        'scripts/build_app_legend.py', 'scripts/build_region_garmin.py',
        'garmin/CheckRegionalBackgrounds.java', 'garmin/ValidateMapSet.java',
        'scripts/prepare_gr_priority_routes.py',
        'scripts/build_gr_priority_routes.py',
        'scripts/stage_gr_priority_routes.py',
        'tests/test_gr_priority_routes.py', 'tests/test_area_groups.py',
        'tests/test_explore_pages.py', 'tests/test_catalogue_presentation.py',
        'tests/test_collection_publication.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(
        __doc__, ROOT / 'work/gr-priority-routes-publication', REGIONS,
        COUNTRIES, {}, refresh_coverage=REGIONS,
        record_project=record_project, record_staged_project=True,
    )
