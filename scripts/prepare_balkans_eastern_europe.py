#!/usr/bin/env python3
"""Prepare the regional profiles, Garmin IDs and preview navigation for eight walking maps."""

import json
import shutil
from math import ceil, floor

from pyproj import Transformer
from shapely.geometry import Point, box

from acquire_balkans_eastern_europe import GEOFABRIK, SNAPSHOT, SOURCE_CACHE
from openbaremap import ROOT, write
from prepare_eight_map_release import prepare
from regions import BALKANS_EASTERN_EUROPE
from stage_mountain_editions import preview_url


ROMANIAN = 'ĂÂÎȘŞȚŢăâîșşțţ'
SOUTH_SLAVIC = 'ČĆĐŠŽčćđšž'
BULGARIAN = 'АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЬЮЯабвгдежзийклмнопрстуфхцчшщъьюя'
GROUPS = {
    'balkans-turkiye': ('Balkans & Türkiye', BALKANS_EASTERN_EUROPE[:4]),
    'eastern-europe': ('Eastern Europe', BALKANS_EASTERN_EUROPE[4:]),
}


def source(slug, cache=SOURCE_CACHE, date=SNAPSHOT):
    return {'date': date, 'sources': [slug], 'cache': cache,
            'base': f'{GEOFABRIK}{slug}/', 'terrain_cache': SOURCE_CACHE}


