#!/usr/bin/env python3
"""Prepare 22 European route maps and separate Torres del Paine W/O maps."""

from collections import OrderedDict
import json

from shapely import line_merge, union_all

from openbaremap import ROOT, write
from prepare_german_pyrenees_trails import prepare, relation_geometries
from prepare_oceania_trails import split_route_axis
from regions import (BALTIC_COASTAL_TRAIL, BOHUSLEDEN, MAIN_SUDETES_TRAIL,
                     NEXT_ROUTE_WAVE, TORRES_DEL_PAINE_TREKS,
                     VIA_CZECHIA_NORTH, VIA_DINARICA_WHITE)
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-20'
CACHE = 'next-route-wave-inputs'
WORK = ROOT / 'work/next-route-wave'
ROUTE_SOURCES = WORK / 'route-sources'
EUROPE = 'https://download.geofabrik.de/europe/'
GERMANY = EUROPE + 'germany/'
SPAIN = EUROPE + 'spain/'
SOUTH_AMERICA = 'https://download.geofabrik.de/south-america/'
LATIN = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÄÅÇČĆÈÉÊËĚÍÎÏŁŃÑÓÔÖØŘŚŠÚÛÜÝŽŹŻ'
    'àáâäåçčćèéêëěíîïłńñóôöøřśšúûüýžźżÆæŒœÐðÞþ’'
)


def family(title, root, members, points, *, country, group, sources, zone,
           language, reference, summit=True, roles=None, base=EUROPE,
           overrides=None, glyphs=LATIN, crs=None, status_note=None):
    return {
        'title': title, 'root': root, 'members': members, 'points': points,
        'country': country, 'group': group, 'sources': sources, 'zone': zone,
        'language': language, 'reference': reference, 'summit': summit,
        'roles': roles, 'base': base, 'overrides': overrides or {},
        'glyphs': glyphs, 'crs': crs, 'statusNote': status_note,
    }


FAMILIES = OrderedDict((item['title'], item) for item in (
    family('Via Czechia North', 16828381, VIA_CZECHIA_NORTH, (
        ('Westernmost point', 12.090, 50.253), ('Děčín', 14.214, 50.773),
        ('Broumov', 16.331, 50.586), ('Krnov', 17.704, 50.090),
        ('Easternmost point', 18.852, 49.550)), country='Czechia',
        group='Eastern Europe', sources=('czech-republic',), zone=33,
        language='cs', reference='https://viaczechia.cz/north-trail/'),
    family('Main Sudetes Trail', 951694, MAIN_SUDETES_TRAIL, (
        ('Świeradów-Zdrój', 15.343, 50.909), ('Kłodzko', 16.654, 50.434),
        ('Prudnik', 17.575, 50.322)), country='Poland & Czechia',
        group='Eastern Europe', sources=('poland', 'czech-republic'), zone=33,
        language='pl', reference=(
            'https://turystyczna.szklarskaporeba.pl/en/3131-szklarskaporeba-'
            'the-main-sudeten-trail')),
    family('Bohusleden', 280016, BOHUSLEDEN, (
        ('Älvsåker', 12.107, 57.478), ('Uddevalla', 11.935, 58.350),
        ('Strömstad', 11.171, 58.939)), country='Sweden',
        group='Western Europe', sources=('sweden',), zone=33, language='sv',
        reference='https://bohusleden.westswedentrails.se/en'),
    family('Via Dinarica White Trail', 7388026, VIA_DINARICA_WHITE, (
        ('Postojna', 14.161, 45.774), ('Velebit', 15.650, 44.550),
        ('Dinara', 16.250, 44.050), ('Prenj', 17.750, 43.550),
        ('Sutjeska', 18.720, 43.300), ('Prokletije', 19.650, 42.570)),
        country='Slovenia, Croatia, Bosnia and Herzegovina & Montenegro',
        group='Eastern Europe',
        sources=('slovenia', 'croatia', 'bosnia-herzegovina', 'montenegro', 'albania'),
        zone=34, language='en', reference='https://viadinarica.com/',
        status_note=(
            'This edition follows the complete White Trail geometry currently '
            'present in the pinned parent relation, from Slovenia through '
            'Montenegro. It does not invent the wider southern continuation '
            'where that geometry is absent from the relation.')),
))


