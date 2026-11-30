#!/usr/bin/env python3
"""Prepare the eight worldwide walking editions after Camino Primitivo."""

import json

from openbaremap import ROOT
from prepare_eight_map_release import prepare
from prepare_nine_map_release import validate
from regions import WORLDWIDE_WALKING_BATCH
from stage_mountain_editions import preview_url


GEOFABRIK = 'https://download.geofabrik.de/'
SNAPSHOT = '2026-11-29'
LATIN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
FRENCH = 'ÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸàâæçéèêëîïôœùûüÿ'
REGIONS = {
    'reunion': {
        'label': 'Réunion', 'bundle': 'Reunion', 'family': 4922, 'zone': 40,
        'bounds': [55.17, -21.42, 55.89, -20.84],
        'sources': ['reunion'], 'base': GEOFABRIK + 'europe/france/reunion/',
        'language': 'fr', 'glyphs': LATIN + FRENCH,
        'coverage': 'The whole island of Réunion, including Mafate, Cilaos and Salazie, Piton des Neiges, '
                    'Piton de la Fournaise and the GR R1, GR R2 and GR R3.',
        'destinations': {
            'saint-denis': ('Saint-Denis', 55.448, -20.879),
            'cilaos': ('Cilaos', 55.473, -21.135), 'hell-bourg': ('Hell-Bourg', 55.519, -21.065),
            'la-nouvelle': ('La Nouvelle, Mafate', 55.424, -21.076),
            'piton-des-neiges': ('Piton des Neiges', 55.480, -21.099),
            'pas-de-bellecombe': ('Pas de Bellecombe-Jacob', 55.687, -21.224),
            'piton-de-la-fournaise': ('Piton de la Fournaise', 55.714, -21.244),
            'saint-philippe': ('Saint-Philippe', 55.765, -21.358),
        },
        'inspection': ['Saint-Denis', 'Cilaos'],
    },
    'gros-morne': {
        'label': 'Gros Morne National Park', 'bundle': 'Gros-Morne', 'family': 4923, 'zone': 21,
        'bounds': [-58.28, 49.33, -57.35, 50.04],
        'sources': ['newfoundland-and-labrador'],
        'base': GEOFABRIK + 'north-america/canada/newfoundland-and-labrador/',
        'language': 'en',
        'coverage': 'Gros Morne National Park in western Newfoundland, including the Long Range Traverse, '
                    'Western Brook Pond, Gros Morne Mountain, the Tablelands, Green Gardens, Trout River and the Bonne Bay approaches.',
        'destinations': {
            'rocky-harbour': ('Rocky Harbour', -57.918, 49.590), 'norris-point': ('Norris Point', -57.881, 49.527),
            'woody-point': ('Woody Point', -57.927, 49.501), 'tablelands': ('Tablelands', -58.002, 49.478),
            'green-gardens': ('Green Gardens', -58.129, 49.511),
            'gros-morne-mountain': ('Gros Morne Mountain', -57.776, 49.603),
            'western-brook-pond': ('Western Brook Pond', -57.745, 49.785),
            'western-brook-pond-trailhead': ('Western Brook Pond trailhead', -57.872, 49.788),
            'trout-river': ('Trout River', -58.122, 49.482),
            'cow-head': ('Cow Head', -57.8057057, 49.9208018),
        },
        'inspection': ['Rocky Harbour', 'Norris Point'],
        'overview_land': {'gros-morne-mountain': [-57.776, 49.603], 'tablelands': [-58.002, 49.478],
                          'ferry-gulch': [-57.7694, 49.591]},
    },
    'chapada-diamantina': {
        'label': 'Chapada Diamantina', 'bundle': 'Chapada-Diamantina', 'family': 4924, 'zone': 24,
        'bounds': [-41.95, -13.58, -41.15, -12.39],
        'sources': ['nordeste'], 'base': GEOFABRIK + 'south-america/brazil/nordeste/',
        'language': 'pt', 'glyphs': LATIN + 'ÁÀÂÃÇÉÊÍÓÔÕÚáàâãçéêíóôõú',
        'coverage': 'The main hiking areas of Chapada Diamantina in Bahia, including Vale do Pati, Vale do Capão, '
                    'Cachoeira da Fumaça, Morro do Pai Inácio, Lençóis, Palmeiras, Andaraí, Mucugê and the Ibicoara waterfall approaches.',
        'destinations': {
            'lencois': ('Lençóis', -41.389, -12.563), 'capao': ('Vale do Capão', -41.497, -12.605),
            'pai-inacio': ('Morro do Pai Inácio', -41.440, -12.451),
            'vale-do-pati': ('Vale do Pati (Igrejinha)', -41.4758742, -12.7755224),
            'guine': ('Guiné', -41.573, -12.759), 'palmeiras': ('Palmeiras', -41.581, -12.510),
            'andarai': ('Andaraí', -41.323, -12.805),
            'mucuge': ('Mucugê', -41.371, -13.005), 'ibicoara': ('Ibicoara', -41.287, -13.411),
        },
        'inspection': ['Lençóis', 'Mucugê'],
    },
    'northern-kungsleden': {
        'label': 'Northern Kungsleden', 'bundle': 'Northern-Kungsleden', 'family': 4925, 'zone': 34,
        'bounds': [17.65, 67.25, 19.96, 68.48],
        'sources': ['sweden', 'nord-norge'], 'base': GEOFABRIK + 'europe/sweden/',
        'overrides': {'nord-norge': GEOFABRIK + 'europe/norway/nord-norge/'},
        'language': 'sv', 'glyphs': LATIN + 'ÅÄÖåäöÁáČčĐđŊŋŠšŦŧŽž',
        'coverage': 'The northern Kungsleden from Abisko through Alesjaure and Sälka to the Kebnekaise '
                    'and Nikkaluokta approach, continuing via Kaitumjaure, Teusajaure and Vakkotavare to Saltoluokta.',
        'destinations': {
            'abisko': ('Abisko', 18.769, 68.357), 'abiskojaure': ('Abiskojaure', 18.591271, 68.286010),
            'alesjaure': ('Alesjaure', 18.422, 68.139), 'tjaktja': ('Tjäktja', 18.241610, 68.051551),
            'salka': ('Sälka', 18.297, 67.941), 'singi': ('Singi', 18.312, 67.849),
            'kebnekaise': ('Kebnekaise', 18.517, 67.900),
            'kebnekaise-station': ('Kebnekaise Fjällstation', 18.619474, 67.868035),
            'nikkaluokta': ('Nikkaluokta', 19.013, 67.850),
            'kaitumjaure': ('Kaitumjaure', 18.295381, 67.746573),
            'teusajaure': ('Teusajaure', 18.156056, 67.694903),
            'vakkotavare': ('Vakkotavare', 18.100904, 67.581820),
            'saltoluokta': ('Saltoluokta', 18.524, 67.394),
        },
        'inspection': ['Abisko'],
        'ice': True, 'required_ice': ['glacier'],
    },
    'kumano-kodo': {
        'label': 'Kumano Kodo', 'bundle': 'Kumano-Kodo', 'family': 4926, 'zone': 53,
        'bounds': [135.11, 33.39, 136.92, 34.61],
        'sources': ['kansai', 'chubu'], 'base': GEOFABRIK + 'asia/japan/kansai/',
        'overrides': {'chubu': GEOFABRIK + 'asia/japan/chubu/'},
        'language': 'ja', 'glyphs': LATIN + '熊野古道中辺路小雲取越本宮大社那智速玉高伊勢吉田和歌山',
        'coverage': 'The main Kii Peninsula pilgrimage network, including Nakahechi, Kohechi, Iseji, '
                    'Ohechi and Ōmine Okugakemichi, the three Kumano grand shrines and approaches from Tanabe, Kōyasan, Yoshino and Ise.',
        'destinations': {
            'tanabe': ('Tanabe', 135.377, 33.728), 'takijiri': ('Takijiri-ōji', 135.516, 33.791),
            'hongu': ('Kumano Hongū Taisha', 135.774, 33.840),
            'nachi': ('Kumano Nachi Taisha', 135.889, 33.668),
            'hayatama': ('Kumano Hayatama Taisha', 135.984, 33.728),
            'koyasan': ('Kōyasan', 135.586, 34.213), 'yoshino': ('Yoshino', 135.853, 34.370),
            'ise': ('Ise Grand Shrine', 136.725, 34.456),
        },
        'inspection': ['Tanabe', 'Shingu'],
    },
    'grampians-gariwerd': {
        'label': 'Grampians (Gariwerd)', 'bundle': 'Grampians-Gariwerd', 'family': 4927, 'zone': 54,
        'bounds': [142.19, -37.77, 142.80, -36.78],
        'sources': ['victoria'], 'base': GEOFABRIK + 'australia-oceania/australia/victoria/',
        'language': 'en',
        'coverage': 'Grampians (Gariwerd) National Park in Victoria and the full Grampians Peaks Trail '
                    'from Mount Zero to Dunkeld, including Halls Gap, Mount William and the Major Mitchell Plateau.',
        'destinations': {
            'mount-zero': ('Mount Zero (Mura Mura)', 142.427, -36.894),
            'halls-gap': ('Halls Gap', 142.519, -37.140), 'mackenzie-falls': ('MacKenzie Falls', 142.410, -37.111),
            'mount-william': ('Mount William (Duwul)', 142.603, -37.292),
            'major-mitchell': ('Major Mitchell Plateau', 142.558, -37.353),
            'mount-abrupt': ('Mount Abrupt (Mud-Dadjug)', 142.366, -37.598),
            'dunkeld': ('Dunkeld (Tafanyuk)', 142.343, -37.649),
        },
        'inspection': ['Halls Gap', 'Dunkeld'],
    },
    'heaphy-northwest-kahurangi': {
        'label': 'Heaphy Track & Northwest Kahurangi', 'bundle': 'Heaphy-Northwest-Kahurangi',
        'family': 4928, 'zone': 59, 'bounds': [171.97, -41.38, 172.83, -40.58],
        'date': '2026-11-19', 'sources': ['new-zealand'],
        'base': GEOFABRIK + 'australia-oceania/new-zealand/', 'cache': 'fiordland', 'terrain_cache': 'new-zealand',
        'language': 'en', 'glyphs': LATIN + 'ĀĒĪŌŪāēīōū',
        'coverage': 'The complete Heaphy Track from Brown Hut to Kōhaihai and northwest Kahurangi, '
                    'including Karamea, the Ōpārara Basin, the Golden Bay approaches and the Cobb Valley.',
        'destinations': {
            'brown-hut': ('Brown Hut', 172.447559, -40.850606),
            'brown-hut-car-park': ('Brown Hut car park', 172.449252, -40.847900),
            'perry-saddle': ('Perry Saddle', 172.401519, -40.900572),
            'gouland-downs': ('Gouland Downs', 172.353149, -40.890779),
            'saxon-hut': ('Saxon Hut', 172.30846, -40.885863),
            'james-mackay-hut': ('James Mackay Hut', 172.217106, -40.88618),
            'lewis-shelter': ('Lewis Shelter', 172.14761, -40.93970),
            'heaphy-hut': ('Heaphy Hut', 172.110626, -40.985975), 'kohaihai': ('Kōhaihai', 172.102426, -41.109432),
            'karamea': ('Karamea', 172.113, -41.250), 'oparara': ('Ōpārara Basin', 172.187, -41.148),
            'collingwood': ('Collingwood', 172.682, -40.678), 'cobb-valley': ('Cobb Valley', 172.652, -41.116),
        },
        'inspection': ['Karamea', 'Collingwood'],
        'overview_land': {'brown-hut': [172.447559, -40.850606], 'karamea': [172.113, -41.250]},
    },
    'rila-bulgaria': {
        'label': 'Rila Mountains', 'bundle': 'Rila-Bulgaria', 'family': 4929, 'zone': 34,
        'bounds': [22.93, 41.87, 24.08, 42.44],
        'sources': ['bulgaria'], 'base': GEOFABRIK + 'europe/bulgaria/',
        'language': 'bg',
        'glyphs': LATIN + 'АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЬЮЯабвгдежзийклмнопрстуфхцчшщъьюя',
        'coverage': 'The Rila Mountains in Bulgaria, including Musala and the Borovets approach, '
                    'the Seven Rila Lakes, Malyovitsa, Rila Monastery, Ribni Lakes, Belmeken and the eastern ridge approaches.',
        'destinations': {
            'musala': ('Musala (Мусала)', 23.586, 42.179), 'borovets': ('Borovets (Боровец)', 23.606, 42.266),
            'seven-lakes': ('Seven Rila Lakes (Седемте рилски езера)', 23.314, 42.205),
            'panichishte': ('Panichishte (Паничище)', 23.287, 42.262),
            'malyovitsa': ('Malyovitsa (Мальовица)', 23.376, 42.171),
            'rila-monastery': ('Rila Monastery (Рилски манастир)', 23.340, 42.133),
            'ribni-lakes': ('Ribni Lakes (Рибни езера)', 23.484, 42.103),
            'belmeken': ('Belmeken (Белмекен)', 23.788, 42.164),
        },
        'inspection': ['Borovets'],
    },
}

