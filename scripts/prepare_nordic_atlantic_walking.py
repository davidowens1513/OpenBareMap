#!/usr/bin/env python3
"""Prepare the Nordic walking maps and Greenland's Arctic Circle Trail edition."""

import json

from openbaremap import ROOT, write
from prepare_eight_map_release import prepare
from regions import NORDIC_ATLANTIC_WALKING
from stage_mountain_editions import preview_url


GEOFABRIK = 'https://download.geofabrik.de/'
CACHE = 'nordic-atlantic-walking-inputs'
LATIN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
SWEDEN = {
    'country': 'Sweden', 'date': '2026-11-29', 'sources': ['sweden'],
    'base': GEOFABRIK + 'europe/sweden/', 'cache': 'northern-kungsleden', 'zone': 34,
    'language': 'sv', 'glyphs': LATIN + 'ÅÄÖåäöÁáČčĐđŊŋŠšŦŧŽž',
}
ICELAND = {
    'country': 'Iceland', 'date': '2026-11-21', 'sources': ['iceland'],
    'base': GEOFABRIK + 'europe/iceland/', 'cache': 'iceland-southern-highlands', 'zone': 28,
    'language': 'is', 'glyphs': LATIN + 'ÁÐÉÍÓÚÝÞÆÖáðéíóúýþæö',
}
EDITIONS = {
    'central-kungsleden': {
        **SWEDEN, 'label': 'Central Kungsleden', 'bundle': 'Central-Kungsleden', 'family': 4961,
        'bounds': [15.78, 65.80, 18.80, 67.52], 'centre': 'kvikkjokk',
        'coverage': 'The Kungsleden from Saltoluokta to Ammarnäs via Sitojaure, Aktse, Kvikkjokk, Vuonatjviken, Jäkkvik and Adolfström, including the lake crossings.',
        'reference': 'https://www.swedishtouristassociation.com/trails/saltoluokta-kvikkjokk/',
        'inspection': ['Kvikkjokk', 'Jäkkvik', 'Ammarnäs'],
        'destinations': {
            'saltoluokta': ('Saltoluokta', 18.52045, 67.394),
            'sitojaure': ('Sitojaure', 18.44078, 67.23228), 'aktse': ('Aktse', 18.30591, 67.14858),
            'skierffe': ('Skierffe', 18.20904, 67.16588), 'kvikkjokk': ('Kvikkjokk', 17.72075, 66.95211),
            'vuonatjviken': ('Vuonatjviken', 17.24290, 66.49109), 'jakkvik': ('Jäkkvik', 16.96547, 66.38342),
            'adolfstrom': ('Adolfström', 16.65725, 66.27784), 'ammarnas': ('Ammarnäs', 16.20574, 65.96057),
        },
    },
    'southern-kungsleden': {
        **SWEDEN, 'label': 'Southern Kungsleden', 'bundle': 'Southern-Kungsleden', 'family': 4962,
        'bounds': [14.90, 65.69, 16.36, 66.14], 'centre': 'tarnasjo',
        'coverage': 'The southern section of Sweden’s main Kungsleden from Ammarnäs to Hemavan, including the Aigert, Tärnasjö and Viterskalet mountain huts.',
        'reference': 'https://hemavan.se/en/kungsleden/',
        'inspection': ['Ammarnäs', 'Hemavan'],
        'destinations': {
            'ammarnas': ('Ammarnäs', 16.20574, 65.96057), 'aigert': ('Aigert', 16.09472, 65.94136),
            'tarnasjo': ('Tärnasjö hut', 15.49726, 65.98882), 'viterskalet': ('Viterskalet', 15.15855, 65.885),
            'hemavan': ('Hemavan', 15.08531, 65.81936),
        },
    },
    'sarek-padjelanta': {
        **SWEDEN, 'label': 'Sarek & Padjelanta', 'bundle': 'Sarek-Padjelanta', 'family': 4963,
        'sources': ['sweden', 'nord-norge'],
        'overrides': {'nord-norge': GEOFABRIK + 'europe/norway/nord-norge/'},
        'bounds': [16.12, 66.84, 18.47, 67.83], 'centre': 'sarek',
        'coverage': 'Sarek and Padjelanta/Badjelánnda, with the Padjelantaleden from Ritsem to Kvikkjokk, the Stáloluokta and Árasluokta huts and Sarek’s largely unmarked backcountry.',
        'reference': 'https://www.sverigesnationalparker.se/en/parks/padjelantabadjelannda-national-park/visit-the-park/getting-here',
        'inspection': ['Kvikkjokk', 'Ritsem', 'Sarektjåhkkå'], 'required_ice': ['glacier'],
        'destinations': {
            'ritsem': ('Ritsem', 17.47570, 67.71990), 'ahkka': ('Áhkká', 17.48745, 67.57871),
            'kisuris': ('Kisuris', 17.19921, 67.55959), 'arasluokta': ('Árasluokta', 16.80063, 67.37372),
            'staloluokta': ('Stáloluokta', 16.69720, 67.31915), 'sarek': ('Sarektjåhkkå', 17.72163, 67.43138),
            'skierffe': ('Skierffe', 18.20904, 67.16588), 'kvikkjokk': ('Kvikkjokk', 17.72075, 66.95211),
        },
    },
    'oulanka-karhunkierros': {
        'country': 'Finland', 'date': '2026-11-29', 'sources': ['finland'], 'zone': 35,
        'base': GEOFABRIK + 'europe/finland/', 'language': 'fi', 'glyphs': LATIN + 'ÅÄÖåäö',
        'label': 'Oulanka & Karhunkierros', 'bundle': 'Oulanka-Karhunkierros', 'family': 4964,
        'bounds': [28.85, 66.10, 29.63, 66.58], 'centre': 'oulanka',
        'coverage': 'Oulanka National Park and the full Karhunkierros from Hautajärvi to Saarua in eastern Ruka, including the Ristikallio approach, Kiutaköngäs and the Pieni Karhunkierros loop from Juuma.',
        'reference': 'https://www.luontoon.fi/en/trails/karhunkierros-trail-kuusamo-10791-en',
        'inspection': ['Hautajärvi', 'Ruka'], 'ice': False,
        'destinations': {
            'hautajarvi': ('Hautajärvi trailhead', 29.0557, 66.5187),
            'oulanka': ('Oulanka Visitor Centre', 29.3147, 66.3683),
            'juuma': ('Juuma', 29.4179, 66.2607), 'ruka': ('Ruka', 29.140, 66.168),
            'saarua': ('Saarua', 29.16539, 66.17287),
        },
    },
    'east-iceland-viknaslodir': {
        **ICELAND, 'label': 'East Iceland & Víknaslóðir', 'bundle': 'East-Iceland-Viknaslodir', 'family': 4965,
        'bounds': [-14.30, 65.15, -13.49, 65.62], 'centre': 'borgarfjordur',
        'coverage': 'The East Iceland coast around Borgarfjörður Eystri, Stórurð and the Víknaslóðir trails through Brúnavík, Breiðavík, Húsavík and Loðmundarfjörður, with the approach to Seyðisfjörður.',
        'reference': 'https://www.east.is/en/place/viknaslodir', 'inspection': ['Bakkagerði', 'Seydisfjordur'],
        'destinations': {
            'borgarfjordur': ('Borgarfjörður Eystri', -13.8161, 65.52696),
            'storurd': ('Stórurð', -13.99652, 65.51475), 'brunavik': ('Brúnavík', -13.68495, 65.52574),
            'husavik': ('Húsavík', -13.67843, 65.40607), 'seydisfjordur': ('Seyðisfjörður', -14.0049, 65.25985),
        },
        'overview_land': {'storurd': [-13.99652, 65.51475]},
    },
    'trollaskagi': {
        **ICELAND, 'label': 'Iceland – Tröllaskagi', 'bundle': 'Iceland-Trollaskagi', 'family': 4966,
        'zone': 27, 'bounds': [-19.52, 65.50, -18.35, 66.22], 'centre': 'dalvik',
        'copernicus_padding_fallback': 'mapzen',
        'coverage': 'Northern Iceland’s Tröllaskagi peninsula, including Dalvík, Ólafsfjörður, Héðinsfjörður, Siglufjörður, Hofsós and the interior valleys and ridges.',
        'reference': 'https://www.northiceland.is/en/destinations/nature/scenic-nature/hedinsfjordur',
        'inspection': ['Dalvík', 'Siglufjörður'], 'required_ice': ['glacier'],
        'destinations': {
            'dalvik': ('Dalvík', -18.53044, 65.97109), 'olafsfjordur': ('Ólafsfjörður', -18.648, 66.07196),
            'hedinsfjordur': ('Héðinsfjörður', -18.81666, 66.10541), 'siglufjordur': ('Siglufjörður', -18.90963, 66.15049),
            'hofsos': ('Hofsós', -19.41102, 65.89746), 'holar': ('Hólar', -19.1116, 65.73319),
        },
        'overview_land': {'holar': [-19.1116, 65.73319]},
    },
    'greenland-arctic-circle-trail': {
        'country': 'Greenland', 'date': '2026-11-29', 'sources': ['greenland'], 'zone': 22,
        'base': GEOFABRIK + 'north-america/greenland/', 'language': 'kl', 'glyphs': LATIN + 'ÆØÅæøå',
        'label': 'Greenland – Arctic Circle Trail', 'bundle': 'Greenland-Arctic-Circle-Trail', 'family': 4967,
        'bounds': [-53.95, 66.75, -50.43, 67.22], 'centre': 'kangerlussuaq',
        'coverage': 'The Arctic Circle Trail between Kangerlussuaq and Sisimiut, with the Kellyville approach, the main trail’s huts, lakes and both gateways.',
        'reference': 'https://arcticcircletrail.gl/hiking/before-you-start/act-navigation-maps-gps/',
        'inspection': ['Kangerlussuaq', 'Sisimiut'],
        'destinations': {
            'kangerlussuaq': ('Kangerlussuaq', -50.689, 67.010),
            'kellyville': ('Kellyville', -50.941, 66.987),
            'itinneqq': ('Itinneq bridge', -52.3263, 66.9915),
            'sisimiut': ('Sisimiut', -53.673, 66.939),
        },
        'overview_land': {'kangerlussuaq': [-50.689, 67.010]},
    },
}
ATLANTIC = ('greenland-arctic-circle-trail',)
WESTERN = tuple(slug for slug in NORDIC_ATLANTIC_WALKING if slug not in ATLANTIC)
GROUPS = {'western-europe': ('Western Europe', WESTERN), 'atlantic-islands': ('Atlantic Islands', ATLANTIC)}


