#!/usr/bin/env python3
"""Prepare ten UK/Ireland trails, seven Skåneleden routes and Corfu Trail."""

from collections import OrderedDict
import json

from openbaremap import ROOT, write
import prepare_ireland_uk_trail_tranche as base
from prepare_german_pyrenees_trails import prepare as prepare_route, relation_geometries
from regions import (NEXT_ROUTE_PROGRAMME, NEXT_ROUTE_PROGRAMME_UK_IRELAND,
                     SKANELEDEN, region_path)
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-20'
CACHE = 'next-route-programme-inputs'
WORK = ROOT / 'work/next-route-programme'
ROUTE_SOURCES = WORK / 'route-sources'
EUROPE = 'https://download.geofabrik.de/europe/'
LATIN = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÄÅÇÉÍÓÖØÚÜàáäåçéíóöøúüÆæŒœŠšŽžÐðÞþŁłŃńŚśŹźŻżĆć'
    '’'
)
GREEK = 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩΆΈΉΊΌΎΏαβγδεζηθικλμνξοπρσςτυφχψωάέήίόύώϊΐϋΰ'


def uk_edition(label, family, source, country, reference, anchors, *, roots,
               summit_required=True, status_note=None, coverage=None):
    spec = base.edition(
        label, family, source, country, reference, anchors, roots=roots,
        summit_required=summit_required, status_note=status_note,
    )
    spec['cache'] = CACHE
    spec['terrain_cache'] = CACHE
    if coverage:
        spec['coverage'] = coverage
    return spec


UK_IRELAND = OrderedDict((item[0], item[1]) for item in (
    ('cateran-trail', uk_edition(
        'Cateran Trail', 5407, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/cateran-trail/',
        (('Blairgowrie', -3.338, 56.592), ('Kirkmichael', -3.500, 56.721),
         ('Spittal of Glenshee', -3.455, 56.815), ('Alyth', -3.229, 56.622)),
        roots=(1756395,), status_note=(
            'The pinned OSM relation is shorter than the official 103 km scope. '
            'Its real mapped components and gaps are preserved without invented links.'))),
    ('great-trossachs-path', uk_edition(
        'Great Trossachs Path', 5408, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/great-trossachs-path/',
        (('Callander', -4.215, 56.244), ('Brig o’ Turk', -4.379, 56.221),
         ('Stronachlachar', -4.501, 56.248), ('Inversnaid', -4.684, 56.244)),
        roots=(3170152,), status_note=(
            'Walking and cycling lines differ near Inversnaid. The map retains '
            'the formally mapped relation components and does not bridge them.'))),
    ('moray-coast-trail', uk_edition(
        'Moray Coast Trail', 5409, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/moray-coast-trail/',
        (('Forres', -3.611, 57.610), ('Burghead', -3.492, 57.701),
         ('Lossiemouth', -3.286, 57.721), ('Buckie', -2.963, 57.676),
         ('Cullen', -2.818, 57.691)), roots=(1754599,),
        summit_required=False, status_note=(
            'The mapped trail is fragmented into genuine coastal components; '
            'the public GPX keeps every break as a separate segment.'))),
    ('dava-way', uk_edition(
        'Dava Way', 5410, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/dava-way/',
        (('Grantown-on-Spey', -3.610, 57.329), ('Dava', -3.654, 57.464),
         ('Forres', -3.611, 57.610)), roots=(1754624,),
        summit_required=False)),
    ('forth-clyde-union-canal-towpath', uk_edition(
        'Forth & Clyde / Union Canal Towpath', 5411, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/forth-clydeunion-canal-towpath/',
        (('Bowling', -4.493, 55.931), ('Glasgow', -4.251, 55.865),
         ('Falkirk Wheel', -3.841, 56.000), ('Linlithgow', -3.603, 55.976),
         ('Edinburgh', -3.210, 55.942)), roots=(1756398,),
        summit_required=False, status_note=(
            'Canal works and towpath closures can cause temporary diversions. '
            'Users must consult current Scottish Canals notices.'))),
    ('grand-canal-way', uk_edition(
        'Grand Canal Way', 5412, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/grand-canal-way',
        (('Lucan Bridge', -6.455, 53.331), ('Sallins', -6.665, 53.249),
         ('Tullamore', -7.489, 53.275), ('Shannon Harbour', -7.964, 53.220)),
        roots=(1330089,), summit_required=False, status_note=(
            'Sport Ireland records possible waymarking issues. Canal works may '
            'also cause temporary diversions; current notices remain authoritative.'))),
    ('east-munster-way', uk_edition(
        'East Munster Way', 5413, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/east-munster-way',
        (('Carrick-on-Suir', -7.407, 52.346), ('Clonmel', -7.704, 52.355),
         ('Clogheen', -7.994, 52.276)), roots=(2177435,), status_note=(
            'Private-land access and vegetation conditions can change. Users '
            'must follow current Sport Ireland advice and waymarking.'))),
    ('sli-gaeltacht-mhuscrai', uk_edition(
        'Slí Gaeltacht Mhúscraí', 5414, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/sli-gaeltacht-mhuscrai',
        (('Kealkill', -9.379, 51.749), ('Gougane Barra', -9.314, 51.837),
         ('Ballingeary', -9.231, 51.851), ('Millstreet', -9.066, 52.059)),
        roots=(10520310,), status_note=(
            'The official page contains conflicting historic length text. The '
            'map pins the current OSM relation and official 71.3 km termini.'))),
    ('miners-way-historical-trail', uk_edition(
        'Miners’ Way & Historical Trail', 5415,
        'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/miners-way-historical-trail-sli-an-mhianadora-conair-stairiuil',
        (('Arigna', -8.111, 54.076), ('Keadue', -8.147, 54.050),
         ('Boyle', -8.299, 53.973), ('Castlebaldwin', -8.337, 54.080),
         ('Drumkeeran', -8.152, 54.168)), roots=(2885025,), status_note=(
            'This is a branched figure-of-eight network. Every mapped component '
            'is retained as a separate GPX segment and no shortcut is invented.'))),
    ('lough-derg-way', uk_edition(
        'Lough Derg Way', 5416, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/lough-derg-way',
        (('Limerick', -8.625, 52.665), ('Clonlara', -8.552, 52.724),
         ('Killaloe', -8.443, 52.806), ('Dromineer', -8.277, 52.925)),
        roots=(14358339,), summit_required=False, status_note=(
            'Sport Ireland currently warns of a possible closure on the UL '
            'campus and road hazards farther north. Check current notices.'))),
))


