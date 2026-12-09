#!/usr/bin/env python3
"""Stage or publish the catalogue-wide permanent-ice repair release."""

from openbaremap import ROOT
from regions import PERMANENT_ICE_POLICIES
from stage_map_collection import collection_cli
from stage_mediterranean_islands_batch import record_editions


REGIONS = tuple(sorted(
    region for region, policy in PERMANENT_ICE_POLICIES.items()
    if policy.get('permanentIce')
))
COUNTRIES = {
    **{region: 'Italy' for region in ('alta-via-1', 'alta-via-2')},
    'durmitor': 'Montenegro',
    'gr10-gr11-pyrenees': 'France, Spain & Andorra',
    **{region: 'France' for region in (
        'gr52-traversee-du-mercantour', 'gr54-oisans-ecrins',
        'gr58-tour-du-queyras', 'gr738-belledonne')},
    **{region: 'France' for region in REGIONS if region.startswith('gr5-')},
    'gr15-sendero-prepirenaico': 'Spain',
    'high-atlas-toubkal': 'Morocco',
    'john-muir-trail': 'United States',
    **{region: 'United States' for region in REGIONS
       if region.startswith('pacific-crest-trail-')},
    **{region: 'USA' for region in REGIONS
       if region.startswith('pacific-northwest-trail-')},
    'peaks-of-the-balkans': 'Albania, Montenegro & Kosovo',
    'quebrada-de-humahuaca': 'Argentina',
    'tiger-leaping-gorge': 'China',
}
if set(COUNTRIES) != set(REGIONS):
    raise ValueError('Choose a website country label for every ice-repair map')


def record_project(output):
    return record_editions(output, REGIONS) + [
        '.gitignore', 'README.md', 'coast-sources.lock.json',
        'docs/regional-editions.md', 'docs/development-history.md',
        'maintenance/permanent-ice-audit-2026-12-09.json',
        'distribution/r2-assets.json', 'distribution/map-sets-v1.json',
        'config/preview-regions.json', 'config/preview-region-groups.json',
        'garmin/map-identities.json',
        'scripts/regions.py', 'scripts/run_full_region.py',
        'scripts/build_region_geometry.py', 'scripts/validate_region.py',
        'scripts/audit_catalogue_permanent_ice.py',
        'scripts/sync_permanent_ice_policy.py',
        'scripts/upgrade_permanent_ice.py',
        'scripts/stage_catalogue_permanent_ice_repairs.py',
        'scripts/map_sets.py',
        *(f'regions/{region}' for region in REGIONS),
        *(f'releases/{region}' for region in REGIONS),
    ]


if __name__ == '__main__':
    collection_cli(
        __doc__, ROOT / 'work/catalogue-permanent-ice-publication',
        REGIONS, COUNTRIES, {}, record_project=record_project,
        record_staged_project=True,
    )