def prepare_collection():
    registry_path = ROOT / 'garmin/map-identities.json'
    registry = json.loads(registry_path.read_text())
    for slug, edition in EDITIONS.items():
        family = edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10000 + 9999, 'tileStartId': family * 10000 + 1}
        if registry.get(slug, identity) != identity or any(
                other != slug and entry['familyId'] == family for other, entry in registry.items()):
            raise ValueError(f'{slug}: Garmin identity already assigned')
        registry[slug] = identity
        west, south, east, north = edition['bounds']
        for name, lon, lat in edition['destinations'].values():
            if not (west < lon < east and south < lat < north):
                raise ValueError(f'{slug}: profile excludes {name}')
        prepare(slug, {'terrain_cache': CACHE, 'ice': True, **edition})
        path = ROOT / 'regions' / slug / 'region.json'
        region = json.loads(path.read_text())
        region['destinations']['island'] = [*region['destinations'][edition['centre']][:2], 9]
        region['repairClippedCoastline'] = True
        write(path, region)
    registry_path.write_text(json.dumps(registry, indent=2) + "\n")

    path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(path.read_text())
    for group in groups:
        if group['label'] == 'Western Europe':
            ordered = (
                ('hornstrandir', ('east-iceland-viknaslodir', 'trollaskagi')),
                ('northern-kungsleden', ('central-kungsleden', 'southern-kungsleden',
                                       'sarek-padjelanta', 'oulanka-karhunkierros')),
            )
            for anchor, slugs in ordered:
                index = group['regions'].index(anchor) + 1
                group['regions'][index:index] = [slug for slug in slugs if slug not in group['regions']]
        elif group['label'] == 'Atlantic Islands':
            group['regions'].extend(slug for slug in ATLANTIC if slug not in group['regions'])
    lines = ['  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups]
    path.write_text('[\n' + ',\n'.join(lines) + '\n]\n')

    path = ROOT / 'config/preview-regions.json'
    catalogue = {item['id']: item for item in json.loads(path.read_text())}
    for slug, edition in EDITIONS.items():
        catalogue[slug] = {'id': slug, 'label': edition['label'], 'url': preview_url(slug)}
    write(path, list(catalogue.values()))


if __name__ == '__main__':
    if tuple(EDITIONS) != NORDIC_ATLANTIC_WALKING:
        raise ValueError('Profiles and release region order differ')
    prepare_collection()