SKANE_ROOTS = (23828, 415700, 68019, 408995, 399333, 11583146, 18194568)
SKANE_LABELS = (
    'Skåneleden 1/7 Kust till kust', 'Skåneleden 2/7 Nord till syd',
    'Skåneleden 3/7 Ås till ås', 'Skåneleden 4/7 Österlen',
    'Skåneleden 5/7 Öresund', 'Skåneleden 6/7 Vattenriket',
    'Skåneleden 7/7 Sydkust',
)
SKANE_REFERENCES = (
    'https://www.skaneleden.se/delled/sl1-kust-till-kust',
    'https://www.skaneleden.se/delled/sl2-nord-till-syd',
    'https://www.skaneleden.se/delled/sl3-as-till-as',
    'https://www.skaneleden.se/delled/sl4-osterlen',
    'https://www.skaneleden.se/delled/sl5-oresund',
    'https://www.skaneleden.se/delled/sl6-vattenriket',
    'https://www.skaneleden.se/delled/sl7-sydkust',
)


def international_spec(slug, label, family, source, country, reference, zone,
                       language, coverage, glyphs=LATIN):
    return {
        'label': label, 'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': family, 'country': country, 'sources': (source,),
        'route': label.split(' ', 2)[-1] if source == 'sweden' else label,
        'zone': zone, 'base': EUROPE, 'overrides': {}, 'language': language,
        'glyphs': glyphs, 'coverage': coverage, 'reference': reference,
        'snapshot': SNAPSHOT, 'cache': CACHE, 'terrain_cache': CACHE,
    }


INTERNATIONAL = OrderedDict()
for index, (slug, root, label, reference) in enumerate(zip(
        SKANELEDEN, SKANE_ROOTS, SKANE_LABELS, SKANE_REFERENCES, strict=True)):
    INTERNATIONAL[slug] = {
        'root': root,
        'spec': international_spec(
            slug, label, 5417 + index, 'sweden', 'Sweden',
            reference, 33, 'sv',
            f'The complete mapped {label}, with 10 km of offline topographic '
            'coverage on each side of every formally mapped line.'),
        'summit': False,
    }
INTERNATIONAL['corfu-trail'] = {
    'root': 1659988,
    'spec': international_spec(
        'corfu-trail', 'Corfu Trail', 5424, 'greece', 'Greece',
        'https://www.corfutrail.gr/route', 34, 'el',
        'The complete mapped Corfu Trail from the southern end of Corfu to '
        'Agios Spyridon in the north, with a 10 km offline topographic corridor.',
        glyphs=LATIN + GREEK),
    'summit': True,
}


def finish_profile(slug, summit):
    path = region_path(slug, 'region.json')
    profile = json.loads(path.read_text())
    profile.update({
        'requireSummitFeatures': summit,
        'requireIndexContours': summit,
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are enabled and audit-counted, including explicit zero results.'),
    })
    if not summit and 'mountain' not in profile['optionalBasemapLayers']:
        profile['optionalBasemapLayers'].append('mountain')
    write(path, profile)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    by_label = {row['label']: row['regions'] for row in groups}
    for offset, slug in enumerate(NEXT_ROUTE_PROGRAMME):
        family = 5407 + offset
        identity = {'familyId': family, 'productId': 1,
                    'tileStartId': family * 10_000 + 1,
                    'tileEndId': family * 10_000 + 9_999}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family
                for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is in use')
        identities[slug] = identity
        metadata = json.loads(region_path(slug, 'region.json').read_text())
        previews[slug] = {'id': slug, 'label': metadata['name'], 'url': preview_url(slug)}
        group = ('Ireland & British Isles' if slug in NEXT_ROUTE_PROGRAMME_UK_IRELAND
                 else 'Western Europe' if slug in SKANELEDEN else 'Eastern Europe')
        if slug not in by_label[group]:
            by_label[group].append(slug)
    write(identities_path, identities)
    write(previews_path, list(previews.values()))
    write(groups_path, groups)


def main():
    if tuple(UK_IRELAND) != NEXT_ROUTE_PROGRAMME_UK_IRELAND:
        raise ValueError('UK and Ireland specifications differ from the registry')
    if tuple(INTERNATIONAL) != (*SKANELEDEN, 'corfu-trail'):
        raise ValueError('International specifications differ from the registry')
    base.SNAPSHOT = SNAPSHOT
    base.ROUTE_SOURCES = ROUTE_SOURCES
    for slug, spec in UK_IRELAND.items():
        base.prepare(slug, spec)
    for slug, item in INTERNATIONAL.items():
        source = ROUTE_SOURCES / f'{item["root"]}.osm'
        geometry, versions = relation_geometries(
            (source,), ((item['root'], None),))[item['root']]
        prepare_route(slug, item['spec'], ((item['spec']['route'], geometry),),
                      versions, (source,))
        finish_profile(slug, item['summit'])
    register()
    print('Prepared 18 route editions with Garmin families 5407–5424.')


if __name__ == '__main__':
    main()
