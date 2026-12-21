#!/usr/bin/env python3
"""Prepare the five source-cleared European roadmap families as 22 maps."""

from collections import OrderedDict
import json
import shutil

import osmium
from shapely import line_merge, union_all

from openbaremap import ROOT, write
from prepare_german_pyrenees_trails import prepare, relation_geometries
from prepare_oceania_trails import split_route_axis
from regions import (BALTIC_FOREST_TRAIL, EUROPE_ROADMAP_ROUTES, HAERVEJEN,
                     KOM_EMINE, NATIONAL_BLUE_TRAIL, SNP_TRAIL)
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-19'
CACHE = 'europe-roadmap-inputs'
INPUTS = ROOT / 'data/regions' / CACHE
EUROPE = 'https://download.geofabrik.de/europe/'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÁÄÉÍÓÖŐÚÜŰáäéíóöőúüűČĎĹĽŇÔŔŠŤŽčďĺľňôŕšťž'
    'ÆØÅæøåĀČĒĢĪĶĻŅŠŪŽāčēģīķļņšūžÕÄÖÜõäöü'
    '’'
)
CYRILLIC = 'АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЬЮЯабвгдежзийклмнопрстуфхцчшщъьюя'

PATHS = {
    slug: INPUTS / f'{slug}-261219.osm.pbf'
    for slug in ('hungary', 'slovakia', 'czech-republic', 'bulgaria', 'denmark',
                 'lithuania', 'latvia', 'estonia')
}


def family(title, root, members, points, *, country, group, sources, zone,
           language, reference, summit=True, roles=None, glyphs=GLYPHS):
    return {
        'title': title, 'root': root, 'members': members, 'points': points,
        'country': country, 'group': group, 'sources': sources, 'zone': zone,
        'language': language, 'reference': reference, 'summit': summit,
        'roles': roles, 'glyphs': glyphs,
    }


FAMILIES = OrderedDict((item['title'], item) for item in (
    family('National Blue Trail', 3020505, NATIONAL_BLUE_TRAIL, (
        ('Írott-kő', 16.43377, 47.352), ('Nagyvázsony', 17.696, 46.983),
        ('Budapest', 18.960, 47.540), ('Szarvaskő', 20.330, 48.230),
        ('Hollóháza', 21.416, 48.540)), country='Hungary',
        group='Eastern Europe', sources=('hungary',), zone=34, language='hu',
        reference='https://www.kektura.hu/okt-szakaszok'),
    family('SNP Trail', 7700604, SNP_TRAIL, (
        ('Devín', 16.97994, 48.173), ('Trenčín', 18.042, 48.894),
        ('Telgárt', 20.190, 48.852), ('Dukla', 21.7008, 49.417)),
        country='Slovakia & Czechia', group='Eastern Europe',
        sources=('slovakia', 'czech-republic'), zone=34, language='sk',
        reference='https://www.cestahrdinov.sk/cesta-hrdinov-snp/'),
    family('Kom–Emine', 254283, KOM_EMINE, (
        ('Kom', 23.0521, 43.175), ('Zlatitsa', 24.139, 42.716),
        ('Vratnik', 26.000, 42.850), ('Cape Emine', 27.899, 42.704)),
        country='Bulgaria', group='Eastern Europe', sources=('bulgaria',),
        zone=35, language='bg',
        reference='https://www.era-ewv-ferp.org/e-paths/e3/e3-in-bulgaria/',
        glyphs=GLYPHS + CYRILLIC),
    family('Hærvejen', 1792585, HAERVEJEN, (
        ('Padborg', 9.356, 54.827), ('Jelling', 9.535, 55.756),
        ('Viborg', 9.402, 56.453), ('Aars', 9.514, 56.803),
        ('Northern branches', 10.200, 57.650)), country='Denmark',
        group='Western Europe', sources=('denmark',), zone=32, language='da',
        reference='https://udinaturen.dk/rute/vandrerute/?routeid=67d3512a-3dc0-11ef-8def-0d9dc0953e61',
        summit=False),
))

