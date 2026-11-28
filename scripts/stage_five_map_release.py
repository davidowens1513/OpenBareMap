#!/usr/bin/env python3
"""Stage or publish the five-map November 28 collection."""

from openbaremap import ROOT
from regions import FIVE_MAP_RELEASE_REGIONS
from stage_map_collection import collection_cli

COUNTRIES = {
    'northern-japan-alps': 'Japan',
    'cradle-mountain-overland-track': 'Australia',
    'us-sequoia-kings-canyon': 'USA',
    'us-shenandoah': 'USA',
    'tasman-peninsula-three-capes': 'Australia',
}
GROUPS = {
    'asia': ('Asia', ('northern-japan-alps',)),
    'north-america': ('North America', ('us-sequoia-kings-canyon', 'us-shenandoah')),
    'oceania': ('Oceania', ('cradle-mountain-overland-track', 'tasman-peninsula-three-capes')),
}

if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/five-map-publication', FIVE_MAP_RELEASE_REGIONS, COUNTRIES, GROUPS)
