#!/usr/bin/env python3
"""Prepare the eight November 28 walking-area profiles and preview groups."""

import json

from openbaremap import ROOT
from prepare_eight_map_release import prepare
from prepare_nine_map_release import validate
from regions import NEXT_WALKING_MAPS
from stage_mountain_editions import preview_url


GEOFABRIK = 'https://download.geofabrik.de/'
LETTER_CHECK = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
NZ = {'date': '2026-11-19', 'sources': ['new-zealand'], 'cache': 'fiordland',
      'terrain_cache': 'new-zealand', 'base': GEOFABRIK + 'australia-oceania/new-zealand/',
      'language': 'en', 'glyphs': LETTER_CHECK + 'ĀĒĪŌŪāēīōū'}
AU = GEOFABRIK + 'australia-oceania/australia/'
REGIONS = {
    'tongariro': {
        **NZ, 'label': 'Tongariro National Park', 'bundle': 'Tongariro', 'family': 4913, 'zone': 60,
        'bounds': [175.24, -39.47, 175.86, -38.92], 'ice': True, 'required_ice': ['glacier'],
        'ice_note': 'Mapped ice: OpenStreetMap contributors. Ruapehu glacier coverage was compared with the historical Randolph Glacier Inventory.',
        'coverage': 'Tongariro, Ngāuruhoe and Ruapehu, including the Alpine Crossing, Northern Circuit, Round the Mountain Track and the Whakapapa and Ohakune approaches.',
        'destinations': {
            'whakapapa': ('Whakapapa Village', 175.540, -39.201), 'mangatepopo': ('Mangatepopo', 175.579, -39.145),
            'ketetahi': ('Ketetahi', 175.650, -39.073), 'ruapehu': ('Mount Ruapehu', 175.564, -39.281),
            'ohakune': ('Ohakune', 175.414, -39.419),
        },
        'inspection': ['Ohakune'],
    },
    'saxon-bohemian-switzerland': {
        'label': 'Saxon & Bohemian Switzerland', 'bundle': 'Saxon-Bohemian-Switzerland', 'family': 4914, 'zone': 33,
        'bounds': [13.96, 50.72, 14.65, 51.05], 'date': '2026-11-27', 'sources': ['sachsen', 'czech-republic'],
        'base': GEOFABRIK + 'europe/czech-republic/',
        'overrides': {'sachsen': GEOFABRIK + 'europe/germany/sachsen/'}, 'language': 'de',
        'glyphs': LETTER_CHECK + 'ÄÖÜßäöüÁČĎÉĚÍŇÓŘŠŤÚŮÝŽáčďéěíňóřšťúůýž', 'ice': True,
        'coverage': 'Both Elbe Sandstone national parks, including the Bastei, Königstein, Schmilka, Hřensko, Pravčická brána, Tisá and Jetřichovice.',
        'destinations': {
            'bastei': ('Bastei', 14.073, 50.962), 'konigstein': ('Königstein', 14.071, 50.918),
            'schmilka': ('Schmilka', 14.233, 50.891), 'hrensko': ('Hřensko', 14.236, 50.875),
            'pravcicka': ('Pravčická brána', 14.281, 50.884), 'tisa': ('Tisá', 14.033, 50.786),
            'jetrichovice': ('Jetřichovice', 14.396, 50.853),
        },
        'inspection': ['Bastei', 'Schmilka'],
    },
    'hornstrandir': {
        'label': 'Hornstrandir & Drangajökull', 'bundle': 'Hornstrandir', 'family': 4915, 'zone': 27,
        'bounds': [-23.55, 65.95, -21.72, 66.49], 'date': '2026-11-21', 'sources': ['iceland'],
        'base': GEOFABRIK + 'europe/iceland/', 'cache': 'iceland-southern-highlands', 'language': 'is',
        'glyphs': LETTER_CHECK + 'ÁÐÉÍÓÚÝÞÆÖáðéíóúýþæö', 'ice': True, 'required_ice': ['glacier'],
        'ice_note': 'Mapped ice: OpenStreetMap contributors. Drangajökull coverage was compared with the historical Randolph Glacier Inventory.',
        'coverage': 'Hornstrandir Nature Reserve, including Hesteyri, Hornvík, Hornbjarg, Veiðileysufjörður and the eastern fjords, plus Ísafjörður and the neighbouring Drangajökull glacier.',
        'destinations': {
            'isafjordur': ('Ísafjörður', -23.119, 66.073), 'hesteyri': ('Hesteyri', -22.874, 66.334),
            'hornvik': ('Hornvík', -22.489, 66.427), 'hornbjarg': ('Hornbjarg', -22.442, 66.461),
            'drangajokull': ('Drangajökull', -22.187, 66.145),
        },
        'overview_land': {'isafjordur': [-23.119, 66.073], 'drangajokull': [-22.187, 66.145]},
        'inspection': ['Hesteyri'],
    },
    'abel-tasman-coast-track': {
        **NZ, 'label': 'Abel Tasman Coast Track', 'bundle': 'Abel-Tasman-Coast-Track', 'family': 4916, 'zone': 59,
        'bounds': [172.77, -41.15, 173.25, -40.68], 'ice': True,
        'coverage': 'The full Coast Track from Mārahau to Wainui, including Anchorage, Bark Bay, Awaroa, Tōtaranui, and the Kaiteriteri and Golden Bay approaches.',
        'destinations': {
            'marahau': ('Mārahau', 173.010, -41.005), 'anchorage': ('Anchorage', 173.058, -40.957),
            'awaroa': ('Awaroa', 173.019, -40.865), 'totaranui': ('Tōtaranui', 173.004, -40.822),
            'wainui': ('Wainui trailhead', 172.956, -40.810), 'kaiteriteri': ('Kaiteriteri', 173.018, -41.037),
        },
        'overview_land': {'south-coast': [172.984, -41.025], 'north-coast': [172.948, -40.847]},
        'inspection': ['Marahau', 'Totaranui'],
    },
    'blue-mountains': {
        'label': 'Blue Mountains & Grand Cliff Top Walk', 'bundle': 'Blue-Mountains', 'family': 4917, 'zone': 56,
        'bounds': [150.12, -33.93, 150.67, -33.48], 'date': '2026-11-27', 'sources': ['new-south-wales'],
        'base': AU+'new-south-wales/', 'language': 'en', 'ice': True,
        'coverage': 'The main Blue Mountains walking areas from Glenbrook to Mount Victoria, including the Grand Cliff Top Walk, Jamison and Grose valleys, and Megalong Valley.',
        'destinations': {
            'glenbrook': ('Glenbrook', 150.623, -33.766), 'katoomba': ('Katoomba', 150.311, -33.714),
            'wentworth-falls': ('Wentworth Falls', 150.376, -33.724), 'blackheath': ('Blackheath', 150.285, -33.636),
            'mount-victoria': ('Mount Victoria', 150.256, -33.591),
        },
        'inspection': ['Katoomba', 'Blackheath'],
    },
    'larapinta-trail': {
        'label': 'Larapinta Trail', 'bundle': 'Larapinta-Trail', 'family': 4918, 'zone': 53,
        'bounds': [132.39, -24.08, 133.95, -23.45], 'date': '2026-11-27', 'sources': ['northern-territory'],
        'base': AU+'northern-territory/', 'language': 'en', 'ice': True,
        'coverage': 'All 12 sections through Tjoritja / West MacDonnell National Park, from Alice Springs Telegraph Station through Simpsons Gap, Ellery Creek and Ormiston Gorge to Mount Sonder.',
        'destinations': {
            'alice-springs': ('Alice Springs', 133.880, -23.701), 'telegraph': ('Telegraph Station', 133.882, -23.672),
            'simpsons-gap': ('Simpsons Gap', 133.715, -23.671), 'ellery-creek': ('Ellery Creek', 133.070, -23.776),
            'ormiston': ('Ormiston Gorge', 132.708, -23.628), 'mount-sonder': ('Mount Sonder', 132.588, -23.561),
        },
        'inspection': ['Alice Springs'],
    },
    'chianti-via-romea-sanese': {
        'label': 'Chianti Hills & Via Romea Sanese', 'bundle': 'Chianti-Via-Romea-Sanese', 'family': 4919, 'zone': 32,
        'bounds': [11.02, 43.25, 11.59, 43.82], 'date': '2026-11-27', 'sources': ['centro'],
        'base': GEOFABRIK+'europe/italy/centro/', 'language': 'it', 'ice': True,
        'coverage': 'The Florence–Siena Via Romea Sanese and the main Chianti walking areas around Greve, Radda, Castellina, Gaiole and Monte San Michele.',
        'destinations': {
            'florence': ('Florence', 11.261, 43.776), 'passignano': ('Badia a Passignano', 11.247, 43.577),
            'greve': ('Greve in Chianti', 11.317, 43.585), 'radda': ('Radda', 11.375, 43.486),
            'gaiole': ('Gaiole', 11.429, 43.466), 'castellina': ('Castellina', 11.288, 43.470),
            'siena': ('Siena', 11.335, 43.322),
        },
        'inspection': ['Siena', 'Florence'],
    },
    'manaslu-circuit': {
        'label': 'Manaslu Circuit', 'bundle': 'Manaslu-Circuit', 'family': 4920, 'zone': 45,
        'bounds': [84.24, 28.02, 85.0, 28.81], 'date': '2026-11-22', 'sources': ['nepal'],
        'base': GEOFABRIK+'asia/nepal/', 'cache': 'nepal', 'terrain_cache': 'nepal',
        'language': 'en', 'ice': True, 'required_ice': ['glacier'],
        'ice_note': 'Mapped ice: OpenStreetMap contributors. Manaslu glacier coverage was compared with the ICIMOD 2020 inventory and the historical Randolph Glacier Inventory. The locked OpenStreetMap extract contains no mapped permanent snowfields.',
        'coverage': 'The Manaslu Circuit from the Arughat and Soti Khola approaches through Machhakhola, Jagat, Samagaon, Samdo and Larkya La to Bimthang and Dharapani.',
        'destinations': {
            'arughat': ('Arughat approach', 84.814, 28.048), 'soti-khola': ('Soti Khola', 84.855, 28.135),
            'machhakhola': ('Machhakhola', 84.874, 28.229),
            'jagat': ('Jagat', 84.896, 28.351), 'samagaon': ('Samagaon', 84.644, 28.585),
            'samdo': ('Samdo', 84.634, 28.651), 'larkya-la': ('Larkya La', 84.520, 28.664),
            'bimthang': ('Bimthang', 84.471, 28.634), 'dharapani': ('Dharapani', 84.358, 28.519),
        },
        'inspection': ['Dharapani'],
    },
}