BALTIC = (
    family('Baltic Coastal Hiking', 12635615, BALTIC_COASTAL_TRAIL[:1], (
        ('Nida (Lithuania)', 21.006, 55.303), ('Latvia border', 21.070, 56.070)),
        country='Lithuania, Latvia & Estonia', group='Eastern Europe',
        sources=('lithuania', 'latvia', 'estonia'), zone=35, language='en',
        reference='https://baltictrails.eu/en/coastal/route/info', summit=False,
        status_note=(
            'The Lithuanian E9 relation is shorter than the publisher’s full '
            'country itinerary. The map preserves its real mapped components '
            'and gaps and does not invent missing coastal connectors.')),
    family('Baltic Coastal Hiking', 9645842, BALTIC_COASTAL_TRAIL[1:3], (
        ('Latvia border', 21.070, 56.070), ('Rīga', 24.105, 56.950),
        ('Ikla', 24.365, 57.877)), country='Lithuania, Latvia & Estonia',
        group='Eastern Europe', sources=('lithuania', 'latvia', 'estonia'),
        zone=35, language='en',
        reference='https://baltictrails.eu/en/coastal/route/info', summit=False),
    family('Baltic Coastal Hiking', 9645763, BALTIC_COASTAL_TRAIL[3:], (
        ('Ikla', 24.365, 57.877), ('Pärnu', 24.497, 58.385),
        ('Haapsalu', 23.541, 58.943), ('Tallinn', 24.753, 59.437)),
        country='Lithuania, Latvia & Estonia', group='Eastern Europe',
        sources=('lithuania', 'latvia', 'estonia'), zone=35, language='en',
        reference='https://baltictrails.eu/en/coastal/route/info', summit=False),
)


def standalone(title, root, slug, *, country, group, sources, zone, language,
               reference, summit, base=EUROPE, overrides=None, crs=None,
               status_note=None):
    return family(
        title, root, (slug,), (), country=country, group=group, sources=sources,
        zone=zone, language=language, reference=reference, summit=summit,
        base=base, overrides=overrides, crs=crs, status_note=status_note)


STANDALONE = (
    standalone('Sörmlandsleden', 197845, 'sormlandsleden', country='Sweden',
               group='Western Europe', sources=('sweden',), zone=33,
               language='sv', reference='https://www.sormlandsleden.se/',
               summit=False, status_note=(
                   'Sörmlandsleden is a formal loop-and-branch network. Every '
                   'mapped component is retained; no artificial single line is imposed.')),
    standalone('Rothaarsteig', 2018275, 'rothaarsteig', country='Germany',
               group='Western Europe', sources=('nordrhein-westfalen', 'hessen'),
               zone=32, language='de', reference=(
                   'https://www.wanderverband.de/wege/alle-wege/'
               'rothaarsteig-52c19d48a0'), summit=True, base=GERMANY),
    standalone('Camino del Salvador', 2661682, 'camino-del-salvador',
               country='Spain', group='Western Europe',
               sources=('castilla-y-leon', 'asturias'),
               zone=30, language='es', reference=(
                   'https://www.caminodesantiago.gal/en/plan-your-way/the-routes/'
                   'camino-del-salvador'), summit=True, base=SPAIN),
    standalone('W Trek', 2203617, TORRES_DEL_PAINE_TREKS[0], country='Chile',
               group='South America', sources=('chile',), zone=19, language='es',
               reference='https://parquetorresdelpaine.cl/recomendaciones-para-su-viaje-2026/',
               summit=True, base=SOUTH_AMERICA, crs='EPSG:32719', status_note=(
                   'This is a dedicated 10 km W Trek corridor, independent of '
                   'the broader Torres del Paine park edition. Reservations and '
                   'current park access rules remain authoritative.')),
    standalone('O Circuit', 7705906, TORRES_DEL_PAINE_TREKS[1], country='Chile',
               group='South America', sources=('chile',), zone=19, language='es',
               reference='https://parquetorresdelpaine.cl/recomendaciones-para-su-viaje-2026/',
               summit=True, base=SOUTH_AMERICA, crs='EPSG:32719', status_note=(
                   'This is a dedicated 10 km O Circuit corridor, independent '
                   'of the broader Torres del Paine park edition. Reservations, '
                   'seasonal opening and one-way restrictions remain authoritative.')),
)

