#!/usr/bin/env python3
"""Stage or publish the Camino Primitivo edition."""

from openbaremap import ROOT
from stage_map_collection import collection_cli


REGIONS = ('camino-primitivo',)
COUNTRIES = dict.fromkeys(REGIONS, 'Spain')
GROUPS = {'western-europe': ('Western Europe', REGIONS)}


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/camino-primitivo-publication', REGIONS, COUNTRIES, GROUPS,
                   refresh_coverage=REGIONS)