GROUPS = {
    'western-europe': ('Western Europe', ('northern-kungsleden',)),
    'balkans-turkiye': ('Balkans & Türkiye', ('rila-bulgaria',)),
    'north-america': ('North America', ('gros-morne',)),
    'south-america': ('South America', ('chapada-diamantina',)),
    'asia': ('Asia', ('kumano-kodo',)),
    'africa': ('Africa', ('reunion',)),
    'oceania': ('Oceania', ('grampians-gariwerd', 'heaphy-northwest-kahurangi')),
}
COUNTRIES = dict(zip(WORLDWIDE_WALKING_BATCH, (
    'France', 'Canada', 'Brazil', 'Sweden', 'Japan', 'Australia', 'New Zealand', 'Bulgaria'),
    strict=True))


def main():
    if tuple(REGIONS) != WORLDWIDE_WALKING_BATCH:
        raise ValueError('Build profiles differ from the registered edition order')
    registry_path = ROOT / 'garmin/map-identities.json'
    registry = json.loads(registry_path.read_text())
    for slug, edition in REGIONS.items():
        validate(slug, edition)
        family = edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10_000 + 9_999, 'tileStartId': family * 10_000 + 1}
        if registry.get(slug, identity) != identity or any(
                slug != existing and family == record['familyId'] for existing, record in registry.items()):
            raise ValueError(f'{slug}: Garmin family ID already in use')
        registry[slug] = identity

    for slug, edition in REGIONS.items():
        prepare(slug, {'date': SNAPSHOT, 'ice': True, **edition})
    registry_path.write_text(json.dumps(registry, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    additions = dict(GROUPS.values())
    for group in groups:
        group['regions'].extend(slug for slug in additions.get(group['label'], ()) if slug not in group['regions'])
    rows = ['  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups]
    groups_path.write_text('[\n' + ',\n'.join(rows) + '\n]\n')

    catalogue_path = ROOT / 'config/preview-regions.json'
    catalogue = {entry['id']: entry for entry in json.loads(catalogue_path.read_text())}
    for slug, edition in REGIONS.items():
        catalogue[slug] = {'id': slug, 'label': edition['label'], 'url': preview_url(slug)}
    catalogue_path.write_text(json.dumps(list(catalogue.values()), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
