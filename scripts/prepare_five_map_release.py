#!/usr/bin/env python3
"""Prepare the November 28 collection's regional build profiles."""

import json

from openbaremap import ROOT
from prepare_eight_map_release import prepare
from prepare_nine_map_release import validate
from regions import FIVE_MAP_RELEASE_REGIONS

TASMANIA = 'https://download.geofabrik.de/australia-oceania/australia/tasmania/'
US = 'https://download.geofabrik.de/north-america/us/'

REGIONS = {
    'northern-japan-alps': {
        'label': 'Northern Japan Alps', 'bundle': 'Northern-Japan-Alps',
        'family': 4908, 'zone': 53, 'bounds': [137.36, 36.02, 138.02, 36.93],
        'date': '2026-11-26', 'sources': ['chubu'],
        'base': 'https://download.geofabrik.de/asia/japan/chubu/',
        'language': 'ja', 'ice': True, 'required_ice': ['glacier'],
        'ice_note': 'Ice outlines from OpenStreetMap contributors, classified against published '
                    'glacier and perennial snowfield research in the Hida Mountains.',
        'glyphs': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz上高地白馬立山剱岳室堂槍ヶ穂北奥乗鞍',
        'coverage': 'The Hida Mountains from Hakuba, Mount Tsurugi and Tateyama to Kamikochi, the Yari–Hotaka range and Mount Norikura.',
        'destinations': {
            'hakuba': ('Hakuba', 137.862, 36.698),
            'tsurugi': ('Mount Tsurugi', 137.617, 36.624),
            'murodo': ('Murodo', 137.595, 36.577),
            'tateyama': ('Mount Tateyama', 137.619, 36.575),
            'yarigatake': ('Mount Yari', 137.647, 36.342),
            'kamikochi': ('Kamikochi', 137.633, 36.250),
            'norikura': ('Mount Norikura', 137.554, 36.106),
        },
        'inspection': ['Hakuba'],
    },
    'cradle-mountain-overland-track': {
        'label': 'Cradle Mountain & the Overland Track', 'bundle': 'Cradle-Mountain-Overland-Track',
        'family': 4909, 'zone': 55, 'bounds': [145.79, -42.23, 146.34, -41.50],
        'date': '2026-11-26', 'sources': ['tasmania'], 'base': TASMANIA,
        'cache': 'tasmania', 'terrain_cache': 'tasmania', 'language': 'en', 'ice': True,
        'coverage': 'Cradle Mountain, Dove Lake and the Overland Track from Ronny Creek to Narcissus, including Lake St Clair, Cynthia Bay and the lakeside walking route.',
        'destinations': {
            'ronny-creek': ('Ronny Creek', 145.949, -41.648),
            'dove-lake': ('Dove Lake', 145.965, -41.662),
            'cradle-mountain': ('Cradle Mountain', 145.951, -41.684),
            'mount-ossa': ('Mount Ossa', 146.034, -41.872),
            'narcissus': ('Narcissus Hut', 146.094, -42.024),
            'cynthia-bay': ('Cynthia Bay', 146.171, -42.118),
        },
        'inspection': ['Cradle Mountain'],
    },
    'us-sequoia-kings-canyon': {
        'label': 'Sequoia & Kings Canyon', 'bundle': 'US-Sequoia-Kings-Canyon',
        'family': 4910, 'zone': 11, 'bounds': [-119.24, 36.07, -118.05, 37.29],
        'date': '2026-11-20', 'sources': ['california'], 'base': US + 'california/',
        'cache': 'us-national-parks', 'terrain_cache': 'us-national-parks',
        'language': 'en', 'ice': True, 'required_ice': ['glacier'],
        'ice_note': 'Glacier outlines: Fountain, Glenn and McNeil inventory, from imagery '
                    'collected in 2013–2014 (CC0).',
        'coverage': 'Sequoia and Kings Canyon national parks and their main approaches, including Giant Forest, Grant Grove, Cedar Grove, Mineral King and Mount Whitney.',
        'destinations': {
            'three-rivers': ('Three Rivers', -118.904, 36.438),
            'giant-forest': ('Giant Forest', -118.751, 36.565),
            'grant-grove': ('Grant Grove', -118.974, 36.746),
            'cedar-grove': ('Cedar Grove', -118.665, 36.791),
            'mineral-king': ('Mineral King', -118.594, 36.450),
            'mount-whitney': ('Mount Whitney', -118.292, 36.579),
            'whitney-portal': ('Whitney Portal', -118.240, 36.586),
        },
        'inspection': ['Mount Whitney', 'Three Rivers'],
    },
    'us-shenandoah': {
        'label': 'Shenandoah', 'bundle': 'US-Shenandoah',
        'family': 4911, 'zone': 17, 'bounds': [-79.00, 37.91, -78.02, 39.02],
        'date': '2026-11-26', 'sources': ['virginia'], 'base': US + 'virginia/',
        'language': 'en', 'ice': True,
        'coverage': 'Shenandoah National Park from Front Royal to Rockfish Gap, including Skyline Drive, the Appalachian Trail through the park, Old Rag and the main eastern and western approaches.',
        'destinations': {
            'front-royal': ('Front Royal', -78.194, 38.918),
            'thornton-gap': ('Thornton Gap', -78.308, 38.662),
            'old-rag': ('Old Rag Mountain', -78.321, 38.552),
            'big-meadows': ('Big Meadows', -78.438, 38.516),
            'swift-run-gap': ('Swift Run Gap', -78.603, 38.357),
            'rockfish-gap': ('Rockfish Gap', -78.856, 38.033),
        },
        'inspection': ['Front Royal', 'Old Rag Mountain'],
    },
    'tasman-peninsula-three-capes': {
        'label': 'Tasman Peninsula & Three Capes Track', 'bundle': 'Tasman-Peninsula-Three-Capes',
        'family': 4912, 'zone': 55, 'bounds': [147.52, -43.30, 148.13, -42.83],
        'date': '2026-11-26', 'sources': ['tasmania'], 'base': TASMANIA,
        'cache': 'tasmania', 'terrain_cache': 'tasmania', 'language': 'en', 'ice': True,
        'coverage': 'The Tasman Peninsula, including Port Arthur, the Three Capes Track from Denmans Cove to Fortescue Bay via Cape Pillar and Cape Hauy, and the separate Cape Raoul walk.',
        'destinations': {
            'port-arthur': ('Port Arthur', 147.852, -43.149),
            'denmans-cove': ('Denmans Cove', 147.8908, -43.1389),
            'fortescue-bay': ('Fortescue Bay', 147.9619, -43.1421),
            'cape-pillar': ('Cape Pillar', 148.0107, -43.2215),
            'cape-hauy': ('Cape Hauy', 148.0051, -43.1389),
            'cape-raoul': ('Cape Raoul', 147.7991, -43.2419),
        },
        'overview_land': {
            'port-arthur': [147.852, -43.149],
            'denmans-cove': [147.899, -43.151],
            'fortescue-bay-coast': [147.959, -43.123],
            'cape-pillar-headland': [148.003, -43.221],
            'cape-hauy-headland': [147.999, -43.140],
            'cape-raoul-lookout': [147.7965, -43.2395],
        },
        'inspection': ['Port Arthur'],
    },
}


if __name__ == '__main__':
    identity_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identity_path.read_text())
    if tuple(REGIONS) != FIVE_MAP_RELEASE_REGIONS:
        raise ValueError('Collection region order differs from the registry')
    for slug, edition in REGIONS.items():
        validate(slug, edition)
        family = edition['family']
        identity = {
            'familyId': family,
            'productId': 1,
            'tileStartId': family * 10000 + 1,
            'tileEndId': family * 10000 + 9999,
        }
        if any(entry['familyId'] == family for key, entry in identities.items() if key != slug):
            raise ValueError(f'{slug}: Garmin family ID {family} is already in use')
        if slug in identities and identities[slug] != identity:
            raise ValueError(f'{slug}: existing Garmin identity differs')
        identities[slug] = identity
    for slug, edition in REGIONS.items():
        prepare(slug, edition)
    identity_path.write_text(json.dumps(identities, indent=2) + "\n")
