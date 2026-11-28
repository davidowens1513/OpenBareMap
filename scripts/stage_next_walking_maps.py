#!/usr/bin/env python3
"""Stage or publish Tongariro and the seven accompanying walking maps."""

from openbaremap import ROOT
from prepare_next_walking_maps import GROUPS
from regions import NEXT_WALKING_MAPS
from stage_map_collection import collection_cli


COUNTRIES = {
    'tongariro': 'New Zealand',
    'saxon-bohemian-switzerland': 'Germany / Czechia',
    'hornstrandir': 'Iceland',
    'abel-tasman-coast-track': 'New Zealand',
    'blue-mountains': 'Australia',
    'larapinta-trail': 'Australia',
    'chianti-via-romea-sanese': 'Italy',
    'manaslu-circuit': 'Nepal',
}


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/next-walking-maps-publication', NEXT_WALKING_MAPS, COUNTRIES, GROUPS)