ROMANIA = {**source('romania'), 'language': 'ro', 'glyphs': ROMANIAN, 'zone': 35}
EDITIONS = {
    'via-dinarica-bosnia': {
        **source('bosnia-herzegovina'), 'label': 'Via Dinarica – Bosnia & Herzegovina', 'bundle': 'Via-Dinarica-Bosnia',
        'family': 4947, 'zone': 34, 'country': 'Bosnia and Herzegovina', 'language': 'bs', 'glyphs': SOUTH_SLAVIC,
        'bounds': [17.42, 43.20, 18.82, 43.83], 'centre': 'lukomir',
        'coverage': 'The Bosnian Via Dinarica walking areas around Čvrsnica, Prenj, Bjelašnica and Sutjeska, including Visočica, Zelengora and the approaches to Maglić.',
        'reference': 'https://www.viadinarica.com/en/',
        'inspection': ['Konjic', 'Kalinovik'],
        'destinations': {
            'blidinje': ('Blidinje', 17.50, 43.620), 'cvrsnica': ('Čvrsnica', 17.665, 43.604),
            'konjic': ('Konjic', 17.961, 43.654), 'prenj': ('Zelena Glava (Prenj)', 17.906, 43.554),
            'boracko': ('Boračko jezero', 18.032, 43.557), 'bjelasnica': ('Bjelašnica', 18.257, 43.703),
            'lukomir': ('Lukomir', 18.186, 43.635), 'visocica': ('Visočica', 18.262, 43.608),
            'kalinovik': ('Kalinovik', 18.444, 43.503), 'zelengora': ('Zelengora', 18.556, 43.349),
            'tjentiste': ('Tjentište', 18.693, 43.348), 'prijevor': ('Prijevor trailhead', 18.717, 43.287),
        },
    },
    'velebit-paklenica': {
        **source('croatia', 'mediterranean-islands-inputs'), 'label': 'Velebit & Paklenica', 'bundle': 'Velebit-Paklenica',
        'family': 4948, 'zone': 33, 'country': 'Croatia', 'language': 'hr', 'glyphs': SOUTH_SLAVIC,
        'bounds': [14.68, 44.16, 15.92, 45.08], 'centre': 'alan',
        'coverage': 'The main Velebit ridge from the Zavižan approaches through the Premužić Trail and Alan to southern Velebit and the Velika and Mala Paklenica canyons.',
        'reference': 'https://mail.np-paklenica.hr/en/hiking/hiking-trails-en',
        'inspection': ['Senj', 'Starigrad'],
        'destinations': {
            'senj': ('Senj', 14.905, 44.990), 'krasno': ('Krasno', 15.069, 44.822),
            'zavizan': ('Zavižan hut', 14.975, 44.814), 'rossi': ('Rossijeva koliba', 14.994, 44.762),
            'alan': ('Alan hut', 14.968, 44.721), 'baske-ostarije': ('Baške Oštarije', 15.172, 44.529),
            'sveto-brdo': ('Sveto brdo', 15.554, 44.323), 'vaganski-vrh': ('Vaganski vrh', 15.502, 44.365),
            'starigrad': ('Starigrad', 15.440, 44.294), 'velika': ('Velika Paklenica', 15.469, 44.302),
            'mala': ('Mala Paklenica', 15.493, 44.293), 'gospić': ('Gospić', 15.374, 44.546),
        },
        'overview_land': {'zavizan': [14.975, 44.814], 'alan': [14.968, 44.721], 'velika': [15.469, 44.302]},
    },
    'llogara-karaburun': {
        **source('albania', 'balkans', '2026-11-22'), 'label': 'Llogara & Karaburun', 'bundle': 'Llogara-Karaburun',
        'family': 4949, 'zone': 34, 'country': 'Albania', 'language': 'sq', 'glyphs': 'ÇËçë',
        'bounds': [19.25, 40.09, 19.69, 40.59], 'centre': 'llogara',
        'coverage': 'Llogara National Park and the Karaburun Peninsula, with the Llogara Pass, coastal ridge paths, Orikum, Dhërmi and the Vlorë approaches.',
        'reference': 'https://akzm.gov.al/parku-kombetar-i-llogarase/',
        'inspection': ['Orikum', 'Dhërmi'],
        'destinations': {
            'vlore': ('Vlorë', 19.489, 40.467), 'orikum': ('Orikum', 19.472, 40.324),
            'dukati': ('Dukat', 19.550, 40.248), 'llogara': ('Llogara Pass', 19.593, 40.192),
            'qore': ('Maja e Qorës', 19.615, 40.203), 'cika': ('Maja e Çikës', 19.623, 40.160),
            'dhermi': ('Dhërmi', 19.640, 40.151), 'palase': ('Palasë', 19.608, 40.173),
            'karaburun': ('Karaburun Peninsula', 19.377, 40.359),
        },
        'overview_land': {'llogara': [19.593, 40.192], 'orikum': [19.472, 40.324], 'karaburun': [19.377, 40.359]},
    },
    'kackar-mountains': {
        **source('turkey', 'lycian-way', '2026-11-22'), 'label': 'Kaçkar Mountains', 'bundle': 'Kackar-Mountains',
        'family': 4950, 'zone': 37, 'country': 'Türkiye', 'language': 'tr', 'glyphs': 'ÇĞİIıÖŞÜçğiöşü',
        'bounds': [40.62, 40.66, 41.55, 41.20], 'centre': 'ayder',
        'coverage': 'The Kaçkar high country, including Ayder, the Kavrun valleys, the summit approaches, Olgunlar, Dilberdüzü and Deniz Gölü.',
        'reference': 'https://www.ktb.gov.tr/EN-99416/rize---kackar-mountain-range.html',
        'inspection': ['Ayder', 'Yusufeli'],
        'destinations': {
            'camlihemsin': ('Çamlıhemşin', 41.007, 41.047), 'ayder': ('Ayder', 41.102051, 40.952520),
            'asagi-kavrun': ('Aşağı Kavrun', 41.137912, 40.908158), 'yukari-kavrun': ('Yukarı Kavrun', 41.131141, 40.882576),
            'kackar': ('Kaçkar Dağı', 41.161315, 40.835471), 'avusor': ('Avusor Yaylası', 41.163, 40.963),
            'olgunlar': ('Olgunlar', 41.240556, 40.859243), 'yaylalar': ('Yaylalar', 41.243, 40.842),
            'dilberduzu': ('Dilberdüzü', 41.176163, 40.820481), 'deniz-golu': ('Deniz Gölü', 41.162647, 40.818157),
            'yusufeli': ('Yusufeli', 41.527085, 40.810829),
        },
    },
    'pirin': {
        **source('bulgaria', 'rila-bulgaria'), 'label': 'Pirin Mountains', 'bundle': 'Pirin-Mountains',
        'family': 4951, 'zone': 34, 'country': 'Bulgaria', 'language': 'bg',
        'glyphs': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz' + BULGARIAN,
        'bounds': [23.05, 41.48, 23.79, 41.96], 'centre': 'bansko',
        'coverage': 'Pirin National Park from Bansko and Dobrinishte, including Vihren, Koncheto, the northern huts, Bezbog, Popovo Lake and Tevno Ezero.',
        'reference': 'https://www.banskocity.bg/en/activities-bansko/summer-activities/461-hiking-trails',
        'inspection': ['Bansko', 'Razlog'],
        'destinations': {
            'bansko': ('Bansko (Банско)', 23.488, 41.835), 'razlog': ('Razlog (Разлог)', 23.462, 41.886),
            'dobrinishte': ('Dobrinishte (Добринище)', 23.563, 41.821),
            'yavorov': ('Yavorov Hut (Яворов)', 23.364, 41.804),
            'vihren': ('Vihren (Вихрен)', 23.400, 41.767), 'vihren-hut': ('Vihren Hut (хижа Вихрен)', 23.419, 41.756),
            'koncheto': ('Koncheto (Кончето)', 23.389, 41.785),
            'demyanitsa': ('Demyanitsa Hut (Демяница)', 23.456, 41.753),
            'bezbog': ('Bezbog Hut (Безбог)', 23.523, 41.733),
            'popovo': ('Popovo Lake (Попово езеро)', 23.505, 41.699),
            'tevno': ('Tevno Ezero (Тевно езеро)', 23.458, 41.698),
        },
    },
    'fagaras-mountains': {
        **ROMANIA, 'label': 'Făgăraș Mountains', 'bundle': 'Fagaras-Mountains', 'family': 4952,
        'country': 'Romania', 'bounds': [24.11, 45.34, 25.22, 45.78], 'centre': 'balea',
        'coverage': 'The main Făgăraș ridge and valley approaches, including Bâlea Lake, Negoiu, Moldoveanu, Podragu and the Sâmbăta and Stâna lui Burnei trailheads.',
        'reference': 'https://www.salvamontsibiu.ro/?wildworld-tours=fagaras',
        'inspection': ['Avrig', 'Victoria'],
        'destinations': {
            'avrig': ('Avrig', 24.379, 45.728), 'victoria': ('Victoria', 24.704, 45.727),
            'turnu-rosu': ('Turnu Roșu', 24.302, 45.642), 'suru': ('Suru', 24.449, 45.589),
            'negoiu': ('Negoiu', 24.558, 45.585), 'balea': ('Bâlea Lake', 24.617, 45.603),
            'podragu': ('Podragu hut', 24.687, 45.607), 'moldoveanu': ('Moldoveanu', 24.737, 45.599),
            'sambata': ('Valea Sâmbetei hut', 24.789, 45.643), 'burnei': ('Stâna lui Burnei', 24.746, 45.579),
            'plaiul-foii': ('Plaiul Foii approach', 25.195, 45.594),
        },
    },
    'bucegi-piatra-craiului': {
        **ROMANIA, 'label': 'Bucegi & Piatra Craiului', 'bundle': 'Bucegi-Piatra-Craiului', 'family': 4953,
        'country': 'Romania', 'bounds': [25.05, 45.26, 25.66, 45.68], 'centre': 'bran',
        'coverage': 'The Bucegi plateau and Piatra Craiului ridge, with Omu, Padina, Bușteni, Sinaia, Zărnești, Curmătura, Plaiul Foii and Bran.',
        'reference': 'https://salvamontprahova.ro/trasee-bucegi/',
        'inspection': ['Sinaia', 'Bran', 'Zarnesti'],
        'destinations': {
            'zarnesti': ('Zărnești', 25.316, 45.562), 'plaiul-foii': ('Plaiul Foii', 25.196, 45.592),
            'curmatura': ('Curmătura hut', 25.272, 45.541), 'la-om': ('La Om', 25.219, 45.535),
            'bran': ('Bran', 25.367, 45.517), 'omu': ('Omu', 25.456, 45.445),
            'padina': ('Padina', 25.429, 45.390), 'babele': ('Babele', 25.473, 45.408),
            'busteni': ('Bușteni', 25.538, 45.413), 'sinaia': ('Sinaia', 25.548, 45.350),
            'fundata': ('Fundata', 25.302, 45.440),
        },
    },
    'via-transilvanica-terra-saxonum': {
        **ROMANIA, 'label': 'Via Transilvanica – Terra Saxonum', 'bundle': 'Via-Transilvanica-Terra-Saxonum',
        'family': 4954, 'country': 'Romania', 'bounds': [24.04, 46.00, 25.29, 46.35], 'centre': 'sighisoara',
        'coverage': 'The Terra Saxonum section of Via Transilvanica from Archita through Sighișoara and Biertan to Micăsasa, including the intervening stage villages.',
        'reference': 'https://www.viatransilvanica.com/en/regions/terra-saxonum',
        'inspection': ['Medias', 'Sighisoara'],
        'destinations': {
            'archita': ('Archita', 25.086, 46.178), 'crit': ('Criț', 25.158, 46.118),
            'mesendorf': ('Meșendorf', 25.136, 46.088), 'saschiz': ('Saschiz', 24.961, 46.195),
            'sighisoara': ('Sighișoara', 24.793, 46.218), 'malancrav': ('Mălâncrav', 24.649, 46.109),
            'biertan': ('Biertan', 24.521, 46.135), 'nemsa': ('Nemșa', 24.456, 46.089),
            'medias': ('Mediaș', 24.353, 46.165), 'bazna': ('Bazna', 24.279, 46.200),
            'axente-sever': ('Axente Sever', 24.224, 46.095), 'micasasa': ('Micăsasa', 24.110, 46.086),
        },
    },
}