GROUPS = {
    'western-europe': ('Western Europe', ('hornstrandir', 'chianti-via-romea-sanese')),
    'eastern-europe': ('Eastern Europe', ('saxon-bohemian-switzerland',)),
    'asia': ('Asia', ('manaslu-circuit',)),
    'oceania': ('Oceania', ('tongariro', 'abel-tasman-coast-track', 'blue-mountains', 'larapinta-trail')),
}


def prepare_previews():
    path = ROOT / 'config/preview-regions.json'
    catalogue = {entry['id']: entry for entry in json.loads(path.read_text())}
    for region, edition in REGIONS.items():
        catalogue[region] = {'id': region, 'label': edition['label'], 'url': preview_url(region)}
    path.write_text(json.dumps(list(catalogue.values()), ensure_ascii=False, indent=2) + '\n')


def main():
    registry = ROOT / 'garmin/map-identities.json'
    identities = json.loads(registry.read_text())
    if tuple(REGIONS) != NEXT_WALKING_MAPS:
        raise ValueError('Collection order differs from the regional registry')
    for slug, edition in REGIONS.items():
        validate(slug, edition)
        family = edition['family']
        identity = {'familyId': family, 'productId': 1, 'tileStartId': family * 10000 + 1,
                    'tileEndId': family * 10000 + 9999}
        if identities.get(slug, identity) != identity or any(
                other != slug and entry['familyId'] == family for other, entry in identities.items()):
            raise ValueError(f'{slug}: Garmin identity is already assigned')
        identities[slug] = identity
    for slug, edition in REGIONS.items():
        prepare(slug, edition)
    registry.write_text(json.dumps(identities, indent=2) + '\n')
    path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(path.read_text())
    for record in groups:
        for label, additions in GROUPS.values():
            if record['label'] == label:
                record['regions'].extend(region for region in additions if region not in record['regions'])
    lines = ['  ' + json.dumps(record, ensure_ascii=False, separators=(',', ':')) for record in groups]
    path.write_text('[\n' + ',\n'.join(lines) + '\n]\n')
    prepare_previews()


if __name__ == '__main__':
    main()
