"""Measure checked trail relations against the Nordic and Atlantic map footprints."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from pyproj import Geod
from shapely import Point, box, union_all
from shapely.geometry import mapping

from openbaremap import ROOT, write
from prepare_western_europe_walking import route_lines
from regions import profile, region_path


ROUTES = {
    'central-kungsleden': ('Kungsleden', tuple(range(18864487, 18864499)), (180, 260)),
    'southern-kungsleden': ('Kungsleden', (18709391, 18709392, 18709393, 18709394, 18707918, 18707919), (65, 95)),
    'sarek-padjelanta': ('Padjelantaleden', (19111628, 19111627, 6261464, 6261463, 19111626, 19111625,
                                             19059738, 9523460), (115, 170)),
    'oulanka-karhunkierros': ('Karhunkierros', (1633747,), (73, 90)),
    'greenland-arctic-circle-trail': ('Arctic Circle Trail', (8350961,), (145, 180)),
}
GREENLAND_ALTERNATIVES = frozenset({
    1482316144, 1552793773,  # Parallel ATV route.
    1526383736, 1482316138,  # Itinneq ford.
    594179046, 1552700046, 375500759, 1552700045, 594179041,  # Old Itinneq bridge.
    1481732278, 1481732281, 1481732280,  # Amitsorsuaq canoe crossing and its spurs.
    594179040,  # Unconnected track spur.
})
GEOD = Geod(ellps='WGS84')


def audit(region):
    if region not in ROUTES:
        return
    name, ids, (minimum, maximum) = ROUTES[region]
    lock = json.loads(region_path(region, 'sources.lock.json').read_text())
    source = ROOT / lock['osm']['path']
    exclude_roles = ('alternative', 'approach') if region in {
        'oulanka-karhunkierros', 'greenland-arctic-circle-trail',
    } else ()
    greenland = region == 'greenland-arctic-circle-trail'
    sections = route_lines(source, ids, exclude_roles=exclude_roles,
                           exclude_ways=GREENLAND_ALTERNATIVES if greenland else ())
    footprint = box(*profile(region)['bounds'])
    for relation, line in sections.items():
        if line.is_empty or not footprint.covers(line):
            raise ValueError(f'{region}: incomplete or out-of-bounds route relation {relation}')
    trail = union_all(list(sections.values()))
    if greenland and trail.distance(Point(-52.3263, 66.9915)) > .0003:
        raise ValueError(f'{region}: audited route must include the new Itinneq bridge')
    length = GEOD.geometry_length(trail) / 1000
    if not minimum <= length <= maximum:
        raise ValueError(f'{region}: unexpected mapped route length ({length:.1f} km)')
    if region == 'oulanka-karhunkierros':
        loop = route_lines(source, (1632296,))[1632296]
        loop_length = GEOD.geometry_length(loop) / 1000
        if not footprint.covers(loop) or not 9 <= loop_length <= 13:
            raise ValueError(f'{region}: missing or incomplete Pieni Karhunkierros geometry')
    review = {
        'type': 'FeatureCollection',
        'features': [
            {'type': 'Feature', 'geometry': mapping(line),
             'properties': {'name': name, 'osmRelation': relation, 'attribution': '© OpenStreetMap contributors'}}
            for relation, line in sections.items()
        ],
    }
    target = region_path(region, 'reviewed-trail.geojson')
    with TemporaryDirectory(prefix='.trail-', dir=target.parent) as folder:
        temporary = Path(folder) / target.name
        write(temporary, review)
        temporary.replace(target)
    print(f'{region}: {length:.1f} km of {name} geometry fits the map footprint', flush=True)
