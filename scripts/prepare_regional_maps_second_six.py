#!/usr/bin/env python3
"""Prepare the four unpublished maps from regional priorities seven to twelve."""

from collections import OrderedDict

import prepare_regional_maps_first_six as base
from openbaremap import ROOT
from regions import REGIONAL_MAPS_SECOND_SIX_NEW


SNAPSHOT = '2026-12-20'
WORK = ROOT / 'work/regional-maps-second-six'
BOUNDARY_SOURCES = WORK / 'boundary-sources'
SOURCE_CACHE = 'regional-maps-second-six-inputs'


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    ('mount-elgon', {
        'label': 'Mount Elgon', 'family': 5493,
        'country': 'Kenya & Uganda', 'group': 'Asia & Africa',
        'sourceProfile': 'kenya-uganda',
        'osmObjects': [('relation', 21872056), ('relation', 17518554)],
        'bufferKm': 10,
        'reference': 'https://kws.go.ke/park/mt-elgon-national-park/',
        'coverage': ('The transboundary Mount Elgon national parks in Kenya '
                     'and Uganda, including the caldera, Wagagai, Koitoboss, '
                     'the Sasa and Piswa approaches, Sipi and the Chorlim '
                     'approach. Entry, guides and open routes are controlled '
                     'separately by KWS and Uganda Wildlife Authority.'),
        'destinations': {
            'mbale': ('Mbale', 34.176, 1.081),
            'sipi': ('Sipi Falls', 34.379, 1.336),
            'budadiri': ('Budadiri', 34.342, 1.174),
            'wagagai': ('Wagagai', 34.543, 1.118),
            'koitoboss': ('Koitoboss', 34.746, 1.145),
            'chorlim': ('Chorlim Gate', 34.730, 1.096),
        },
    }),
    ('kinabalu-park', {
        'label': 'Kinabalu Park', 'family': 5494,
        'country': 'Malaysia', 'group': 'Asia & Africa',
        'sourceProfile': 'malaysia',
        'osmObjects': [('way', 499086161)], 'bufferKm': 8,
        'reference': 'https://www.sabahparks.org.my/kinabalu-park/',
        'coverage': ('Kinabalu Park and its principal visitor approaches, '
                     'including park headquarters, Timpohon Gate, Panalaban, '
                     'Low’s Peak, Mesilau, Kundasang and Poring. Mount '
                     'Kinabalu climbing requires an official permit and '
                     'licensed guide; current Sabah Parks rules control access.'),
        'destinations': {
            'park-hq': ('Kinabalu Park HQ', 116.652, 6.001),
            'timpohon': ('Timpohon Gate', 116.638, 6.045),
            'panalaban': ('Panalaban', 116.575, 6.064),
            'lows-peak': ('Low’s Peak', 116.559, 6.075),
            'mesilau': ('Mesilau', 116.598, 6.058),
            'kundasang': ('Kundasang', 116.576, 5.987),
            'poring': ('Poring', 116.704, 6.045),
        },
    }),
    ('iztaccihuatl-popocatepetl', {
        'label': 'Iztaccíhuatl–Popocatépetl National Park', 'family': 5495,
        'country': 'Mexico', 'group': 'North America',
        'sourceProfile': 'mexico',
        'osmObjects': [('way', 1207036285)], 'bufferKm': 8,
        'reference': ('https://descubreanp.conanp.gob.mx/swb/conanp/'
                      'ANP?suri=81'),
        'coverage': ('Iztaccíhuatl–Popocatépetl National Park, including '
                     'Paso de Cortés, La Joya, Altzomoni, Iztaccíhuatl and '
                     'the principal authorised visitor approaches. The map '
                     'does not present an ascent of active Popocatépetl; '
                     'CONANP reservations, closures and CENAPRED volcanic '
                     'safety restrictions remain authoritative.'),
        'destinations': {
            'amecameca': ('Amecameca', -98.766, 19.123),
            'paso-cortes': ('Paso de Cortés', -98.646, 19.086),
            'la-joya': ('La Joya', -98.642, 19.133),
            'altzomoni': ('Altzomoni', -98.654, 19.118),
            'iztaccihuatl': ('Iztaccíhuatl', -98.642, 19.179),
            'popocatepetl': ('Popocatépetl', -98.622, 19.023),
        },
        'requiredIce': ['glacier'],
    }),
    ('andringitra-national-park', {
        'label': 'Andringitra National Park', 'family': 5496,
        'country': 'Madagascar', 'group': 'Asia & Africa',
        'sourceProfile': 'madagascar',
        'osmObjects': [('relation', 21656798)], 'bufferKm': 8,
        'reference': 'https://parcs-madagascar.com/en/parc/andringitra/',
        'coverage': ('Andringitra National Park and its managed walking '
                     'country, including Namoly, Andriampotsy, Diavolana, '
                     'Pic Boby / Imarivolanitra, Tsaranoro and the eastern '
                     'approaches. Madagascar National Parks’ current circuit, '
                     'guide and access arrangements remain authoritative.'),
        'destinations': {
            'namoly': ('Namoly', 46.939, -22.131),
            'andriampotsy': ('Andriampotsy', 46.914, -22.166),
            'diavolana': ('Diavolana', 46.895, -22.184),
            'pic-boby': ('Pic Boby', 46.899, -22.199),
            'tsaranoro': ('Tsaranoro Valley', 46.774, -22.083),
            'morarano': ('Morarano', 47.028, -22.137),
        },
    }),
))


SOURCE_PROFILES = {
    'kenya-uganda': {
        'sources': ('kenya', 'uganda'),
        'base': 'https://download.geofabrik.de/africa/',
        'overrides': {
            'kenya': 'https://download.geofabrik.de/africa/kenya/',
            'uganda': 'https://download.geofabrik.de/africa/uganda/',
        },
        'language': 'en',
    },
    'malaysia': {
        'sources': ('malaysia-singapore-brunei',),
        'base': 'https://download.geofabrik.de/asia/malaysia-singapore-brunei/',
        'overrides': {}, 'language': 'ms',
    },
    'mexico': {
        'sources': ('mexico',),
        'base': 'https://download.geofabrik.de/north-america/mexico/',
        'overrides': {}, 'language': 'es',
    },
    'madagascar': {
        'sources': ('madagascar',),
        'base': 'https://download.geofabrik.de/africa/madagascar/',
        'overrides': {}, 'language': 'fr',
    },
}


def configure_base():
    base.EDITIONS = EDITIONS
    base.SOURCE_PROFILES = SOURCE_PROFILES
    base.WORK = WORK
    base.BOUNDARY_SOURCES = BOUNDARY_SOURCES
    base.SOURCE_CACHE = SOURCE_CACHE


def main():
    if tuple(EDITIONS) != REGIONAL_MAPS_SECOND_SIX_NEW:
        raise ValueError('Regional map specifications and registry differ')
    configure_base()
    for slug, spec in EDITIONS.items():
        base.prepare_area(slug, spec)
    base.register()
    print('Prepared four regional maps with Garmin families 5493–5496.')


if __name__ == '__main__':
    main()