BALTIC_GROUPS = (
    range(51, 64), range(64, 77), range(77, 90), range(90, 103),
    range(1, 13), range(13, 26), range(26, 39), range(39, 51),
)
BALTIC_ROOTS = (6519670, 11116577, 11346181)
BALTIC_LABELS = (
    'Lazdijai–Kaunas', 'Kaunas–Gaulėnai', 'Pavandenė–Kalvene',
    'Kalvene–Rīga', 'Rīga–Gaujiena', 'Gaujiena–Varnja',
    'Varnja–Mahu', 'Mahu–Tallinn',
)


def source_paths(spec):
    return tuple(PATHS[name] for name in spec['sources'])


def edition_spec(slug, label, family_id, family_spec):
    return {
        'label': label,
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': family_id, 'country': family_spec['country'],
        'sources': family_spec['sources'], 'route': family_spec['title'],
        'zone': family_spec['zone'], 'base': EUROPE, 'overrides': {},
        'language': family_spec['language'],
        'glyphs': family_spec.get('glyphs', GLYPHS),
        'reference': family_spec['reference'], 'snapshot': SNAPSHOT,
        'cache': CACHE, 'terrain_cache': CACHE, 'group': family_spec['group'],
        'coverage': (
            f'{label}, with 10 km of offline topographic coverage on each side '
            'of the mapped walking route.'),
    }


def finish_profile(slug, spec, *, branch_note=None):
    path = ROOT / 'regions' / slug / 'region.json'
    profile = json.loads(path.read_text())
    profile.update({
        'requireSummitFeatures': spec['summit'],
        'requireIndexContours': spec['summit'],
        'permanentIce': True, 'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are enabled and audit-counted, including explicit zero results.'),
    })
    if not spec['summit'] and 'mountain' not in profile['optionalBasemapLayers']:
        profile['optionalBasemapLayers'].append('mountain')
    if branch_note:
        profile['coverage'] += ' ' + branch_note
    write(path, profile)
    if slug in KOM_EMINE:
        shutil.copytree(
            ROOT / 'regions/rila-bulgaria/fonts', ROOT / 'regions' / slug / 'fonts',
            dirs_exist_ok=True)


def baltic_stage_ids(paths, allowed):
    stages = {}
    for path in paths:
        for relation in osmium.FileProcessor(str(path), osmium.osm.RELATION):
            if relation.id not in allowed:
                continue
            tags = dict(relation.tags)
            if tags.get('ref') == 'E11' and tags.get('section_ref', '').isdigit():
                number = int(tags['section_ref'])
                if number in stages and stages[number] != relation.id:
                    raise ValueError(f'Baltic Forest Trail section {number} is duplicated')
                stages[number] = relation.id
    missing = set(range(1, 103)) - set(stages)
    if missing:
        raise ValueError(f'Baltic Forest Trail sections missing: {sorted(missing)}')
    return stages


def prepare_families():
    family_id = 5385
    for spec in FAMILIES.values():
        paths = source_paths(spec)
        geometry, versions = relation_geometries(
            paths, ((spec['root'], spec['roles']),))[spec['root']]
        crs = f'EPSG:{32600 + spec["zone"]}'
        sections = split_route_axis(geometry, spec['points'], crs)
        for index, (slug, section) in enumerate(zip(spec['members'], sections, strict=True), 1):
            start, finish = spec['points'][index - 1][0], spec['points'][index][0]
            label = f'{spec["title"]} {index}/{len(spec["members"])} {start}–{finish}'
            item = edition_spec(slug, label, family_id, spec)
            prepare(slug, item, ((spec['title'], section),), versions, paths)
            finish_profile(slug, spec, branch_note=(
                'This northern edition includes both signed branches to Hirtshals '
                'and Frederikshavn.' if slug == HAERVEJEN[-1] else None))
            family_id += 1
    return family_id


