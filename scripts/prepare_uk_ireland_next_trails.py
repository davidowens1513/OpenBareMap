#!/usr/bin/env python3
"""Prepare eight further long-distance trail editions in Britain and Ireland."""

from collections import OrderedDict

import prepare_ireland_uk_trail_tranche as base
from openbaremap import ROOT
from regions import UK_IRELAND_NEXT_TRAILS


SNAPSHOT = '2026-12-09'
WORK = ROOT / 'work/uk-ireland-next-trails'
ROUTE_SOURCES = WORK / 'route-sources'
CACHE = 'uk-ireland-next-trails-inputs'


def edition(label, family, source, country, reference, anchors, *, roots=(),
            trail_id=None, summit_required=True, status_note=None,
            coverage=None, sources=None, base_url=None, overrides=None):
    spec = base.edition(
        label, family, source, country, reference, anchors, roots=roots,
        trail_id=trail_id, summit_required=summit_required,
        status_note=status_note,
    )
    spec['cache'] = CACHE
    spec['terrain_cache'] = CACHE
    if coverage:
        spec['coverage'] = coverage
    if sources:
        spec['sources'] = tuple(sources)
    if base_url:
        spec['base'] = base_url
    if overrides:
        spec['overrides'] = overrides
    return spec


EDITIONS = OrderedDict((item[0], item[1]) for item in (
    ('yorkshire-wolds-way', edition(
        'Yorkshire Wolds Way', 5293, 'england', 'England',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/yorkshire-wolds-way-national-trail',
        (('Hessle', -0.438, 53.724), ('Thixendale', -0.714, 54.040),
         ('Filey Brigg', -0.267, 54.215)), roots=(78028,))),
    ('pennine-bridleway', edition(
        'Pennine Bridleway', 5294, 'england', 'England',
        'https://www.nationaltrail.co.uk/en_GB/trails/pennine-bridleway/',
        (('Middleton Top', -1.588, 53.098),
         ('Mary Towneley Loop', -2.104, 53.683),
         ('Settle Loop', -2.277, 54.068),
         ('Ravenstonedale', -2.428, 54.433)),
        roots=(50288, 241091, 2177151),
        coverage=(
            'The complete formally mapped 205 mi / 330 km Pennine Bridleway '
            'National Trail, including the Mary Towneley and Settle loops, '
            'with 10 km of offline topographic coverage on each side. The '
            'trail is designed for walkers, cyclists and horse riders.'),
        status_note=(
            'The Pennine Bridleway is a multi-use National Trail for walkers, '
            'cyclists and horse riders; it is not presented as walking-only.'))),
    ('john-muir-way', edition(
        'John Muir Way', 5295, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/john-muir-way/',
        (('Helensburgh', -4.734, 56.003), ('Falkirk', -3.783, 56.001),
         ('Edinburgh', -3.188, 55.953), ('Dunbar', -2.514, 56.001)),
        roots=(49215,),
        coverage=(
            'The complete 215 km John Muir Way walking route from Helensburgh '
            'to Dunbar, with 10 km of offline topographic coverage on each '
            'side of the formally mapped line.'))),
    ('fife-coastal-path', edition(
        'Fife Coastal Path', 5296, 'scotland', 'Scotland',
        'https://www.fife.gov.uk/environment/harbours-and-coast/fife-coastal-path',
        (('Kincardine', -3.720, 56.069),
         ('North Queensferry', -3.395, 56.009),
         ('St Andrews', -2.796, 56.339), ('Newburgh', -3.236, 56.351)),
        roots=(10841122,), status_note=(
            'Coastal conditions, tides and temporary diversions can affect '
            'the route. Walkers must consult current official notices.'))),
    ('rob-roy-way', edition(
        'Rob Roy Way', 5297, 'scotland', 'Scotland',
        'https://www.robroyway.com/',
        (('Drymen', -4.452, 56.065), ('Callander', -4.214, 56.244),
         ('Aberfeldy', -3.866, 56.621), ('Pitlochry', -3.734, 56.704)),
        roots=(189465,), coverage=(
            'The complete Rob Roy Way from Drymen to Pitlochry, including its '
            'formally mapped wilderness alternative, with 10 km of offline '
            'topographic coverage on each side of every route line.'))),
    ('st-cuthberts-way', edition(
        'St Cuthbert’s Way', 5298, 'england', 'England & Scotland',
        'https://www.scotlandsgreattrails.com/trail/st-cuthberts-way/',
        (('Melrose', -2.720, 55.599), ('Kirk Yetholm', -2.274, 55.546),
         ('Lindisfarne', -1.800, 55.672)), roots=(4515009,),
        sources=('england', 'scotland'),
        base_url='https://download.geofabrik.de/europe/united-kingdom/',
        overrides={
            'england': 'https://download.geofabrik.de/europe/united-kingdom/england/',
            'scotland': 'https://download.geofabrik.de/europe/united-kingdom/scotland/',
        },
        status_note=(
            'The Lindisfarne finish crosses a tidal causeway and Pilgrims’ '
            'Path. Walkers must check the official safe crossing times.'))),
    ('mourne-way', edition(
        'Mourne Way', 5299, 'ireland-and-northern-ireland',
        'Northern Ireland',
        'https://outmoreni.com/trail/mourne-way/',
        (('Newcastle', -5.890, 54.210), ('Spelga Pass', -6.075, 54.181),
         ('Rostrevor', -6.201, 54.101)), roots=(917588,),
        status_note=(
            'Parts of the open mountainside are not waymarked. Walkers must '
            'carry appropriate navigation and consult current official advice.'))),
    ('national-famine-way', edition(
        'National Famine Way', 5300, 'ireland-and-northern-ireland',
        'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/national-famine-way',
        (('Strokestown', -8.098, 53.776), ('Cloondara', -7.909, 53.733),
         ('Mullingar', -7.338, 53.525), ('Dublin Docklands', -6.250, 53.348)),
        trail_id=1400, summit_required=False,
        status_note=(
            'Waterways works can cause temporary diversions. Walkers must '
            'consult current Waterways Ireland and official trail notices.'))),
))


def main():
    if tuple(EDITIONS) != UK_IRELAND_NEXT_TRAILS:
        raise ValueError('Trail specifications and registry differ')
    base.SNAPSHOT = SNAPSHOT
    base.WORK = WORK
    base.ROUTE_SOURCES = ROUTE_SOURCES
    base.EDITIONS = EDITIONS
    for slug, spec in EDITIONS.items():
        base.prepare(slug, spec)
    base.register()
    print('Prepared eight UK and Ireland trail editions with Garmin families 5293–5300.')


if __name__ == '__main__':
    main()