STANDALONE[0]['destinations'] = {
    'stockholm-region': ('Stockholm region', 17.820, 59.230),
    'sodertalje': ('Södertälje', 17.629, 59.195),
    'nykoping': ('Nyköping', 17.008, 58.753),
    'katrineholm': ('Katrineholm', 16.207, 58.995),
}
STANDALONE[1]['destinations'] = {
    'brilon': ('Brilon', 8.575, 51.395),
    'winterberg': ('Winterberg', 8.533, 51.193),
    'kahler-asten': ('Kahler Asten', 8.489, 51.180),
    'dillenburg': ('Dillenburg', 8.286, 50.741),
}
STANDALONE[2]['destinations'] = {
    'leon': ('León', -5.570, 42.599), 'la-robla': ('La Robla', -5.630, 42.803),
    'pajares': ('Pajares', -5.760, 43.020), 'oviedo': ('Oviedo', -5.849, 43.362),
}
STANDALONE[3]['destinations'] = {
    'central': ('Central sector', -72.986, -50.989),
    'grey': ('Grey Glacier', -73.208, -50.949),
    'french-valley': ('French Valley', -73.045, -50.956),
    'base-torres': ('Base Torres', -72.875, -50.943),
}
STANDALONE[4]['destinations'] = {
    'central': ('Central sector', -72.986, -50.989),
    'dickson': ('Dickson', -73.130, -50.875),
    'john-gardner': ('John Gardner Pass', -73.171, -50.919),
    'grey': ('Grey Glacier', -73.208, -50.949),
}


LABELS = {
    BALTIC_COASTAL_TRAIL[0]: 'Baltic Coastal Hiking 1/6 Nida (Lithuania)–Latvia border',
    BALTIC_COASTAL_TRAIL[1]: 'Baltic Coastal Hiking 2/6 Latvia border–Rīga',
    BALTIC_COASTAL_TRAIL[2]: 'Baltic Coastal Hiking 3/6 Rīga–Ikla',
    BALTIC_COASTAL_TRAIL[3]: 'Baltic Coastal Hiking 4/6 Ikla–Pärnu',
    BALTIC_COASTAL_TRAIL[4]: 'Baltic Coastal Hiking 5/6 Pärnu–Haapsalu',
    BALTIC_COASTAL_TRAIL[5]: 'Baltic Coastal Hiking 6/6 Haapsalu–Tallinn',
    VIA_CZECHIA_NORTH[0]: 'Via Czechia North 1/4 Westernmost point–Děčín',
    VIA_CZECHIA_NORTH[1]: 'Via Czechia North 2/4 Děčín–Broumov',
    VIA_CZECHIA_NORTH[2]: 'Via Czechia North 3/4 Broumov–Krnov',
    VIA_CZECHIA_NORTH[3]: 'Via Czechia North 4/4 Krnov–Easternmost point',
    MAIN_SUDETES_TRAIL[0]: 'Main Sudetes Trail 1/2 Świeradów-Zdrój–Kłodzko',
    MAIN_SUDETES_TRAIL[1]: 'Main Sudetes Trail 2/2 Kłodzko–Prudnik',
    BOHUSLEDEN[0]: 'Bohusleden 1/2 Älvsåker–Uddevalla',
    BOHUSLEDEN[1]: 'Bohusleden 2/2 Uddevalla–Strömstad',
    VIA_DINARICA_WHITE[0]: 'Via Dinarica White Trail 1/5 Postojna–Velebit',
    VIA_DINARICA_WHITE[1]: 'Via Dinarica White Trail 2/5 Velebit–Dinara',
    VIA_DINARICA_WHITE[2]: 'Via Dinarica White Trail 3/5 Dinara–Prenj',
    VIA_DINARICA_WHITE[3]: 'Via Dinarica White Trail 4/5 Prenj–Sutjeska',
    VIA_DINARICA_WHITE[4]: 'Via Dinarica White Trail 5/5 Sutjeska–Prokletije',
    'sormlandsleden': 'Sörmlandsleden', 'rothaarsteig': 'Rothaarsteig',
    'camino-del-salvador': 'Camino del Salvador',
    TORRES_DEL_PAINE_TREKS[0]: 'Torres del Paine W Trek',
    TORRES_DEL_PAINE_TREKS[1]: 'Torres del Paine O Circuit',
}