def prepare_baltic(family_id):
    paths = source_paths({'sources': ('lithuania', 'latvia', 'estonia')})
    roots = relation_geometries(paths, tuple((root, None) for root in BALTIC_ROOTS))
    allowed = {int(identifier) for root in BALTIC_ROOTS for identifier in roots[root][1]}
    stages = baltic_stage_ids(paths, allowed)
    all_stage_ids = tuple(stages[number] for number in range(1, 103))
    stage_geometry = relation_geometries(paths, tuple((identifier, None) for identifier in all_stage_ids))
    versions = {key: value for root in BALTIC_ROOTS for key, value in roots[root][1].items()}
    grouped = [line_merge(union_all([stage_geometry[stages[number]][0]
                                     for number in numbers]))
               for numbers in BALTIC_GROUPS]
    # Latvia's parent relation contains a small number of direct connecting
    # ways in addition to the 102 numbered stages. Retain them and assign each
    # genuine line component to the nearest stage group; never invent a link.
    full = line_merge(union_all([roots[root][0] for root in BALTIC_ROOTS]))
    extras = full.difference(union_all(grouped))

    def lines(geometry):
        if geometry.geom_type == 'LineString':
            return [geometry]
        return [line for part in getattr(geometry, 'geoms', ()) for line in lines(part)]

    for extra in lines(extras):
        if extra.length < 1e-9:
            continue
        target = min(range(len(grouped)), key=lambda index: grouped[index].distance(extra))
        grouped[target] = line_merge(union_all((grouped[target], extra)))
    spec = {'title': 'Baltic Forest Trail', 'country': 'Lithuania, Latvia & Estonia',
            'group': 'Eastern Europe', 'sources': ('lithuania', 'latvia', 'estonia'),
            'zone': 35, 'language': 'en', 'summit': False,
            'reference': 'https://baltictrails.eu/en/forest/route/info'}
    for index, (slug, numbers, label, geometry) in enumerate(zip(
            BALTIC_FOREST_TRAIL, BALTIC_GROUPS, BALTIC_LABELS, grouped,
            strict=True), 1):
        item = edition_spec(
            slug, f'Baltic Forest Trail {index}/{len(BALTIC_FOREST_TRAIL)} {label}',
            family_id, spec)
        prepare(slug, item, ((f'Baltic Forest Trail sections {numbers.start}–{numbers.stop - 1}',
                              geometry),), versions, paths)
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
    by_label = {group['label']: group for group in groups}
    for offset, slug in enumerate(EUROPE_ROADMAP_ROUTES):
        family_id = 5385 + offset
        identity = {'familyId': family_id, 'productId': 1,
                    'tileStartId': family_id * 10_000 + 1,
                    'tileEndId': family_id * 10_000 + 9_999}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family_id
                for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family_id} is in use')
        identities[slug] = identity
        profile = json.loads((ROOT / 'regions' / slug / 'region.json').read_text())
        previews[slug] = {'id': slug, 'label': profile['name'], 'url': preview_url(slug)}
        group = ('Western Europe' if slug in HAERVEJEN else 'Eastern Europe')
        if slug not in by_label[group]['regions']:
            by_label[group]['regions'].append(slug)
    write(identities_path, identities)
    write(previews_path, list(previews.values()))
    write(groups_path, groups)


def main():
    if len(EUROPE_ROADMAP_ROUTES) != 22:
        raise ValueError('European roadmap registry must contain 22 editions')
    next_id = prepare_families()
    next_id = prepare_baltic(next_id)
    if next_id != 5407:
        raise ValueError(f'Unexpected final Garmin family ID: {next_id}')
    register()
    print('Prepared 22 European roadmap editions with Garmin families 5385–5406.')


if __name__ == '__main__':
    main()
