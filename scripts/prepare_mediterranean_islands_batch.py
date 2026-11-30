#!/usr/bin/env python3
"""Prepare the Mediterranean island editions and verify their land anchors."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from pyproj import Geod
from shapely.geometry import Point, box, shape
from shapely.strtree import STRtree

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare
from regions import MEDITERRANEAN_ISLANDS_BATCH, region_path
from stage_mountain_editions import preview_url
from validate_region import label_glyphs


# Coordinates are on the named island, with the default opening point first.
ISLANDS = {
    'tuscan-archipelago': (
        'Tuscan Archipelago', 'Italy', [9.72, 42.18, 11.15, 43.47],
        [('Elba', 10.320, 42.816), ('Giglio', 10.902, 42.357), ('Giannutri', 11.0999, 42.2534),
         ('Capraia', 9.814, 43.044), ('Pianosa', 10.074, 42.586), ('Montecristo', 10.312, 42.333),
         ('Gorgona', 9.897, 43.428)]),
    'pontine-islands': (
        'Pontine Islands', 'Italy', [12.82, 40.75, 13.48, 41.01],
        [('Ponza', 12.9525, 40.9035), ('Palmarola', 12.856, 40.937), ('Zannone', 13.053, 40.969),
         ('Gavi', 13.0013, 40.9352), ('Ventotene', 13.429, 40.792), ('Santo Stefano', 13.453, 40.790)]),
    'tremiti-islands': (
        'Tremiti Islands', 'Italy', [15.45, 42.09, 15.77, 42.25],
        [('San Domino', 15.486, 42.118), ('San Nicola', 15.5148, 42.1269), ('Capraia', 15.515, 42.139),
         ('Cretaccio', 15.500, 42.123), ('Pianosa', 15.7479, 42.2244)]),
    'dalmatian-islands': (
        'Dalmatian Islands', 'Croatia', [14.53, 42.58, 18.08, 44.44],
        [('Hvar', 16.446, 43.172), ('Brač', 16.628, 43.306), ('Vis', 16.154, 43.043),
         ('Šolta', 16.301, 43.385), ('Korčula', 16.789, 42.962), ('Lastovo', 16.889, 42.756),
         ('Mljet', 17.5625, 42.7403), ('Šipan', 17.887, 42.726), ('Lopud', 17.948, 42.684),
         ('Koločep', 18.011, 42.675), ('Dugi Otok', 15.124, 43.929), ('Ugljan', 15.158, 44.087),
         ('Pašman', 15.349, 43.947), ('Kornat', 15.333, 43.809), ('Žut', 15.285, 43.881),
         ('Murter', 15.601, 43.814), ('Žirje', 15.659, 43.649), ('Prvić', 15.799, 43.731),
         ('Zlarin', 15.843, 43.693), ('Iž', 15.120, 44.033), ('Molat', 14.8102, 44.2468),
         ('Ist', 14.7546, 44.2694), ('Olib', 14.785, 44.380), ('Silba', 14.695, 44.378),
         ('Premuda', 14.5951, 44.3452), ('Biševo', 16.010, 42.976)]),
    'kvarner-islands': (
        'Kvarner Islands', 'Croatia', [14.14, 44.25, 15.32, 45.27],
        [('Krk', 14.577, 45.028), ('Cres', 14.413, 44.900), ('Lošinj', 14.465, 44.537),
         ('Rab', 14.765, 44.780), ('Pag', 15.1456, 44.3782), ('Susak', 14.304, 44.505),
         ('Unije', 14.254, 44.642), ('Ilovik', 14.547, 44.454),
         ('Vele Srakane', 14.3038, 44.5851), ('Male Srakane', 14.332, 44.562), ('Prvić', 14.798, 44.912)]),
    'ionian-islands': (
        'Ionian Islands', 'Greece', [19.30, 37.60, 21.23, 39.99],
        [('Corfu', 19.915, 39.616), ('Paxos', 20.164, 39.211), ('Antipaxos', 20.232, 39.149),
         ('Lefkada', 20.652, 38.736), ('Meganisi', 20.786, 38.651), ('Ithaca', 20.6699, 38.4284),
         ('Kefalonia', 20.581, 38.188), ('Zakynthos', 20.794, 37.779), ('Othoni', 19.405, 39.847),
         ('Erikoussa', 19.580, 39.883), ('Mathraki', 19.522, 39.766),
         ('Kalamos', 20.927, 38.622), ('Kastos', 20.920, 38.5805)]),
    'cyclades': (
        'Cyclades', 'Greece', [24.15, 36.28, 26.17, 38.07],
        [('Naxos', 25.475, 37.064), ('Andros', 24.865, 37.835), ('Tinos', 25.133, 37.583),
         ('Mykonos', 25.378, 37.445), ('Delos', 25.269, 37.400), ('Rineia', 25.229, 37.410),
         ('Syros', 24.929, 37.431), ('Kea', 24.317, 37.605), ('Kythnos', 24.405, 37.397),
         ('Serifos', 24.477, 37.155), ('Sifnos', 24.720, 36.966), ('Milos', 24.417, 36.742),
         ('Kimolos', 24.574, 36.801), ('Polyaigos', 24.630, 36.765), ('Paros', 25.147, 37.060),
         ('Antiparos', 25.059, 36.994), ('Despotiko', 24.996, 36.966), ('Amorgos', 25.902, 36.833),
         ('Donousa', 25.811, 37.108), ('Pano Koufonisi', 25.603, 36.937), ('Kato Koufonisi', 25.590, 36.921),
         ('Schinoussa', 25.528, 36.870), ('Iraklia', 25.450, 36.845), ('Keros', 25.651, 36.893),
         ('Ios', 25.324, 36.734), ('Sikinos', 25.122, 36.679), ('Folegandros', 24.911, 36.630),
         ('Santorini', 25.445, 36.405), ('Thirasia', 25.338, 36.430), ('Anafi', 25.775, 36.355)]),
    'dodecanese': (
        'Dodecanese', 'Greece', [26.19, 35.31, 29.70, 37.51],
        [('Rhodes', 28.102, 36.292), ('Kos', 27.187, 36.856), ('Kalymnos', 26.965, 36.983),
         ('Leros', 26.848, 37.151), ('Patmos', 26.549, 37.306), ('Lipsi', 26.778, 37.294),
         ('Agathonisi', 26.970, 37.460), ('Arki', 26.737, 37.388), ('Marathi', 26.7256, 37.3695),
         ('Nisyros', 27.165, 36.591), ('Tilos', 27.362, 36.443), ('Symi', 27.843, 36.595),
         ('Chalki', 27.565, 36.227), ('Alimia', 27.706, 36.273), ('Astypalaia', 26.3121, 36.5532),
         ('Karpathos', 27.142, 35.632), ('Kasos', 26.922, 35.397), ('Saria', 27.224, 35.876),
         ('Telendos', 26.9072, 37.0096), ('Pserimos', 27.142, 36.935), ('Kastellorizo', 29.586, 36.141),
         ('Ro', 29.503, 36.156), ('Strongyli', 29.632, 36.112)]),
    'evia-sporades': (
        'Evia & Sporades', 'Greece', [22.79, 37.92, 24.75, 39.53],
        [('Evia', 23.781, 38.605), ('Skiathos', 23.466, 39.169), ('Skopelos', 23.686, 39.114),
         ('Alonissos', 23.903, 39.194), ('Skyros', 24.534, 38.868), ('Peristera', 23.9733, 39.1808),
         ('Kyra Panagia', 24.076, 39.325), ('Gioura', 24.1721, 39.3956), ('Psathoura', 24.181, 39.495),
         ('Piperi', 24.329, 39.347), ('Skantzoura', 24.113, 39.069)]),
    'saronic-islands': (
        'Saronic Islands', 'Greece', [23.03, 37.19, 23.70, 38.01],
        [('Aegina', 23.482, 37.737), ('Agistri', 23.339, 37.694), ('Salamis', 23.490, 37.927),
         ('Poros', 23.469, 37.515), ('Hydra', 23.472, 37.333), ('Dokos', 23.331, 37.337),
         ('Spetses', 23.131, 37.254), ('Spetsopoula', 23.1647, 37.2266),
         ('Moni', 23.4336, 37.6906), ('Aponissos', 23.3159, 37.6798)]),
    'north-east-aegean-islands': (
        'North & East Aegean Islands', 'Greece', [24.47, 37.50, 27.13, 40.94],
        [('Lesvos', 26.257, 39.227), ('Thasos', 24.655, 40.694), ('Samothrace', 25.582, 40.458),
         ('Limnos', 25.1387, 39.9244), ('Agios Efstratios', 25.001, 39.520), ('Chios', 26.006, 38.395),
         ('Oinousses', 26.229, 38.526), ('Psara', 25.570, 38.574), ('Antipsara', 25.5125, 38.5403),
         ('Samos', 26.830, 37.745), ('Ikaria', 26.174, 37.584), ('Fourni', 26.499, 37.563),
         ('Thymaina', 26.451, 37.588)]),
    'kythira-antikythira': (
        'Kythira & Antikythira', 'Greece', [22.86, 35.81, 23.37, 36.43],
        [('Kythira', 22.963, 36.210), ('Antikythira', 23.306, 35.861)]),
}

INSPECTION_NAMES = {
    'tuscan-archipelago': ['Portoferraio'],
    'pontine-islands': ['Ponza'],
    'tremiti-islands': ['Isola di San Domino', 'Isola di San Nicola', 'Isola di Capraia',
                       'Isola Cretaccio', 'Isola di Pianosa'],
    'dalmatian-islands': ['Hvar'],
    'kvarner-islands': ['Krk'],
    'ionian-islands': ['Argostoli'],
    'cyclades': ['Ermoupoli'],
    'dodecanese': ['Rhodes'],
    'evia-sporades': ['Karystos'],
    'saronic-islands': ['Poros'],
    'north-east-aegean-islands': ['Mytilene'],
    'kythira-antikythira': ['Potamos'],
}

COUNTRIES = {slug: entry[1] for slug, entry in ISLANDS.items()}
GROUPS = {'mediterranean-islands': ('Mediterranean Islands', MEDITERRANEAN_ISLANDS_BATCH)}
GREEK = 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩάέήίόύώϊϋΐΰαβγδεζηθικλμνξοπρσςτυφχψω'
LATIN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
SOURCES = {
    'Greece': ('greece', 'europe/greece/', '2026-11-17', 'balkans', 'el', GREEK),
    'Croatia': ('croatia', 'europe/croatia/', '2026-11-29', 'mediterranean-islands-inputs', 'hr', 'ČĆĐŠŽčćđšž'),
    'Italy': ('centro', 'europe/italy/centro/', '2026-11-27', 'mediterranean-islands-inputs', 'it', 'ÀÈÉÌÒÙàèéìòù'),
}
# The regional Geofabrik outlines miss Ventotene, Santo Stefano and the
# Tremiti Pianosa. Both editions use the same complete national extract.
ITALY_SOURCE = ('italy', 'europe/italy/', '2026-11-29', 'mediterranean-islands-inputs',
                'it', SOURCES['Italy'][-1])


def audit_coast():
    source = json.loads((ROOT / 'coast-sources.lock.json').read_text())
    coast = ROOT / source['path']
    if digest(coast) != source['sha256']:
        raise ValueError('Pinned coastline changed')
    toolchain = json.loads((ROOT / 'topography-toolchain.lock.json').read_text())
    tool = toolchain['ogr2ogr']
    if digest(tool['path']) != tool['sha256']:
        raise ValueError('Pinned coastline extraction tool changed')
    env = dict(os.environ, PROJ_DATA=str(Path(toolchain['proj_database']['path']).parent))
    with TemporaryDirectory(prefix='openbaremap-island-coverage-') as temp:
        land_path = Path(temp) / 'land.geojson'
        subprocess.run([tool['path'], '-f', 'GeoJSON', str(land_path),
                        '/vsizip/' + str(coast) + '/land-polygons-split-4326/land_polygons.shp',
                        '-spat', '9', '35', '30', '46', '-clipsrc', '9', '35', '30', '46'], env=env, check=True)
        pieces = [shape(f['geometry']) for f in json.loads(land_path.read_text())['features']]
    land = STRtree(pieces)
    missing = []
    for slug, (_, _, bounds, anchors) in ISLANDS.items():
        footprint = box(*bounds)
        for name, lon, lat in anchors:
            components = land.query(Point(lon, lat), predicate='covered_by')
            if not len(components) or not all(footprint.covers(pieces[index]) for index in components):
                missing.append(f'{slug}: {name} ({lon}, {lat})')
    if missing:
        raise ValueError('Island anchors outside mapped land or footprint:\n' + '\n'.join(missing))


def main():
    if tuple(ISLANDS) != MEDITERRANEAN_ISLANDS_BATCH:
        raise ValueError('Island profiles do not match the registered editions')
    audit_coast()
    registry_path = ROOT / 'garmin/map-identities.json'
    registry = json.loads(registry_path.read_text())

    for family, (slug, (label, country, bounds, islands)) in enumerate(ISLANDS.items(), start=4930):
        identity = {'familyId': family, 'productId': 1, 'tileEndId': family * 10_000 + 9_999,
                    'tileStartId': family * 10_000 + 1}
        if registry.get(slug, identity) != identity or any(
                slug != existing and family == record['familyId'] for existing, record in registry.items()):
            raise ValueError(f'{slug}: Garmin family ID already in use')
        registry[slug] = identity
        source, base, date, cache, lang, glyphs = (
            ITALY_SOURCE if slug in {'pontine-islands', 'tremiti-islands'} else SOURCES[country])
        destinations = {name: (name, lon, lat) for name, lon, lat in islands}
        names = list(destinations)
        description = f'{label}, {country}. Includes ' + ', '.join(names[:-1]) + f' and {names[-1]}.'
        bundle = '-'.join(label.replace('&', '').split())
        zone = {'Italy': 32 if slug == 'tuscan-archipelago' else 33,
                'Croatia': 33, 'Greece': 35 if (bounds[0] + bounds[2]) / 2 >= 24 else 34}[country]
        prepare(slug, {
            'label': label, 'bundle': bundle, 'family': family, 'zone': zone, 'bounds': bounds,
            'base': 'https://download.geofabrik.de/' + base, 'date': date, 'sources': [source], 'cache': cache,
            'terrain_cache': 'mediterranean-islands-inputs', 'language': lang, 'glyphs': LATIN + glyphs,
            'coverage': description, 'destinations': destinations,
            'inspection': INSPECTION_NAMES[slug],
            'ice': True, 'copernicus_padding_fallback': 'mapzen',
        })
        path = region_path(slug, 'region.json')
        edition = json.loads(path.read_text())
        longitude, latitude = islands[0][1:]
        span = Geod(ellps='WGS84').inv(bounds[0], latitude, bounds[2], latitude)[2]
        zoom = 8 if span > 130_000 else 9 if span > 50_000 else 10
        edition['destinations']['island'] = [longitude, latitude, zoom]
        edition['overviewLandAnchors'] = {names[0]: [longitude, latitude]}
        edition['islandValidationAnchors'] = edition['validationAnchors']
        edition['islandValidationZooms'] = [12]
        edition['optionalBasemapLayers'] = ['water_name', 'cycling_route', 'ferry', 'island_name',
                                             'railway', 'station', 'hiking_route', 'boundary']
        if slug in {'pontine-islands', 'tremiti-islands', 'kythira-antikythira'}:
            edition['optionalBasemapLayers'] += ['water', 'waterway']
        edition['ignoreSourceHeaderBounds'] = True
        edition['repairClippedCoastline'] = True
        write(path, edition)
        label_glyphs(slug)
        if not region_path(slug, 'legend/legend-manifest.json').is_file():
            subprocess.run([sys.executable, 'scripts/build_app_legend.py', '--region', slug],
                           cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    registry_path.write_text(json.dumps(registry, indent=2) + '\n')
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    for group in groups:
        if group['label'] == 'Mediterranean Islands':
            group['regions'].extend(slug for slug in ISLANDS if slug not in group['regions'])
    rows = ['  ' + json.dumps(group, ensure_ascii=False, separators=(',', ':')) for group in groups]
    groups_path.write_text('[\n' + ',\n'.join(rows) + '\n]\n')

    catalogue_path = ROOT / 'config/preview-regions.json'
    catalogue = {entry['id']: entry for entry in json.loads(catalogue_path.read_text())}
    for slug, (label, _, _, _) in ISLANDS.items():
        catalogue[slug] = {'id': slug, 'label': label, 'url': preview_url(slug)}
    catalogue_path.write_text(json.dumps(list(catalogue.values()), indent=2) + '\n')


if __name__ == '__main__':
    main()