def edition_spec(slug, family_id, spec):
    label = LABELS[slug]
    item = {
        'label': label, 'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': family_id, 'country': spec['country'], 'sources': spec['sources'],
        'route': spec['title'], 'zone': spec['zone'], 'base': spec['base'],
        'overrides': spec['overrides'], 'language': spec['language'],
        'glyphs': spec['glyphs'], 'reference': spec['reference'],
        'snapshot': SNAPSHOT, 'cache': CACHE, 'terrain_cache': CACHE,
        'coverage': (f'{label}, with 10 km of offline topographic coverage on '
                     'each side of every formally mapped route component.'),
    }
    if spec.get('crs'):
        item['crs'] = spec['crs']
    if spec.get('destinations'):
        item['destinations'] = spec['destinations']
    return item


def finish_profile(slug, spec):
    path = ROOT / 'regions' / slug / 'region.json'
    edition = json.loads(path.read_text())
    edition.update({
        'requireSummitFeatures': spec['summit'],
        'requireIndexContours': spec['summit'],
        'permanentIce': True, 'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are enabled and audit-counted, including explicit zero results.'),
    })
    if not spec['summit'] and 'mountain' not in edition['optionalBasemapLayers']:
        edition['optionalBasemapLayers'].append('mountain')
    if spec.get('statusNote'):
        edition['coverage'] += ' ' + spec['statusNote']
    write(path, edition)


def prepare_spec(spec, family_id):
    source = ROUTE_SOURCES / f'{spec["root"]}.osm'
    geometry, versions = relation_geometries(
        (source,), ((spec['root'], spec['roles']),))[spec['root']]
    if len(spec['members']) == 1:
        sections = (geometry,)
    else:
        sections = split_route_axis(geometry, spec['points'], spec.get('crs') or
                                    f'EPSG:{32600 + spec["zone"]}')
    for slug, section in zip(spec['members'], sections, strict=True):
        item = edition_spec(slug, family_id, spec)
        prepare(slug, item, ((spec['title'], section),), versions, (source,))
        finish_profile(slug, spec)
        family_id += 1
    return family_id


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    by_label = {row['label']: row['regions'] for row in groups}
    western = {*BOHUSLEDEN, 'sormlandsleden', 'rothaarsteig', 'camino-del-salvador'}
    southern = set(TORRES_DEL_PAINE_TREKS)
    for offset, slug in enumerate(NEXT_ROUTE_WAVE):
        family_id = 5425 + offset
        identity = {'familyId': family_id, 'productId': 1,
                    'tileStartId': family_id * 10_000 + 1,
                    'tileEndId': family_id * 10_000 + 9_999}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family_id
                for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family_id} is in use')
        identities[slug] = identity
        previews[slug] = {'id': slug, 'label': LABELS[slug], 'url': preview_url(slug)}
        group = ('South America' if slug in southern else
                 'Western Europe' if slug in western else 'Eastern Europe')
        if slug not in by_label[group]:
            by_label[group].append(slug)
    write(identities_path, identities)
    write(previews_path, list(previews.values()))
    write(groups_path, groups)


def main():
    family_id = 5425
    ordered = (
        *BALTIC,
        FAMILIES['Via Czechia North'], FAMILIES['Main Sudetes Trail'],
        FAMILIES['Bohusleden'], *STANDALONE[:3],
        FAMILIES['Via Dinarica White Trail'], *STANDALONE[3:],
    )
    for spec in ordered:
        family_id = prepare_spec(spec, family_id)
    if family_id != 5449 or len(NEXT_ROUTE_WAVE) != 24:
        raise ValueError(f'Unexpected route-wave registry or final family ID: {family_id}')
    register()
    print('Prepared 24 route editions with Garmin families 5425–5448.')


if __name__ == '__main__':
    main()