def prepare_profiles():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, edition in EDITIONS.items():
        family = edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10_000 + 9_999, 'tileStartId': family * 10_000 + 1}
        if identities.get(slug, identity) != identity or any(
                other != slug and entry['familyId'] == family for other, entry in identities.items()):
            raise ValueError(f'{slug}: Garmin identity already assigned')
        identities[slug] = identity
        if not all(box(*edition['bounds']).covers(Point(lon, lat))
                   for _, lon, lat in edition['destinations'].values()):
            raise ValueError(f'{slug}: a destination is outside the profile')
        prepare(slug, {**edition, 'ice': True})
        path = ROOT / 'regions' / slug / 'region.json'
        region = json.loads(path.read_text())
        if edition['country'] != 'Türkiye':
            crs = f'EPSG:{25800 + edition["zone"]}'
            west, south, east, north = Transformer.from_crs(4326, crs, always_xy=True).transform_bounds(*edition['bounds'])
            region.update(projectedCRS=crs, gridCRS=crs, gridName=f'ETRS89 / UTM {edition["zone"]}N',
                          gridExtent=[floor(west / 10000) * 10000, ceil(east / 10000) * 10000,
                                      floor(south / 10000) * 10000, ceil(north / 10000) * 10000])
        region['destinations']['island'] = [*region['destinations'][edition['centre']][:2], 9]
        region['repairClippedCoastline'] = True
        write(path, region)
    identities_path.write_text(json.dumps(identities, indent=2) + '\n')
    shutil.copytree(ROOT / 'regions/rila-bulgaria/fonts', ROOT / 'regions/pirin/fonts', dirs_exist_ok=True)


def prepare_preview_selector():
    path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(path.read_text())
    additions = dict(GROUPS.values())
    for group in groups:
        group['regions'].extend(slug for slug in additions.get(group['label'], ()) if slug not in group['regions'])
    lines = ['  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups]
    path.write_text('[\n' + ',\n'.join(lines) + '\n]\n')
    path = ROOT / 'config/preview-regions.json'
    catalog = {item['id']: item for item in json.loads(path.read_text())}
    for slug, edition in EDITIONS.items():
        catalog[slug] = {'id': slug, 'label': edition['label'], 'url': preview_url(slug)}
    path.write_text(json.dumps(list(catalog.values()), indent=2) + '\n')


if __name__ == '__main__':
    if tuple(EDITIONS) != BALKANS_EASTERN_EUROPE:
        raise ValueError('Profiles and release region order differ')
    prepare_profiles()
    prepare_preview_selector()
