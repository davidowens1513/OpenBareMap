#!/usr/bin/env python3
"""Stage or publish the complete nine-island Azores edition."""

from openbaremap import ROOT
from stage_map_collection import collection_cli


if __name__ == '__main__':
    collection_cli(
        __doc__, ROOT / 'work/azores-update-publication', ('azores',),
        {'azores': 'Portugal'}, {'atlantic-islands': ('Atlantic Islands', ('azores',))},
        refresh_coverage=('azores',),
    )
