#!/usr/bin/env python3
"""Stage or publish the Réunion, Gros Morne and six other walking editions."""

from openbaremap import ROOT
from prepare_worldwide_walking_batch import COUNTRIES, GROUPS
from regions import WORLDWIDE_WALKING_BATCH
from stage_map_collection import collection_cli


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/worldwide-walking-batch-publication',
                   WORLDWIDE_WALKING_BATCH, COUNTRIES, GROUPS)
