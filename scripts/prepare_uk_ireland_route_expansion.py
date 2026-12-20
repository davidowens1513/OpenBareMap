#!/usr/bin/env python3
"""Prepare ten audited long-distance trail editions in Scotland and Ireland."""

from collections import OrderedDict

import prepare_ireland_uk_trail_tranche as base
from openbaremap import ROOT
from regions import UK_IRELAND_ROUTE_EXPANSION


SNAPSHOT = '2026-12-09'
WORK = ROOT / 'work/uk-ireland-route-expansion'
ROUTE_SOURCES = WORK / 'route-sources'
CACHE = 'uk-ireland-next-trails-inputs'


def edition(label, family, source, country, reference, anchors, *, roots,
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


EDITIONS = OrderedDict((item[0], item[1]) for item in (
    ('kintyre-way', edition(
        'Kintyre Way', 5374, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/kintyre-way/',
        (('Tarbert', -5.416, 55.863), ('Carradale', -5.471, 55.590),
         ('Campbeltown', -5.607, 55.425), ('Southend', -5.650, 55.232),
         ('Machrihanish', -5.730, 55.423)), roots=(1756629,),
        coverage=(
            'The complete mapped 161 km Kintyre Way from Tarbert to '
            'Machrihanish via Carradale, Campbeltown and Southend, with 10 km '
            'of offline topographic coverage on each side.'))),
    ('arran-coastal-way', edition(
        'Arran Coastal Way', 5375, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/arran-coastal-way/',
        (('Brodick', -5.148, 55.576), ('Lochranza', -5.296, 55.705),
         ('Blackwaterfoot', -5.332, 55.590), ('Whiting Bay', -5.098, 55.493)),
        roots=(4640636,), status_note=(
            'Some coastal sections are tidal or rough underfoot. Walkers '
            'must check current official route and tide advice.'))),
    ('loch-lomond-cowal-way', edition(
        'Loch Lomond & Cowal Way', 5376, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/loch-lomond-cowal-way/',
        (('Portavadie', -5.316, 55.876), ('Tighnabruaich', -5.233, 55.906),
         ('Strachur', -5.053, 56.165), ('Arrochar', -4.746, 56.201),
         ('Inveruglas', -4.711, 56.253)), roots=(3548216,))),
    ('borders-abbeys-way', edition(
        'Borders Abbeys Way', 5377, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/borders-abbeys-way/',
        (('Kelso', -2.433, 55.598), ('Jedburgh', -2.553, 55.477),
         ('Hawick', -2.787, 55.422), ('Selkirk', -2.840, 55.547),
         ('Melrose', -2.720, 55.599)), roots=(1713853,))),
    ('romans-reivers-route', edition(
        'Romans and Reivers Route', 5378, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/romans-and-reivers-route/',
        (('Ae', -3.598, 55.148), ('Beattock', -3.445, 55.307),
         ('Eskdalemuir', -3.177, 55.264), ('Hawick', -2.787, 55.422)),
        roots=(11141946,))),
    ('barrow-way', edition(
        'Barrow Way', 5379, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/barrow-way',
        (('Robertstown', -6.817, 53.270), ('Rathangan', -6.993, 53.221),
         ('Athy', -6.987, 52.992), ('Carlow', -6.925, 52.836),
         ('St Mullins', -6.930, 52.491)), roots=(1330012,),
        summit_required=False, status_note=(
            'Canal and river works can cause temporary diversions. Walkers '
            'must consult current Sport Ireland and Waterways Ireland notices.'))),
    ('royal-canal-way', edition(
        'Royal Canal Way', 5380, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/royal-canal-way',
        (('Dublin', -6.253, 53.348), ('Maynooth', -6.593, 53.381),
         ('Mullingar', -7.338, 53.525), ('Abbeyshrule', -7.653, 53.584),
         ('Cloondara', -7.909, 53.733)), roots=(3466963,),
        summit_required=False, status_note=(
            'Waterways works can cause temporary diversions. Walkers must '
            'consult current Sport Ireland and Waterways Ireland notices.'))),
    ('sligo-way', edition(
        'Sligo Way', 5381, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/sligo-way',
        (('Lough Talt', -8.945, 54.116), ('Collooney', -8.489, 54.183),
         ('Lough Gill', -8.360, 54.247), ('Dromahair', -8.302, 54.229)),
        roots=(1686070,))),
    ('south-leinster-way', edition(
        'South Leinster Way', 5382, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/south-leinster-way',
        (('Kildavin', -6.686, 52.681), ('Borris', -6.918, 52.600),
         ('Graiguenamanagh', -6.955, 52.540), ('Inistioge', -7.063, 52.489),
         ('Mullinavat', -7.169, 52.367), ('Carrick-on-Suir', -7.413, 52.347)),
        roots=(1352495,), status_note=(
            'Sport Ireland currently records a closure between '
            'Carrick-on-Suir and Piltown. The map preserves the formally '
            'mapped route; walkers must consult current official notices.'))),
    ('blackwater-way', edition(
        'Blackwater Way', 5383, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/blackwater-way-avondhu',
        (('Clogheen', -7.735, 52.275), ('Fermoy', -8.276, 52.141),
         ('Mallow', -8.646, 52.139), ('Millstreet', -9.064, 52.059),
         ('Shrone', -9.257, 52.000)), roots=(14702739,),
        coverage=(
            'The complete mapped 168 km Blackwater Way, combining the '
            'Avondhu and Duhallow ways from Clogheen to Shrone, with 10 km of '
            'offline topographic coverage on each side.'))),
))


def main():
    if tuple(EDITIONS) != UK_IRELAND_ROUTE_EXPANSION:
        raise ValueError('Trail specifications and registry differ')
    base.SNAPSHOT = SNAPSHOT
    base.WORK = WORK
    base.ROUTE_SOURCES = ROUTE_SOURCES
    base.EDITIONS = EDITIONS
    for slug, spec in EDITIONS.items():
        base.prepare(slug, spec)
    base.register()
    print('Prepared ten UK and Ireland route editions with Garmin families 5374–5383.')


if __name__ == '__main__':
    main()
