#!/usr/bin/env python3
"""Prepare Alta Via 1/2, Via degli Dei and the GR10/GR11/HRP update."""

import json
from pathlib import Path

import osmium
from shapely import line_merge, union_all
from shapely.geometry import shape

from openbaremap import ROOT, write
from prepare_german_pyrenees_trails import (
    EDITIONS as GERMAN_PYRENEES_EDITIONS,
    GR10,
    GR11_STAGES,
    HRP,
    PYRENEES,
    prepare,
    relation_geometries,
)
from regions import ALTA_VIA_VIA_DEGLI_DEI_HRP, ITALIAN_ROUTE_TRAILS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-08'
CACHE = 'italian-route-trails-inputs'
RELATIONS = ROOT / 'data/regions' / CACHE / 'relations'
ITALY = 'https://download.geofabrik.de/europe/italy/'
NORD_EST = ITALY + 'nord-est/'
CENTRO = ITALY + 'centro/'
GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÀÈÉÌÒÙàèéìòù'
VIA_DEGLI_DEI_STAGES = (
    10743378, 10743377, 10743376, 10743375, 21522305, 10743374,
)
RELATION_ROOTS = (177743, 404914, 222322, *VIA_DEGLI_DEI_STAGES)


def edition(label, bundle, family, route, sources, roots, reference, coverage,
            destinations, inspection, *, base=NORD_EST, overrides=None, zone=32):
    return {
        'label': label, 'bundle': bundle, 'family': family, 'route': route,
        'country': 'Italy', 'sources': sources, 'roots': roots, 'zone': zone,
        'base': base, 'overrides': overrides or {}, 'snapshot': SNAPSHOT,
        'cache': CACHE, 'terrain_cache': CACHE, 'language': 'it',
        'glyphs': GLYPHS, 'reference': reference, 'coverage': coverage,
        'destinations': destinations, 'inspection': inspection,
    }


EDITIONS = {
    'alta-via-1': edition(
        'Alta Via 1', 'Alta-Via-1', 5210, 'Alta Via 1', ('nord-est',),
        ((177743, {''}),),
        'https://www.prenotarifugi.cai.it/en/itinerario/high-way-no-1-dolomiti/',
        ('The principal Alta Via 1 through the Dolomites from Lago di Braies '
         'to Belluno, with 10 km of offline topographic coverage on each side '
         'of the formal route.'),
        {
            'start': ('Lago di Braies', 12.0855, 46.6947),
            'middle': ('Passo Falzarego', 12.0091, 46.5192),
            'finish': ('Belluno', 12.2170, 46.1380),
        }, ['Belluno']),
    'alta-via-2': edition(
        'Alta Via 2', 'Alta-Via-2', 5211, 'Alta Via 2', ('nord-est',),
        ((404914, {''}),),
        'https://www.visitdolomitibellunesi.com/en/what-to-do/hiking/alte-vie/alta-via-2-of-the-dolomites',
        ('The principal Alta Via 2 through the Dolomites from Bressanone to '
         'Feltre, with 10 km of offline topographic coverage on each side of '
         'the formal route.'),
        {
            'start': ('Bressanone', 11.6575, 46.7164),
            'middle': ('Passo San Pellegrino', 11.7888, 46.3786),
            'finish': ('Feltre', 11.9250, 46.0186),
        }, ['Feltre']),
    'via-degli-dei': edition(
        'Via degli Dei', 'Via-degli-Dei', 5212, 'Via degli Dei',
        ('nord-est', 'centro'),
        tuple((root, {''}) for root in VIA_DEGLI_DEI_STAGES),
        'https://www.viadeglidei.it/',
        ('The complete six-stage Via degli Dei from Bologna to Florence, with '
         '10 km of offline topographic coverage on each side of the formal '
         'route.'),
        {
            'start': ('Bologna', 11.3430, 44.4938),
            'middle': ('Passo della Futa', 11.2788, 44.0947),
            'finish': ('Florence', 11.2558, 43.7696),
        }, ['Bologna', 'Florence'], base=ITALY,
        overrides={'nord-est': NORD_EST, 'centro': CENTRO}),
}


def relation_paths():
    return tuple(RELATIONS / f'{identifier}.osm' for identifier in RELATION_ROOTS)


def relation_version(path, identifier):
    for relation in osmium.FileProcessor(str(path), osmium.osm.RELATION):
        if relation.id == identifier:
            return str(relation.id), relation.version
    raise ValueError(f'{path}: relation {identifier} is absent')


def prepare_italian_routes():
    paths = relation_paths()
    geometries = relation_geometries(paths, tuple(
        root for spec in EDITIONS.values() for root in spec['roots']))
    for slug, spec in EDITIONS.items():
        roots = [root for root, _roles in spec['roots']]
        geometry = line_merge(union_all([geometries[root][0] for root in roots]))
        versions = {key: value for root in roots
                    for key, value in geometries[root][1].items()}
        route_sources = tuple(RELATIONS / f'{root}.osm' for root in roots)
        if slug == 'via-degli-dei':
            key, value = relation_version(RELATIONS / '222322.osm', 222322)
            versions[key] = value
            route_sources = (RELATIONS / '222322.osm', *route_sources)
        prepare(slug, spec, ((spec['route'], geometry),), versions, route_sources)


def prepare_pyrenees_update():
    spec = GERMAN_PYRENEES_EDITIONS['gr10-gr11-pyrenees']
    directory = ROOT / 'regions/gr10-gr11-pyrenees'
    existing = json.loads((directory / 'trail-route.geojson').read_text())
    routes = {
        feature['properties']['name']: shape(feature['geometry'])
        for feature in existing['features']
    }
    if not {'GR10', 'GR11'} <= routes.keys():
        raise ValueError('The published GR10 and GR11 route lines are absent')
    hrp = relation_geometries(PYRENEES, ((HRP, {''}),))[HRP]
    provenance = json.loads((directory / 'boundary-source.json').read_text())
    versions = dict(provenance['routeRelations'])
    versions.update(hrp[1])
    prepare('gr10-gr11-pyrenees', spec,
            (('GR10', routes['GR10']), ('GR11', routes['GR11']),
             ('HRP', hrp[0])), versions, PYRENEES)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileStartId': family * 10_000 + 1,
                    'tileEndId': family * 10_000 + 9_999}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family
                for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    write(identities_path, identities)

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug in ALTA_VIA_VIA_DEGLI_DEI_HRP:
        spec = EDITIONS.get(slug, GERMAN_PYRENEES_EDITIONS.get(slug))
        previews[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    write(previews_path, list(previews.values()))

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    additions = {
        'European Alps': ('alta-via-1', 'alta-via-2'),
        'Western Europe': ('via-degli-dei',),
    }
    for group in groups:
        for slug in additions.get(group['label'], ()):
            if slug not in group['regions']:
                group['regions'].append(slug)
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != ITALIAN_ROUTE_TRAILS:
        raise ValueError('Italian trail specifications and registry differ')
    prepare_italian_routes()
    prepare_pyrenees_update()
    register()
    print('Prepared Alta Via 1/2, Via degli Dei and the GR10/GR11/HRP update.')


if __name__ == '__main__':
    main()
