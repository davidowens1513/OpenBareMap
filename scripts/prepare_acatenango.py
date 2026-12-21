#!/usr/bin/env python3
"""Prepare the official La Soledad–Acatenango summit trail corridor."""

import heapq
import json
from math import cos, hypot, radians
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from shapely.geometry import LineString

from openbaremap import ROOT, write
from prepare_german_pyrenees_trails import prepare
from regions import ACATENANGO_RELEASE
from stage_mountain_editions import preview_url


SLUG = ACATENANGO_RELEASE[0]
SNAPSHOT = '2026-12-20'
WORK = ROOT / 'work/acatenango'
SOURCE = WORK / 'acatenango-official-route-20261221.osm'
SOURCE_URL = (
    'https://api.openstreetmap.org/api/0.6/map?'
    'bbox=-90.90,14.48,-90.84,14.57'
)
OFFICIAL_REFERENCE = 'https://www.acatenangovolcano.gt/'
START_NODE = '6336548105'
SUMMIT_PATH_NODE = '8174022167'
ROUTE_WAYS = (
    '217998017', '327119827', '878657882', '878657883', '1485786114',
    '878657884', '1267738480', '508582396', '1267738481', '1119493958',
    '878657890', '878657888', '878657892',
)


def distance_km(first, second):
    latitude = radians(first[0] - second[0])
    longitude = radians(first[1] - second[1]) * cos(radians((first[0] + second[0]) / 2))
    return 6371.0088 * hypot(latitude, longitude)


def acquire_source():
    if SOURCE.is_file():
        return
    SOURCE.parent.mkdir(parents=True, exist_ok=True)
    request = Request(SOURCE_URL, headers={'User-Agent': 'OpenBareMap route publisher'})
    with urlopen(request, timeout=120) as response:
        SOURCE.write_bytes(response.read())


def route_geometry():
    root = ET.parse(SOURCE).getroot()
    nodes = {
        node.attrib['id']: (float(node.attrib['lat']), float(node.attrib['lon']))
        for node in root.findall('node')
    }
    graph = {}
    versions = {}
    found = set()
    for way in root.findall('way'):
        identifier = way.attrib['id']
        if identifier not in ROUTE_WAYS:
            continue
        found.add(identifier)
        versions[identifier] = int(way.attrib['version'])
        tags = {tag.attrib['k']: tag.attrib['v'] for tag in way.findall('tag')}
        if 'fuego' in ' '.join(tags.values()).lower():
            raise ValueError(f'Prohibited Fuego geometry entered official route way {identifier}')
        references = [node.attrib['ref'] for node in way.findall('nd')]
        for first, second in zip(references, references[1:]):
            length = distance_km(nodes[first], nodes[second])
            graph.setdefault(first, []).append((second, length, identifier))
            graph.setdefault(second, []).append((first, length, identifier))
    if found != set(ROUTE_WAYS):
        raise ValueError('Pinned Acatenango route ways differ from the source snapshot')
    queue = [(0.0, START_NODE)]
    best = {START_NODE: 0.0}
    previous = {}
    while queue:
        length, node = heapq.heappop(queue)
        if length != best[node]:
            continue
        if node == SUMMIT_PATH_NODE:
            break
        for target, segment, way in graph.get(node, ()):
            candidate = length + segment
            if candidate < best.get(target, float('inf')):
                best[target] = candidate
                previous[target] = (node, way)
                heapq.heappush(queue, (candidate, target))
    if SUMMIT_PATH_NODE not in best:
        raise ValueError('Pinned official route no longer connects La Soledad to Acatenango')
    steps = []
    node = SUMMIT_PATH_NODE
    while node != START_NODE:
        parent, way = previous[node]
        steps.append((parent, node, way))
        node = parent
    steps.reverse()
    used = []
    for _first, _second, way in steps:
        if not used or used[-1] != way:
            used.append(way)
    if tuple(used) != ROUTE_WAYS:
        raise ValueError(f'Official route way order changed: {used}')
    coordinates = [(nodes[first][1], nodes[first][0]) for first, _second, _way in steps]
    coordinates.append((nodes[SUMMIT_PATH_NODE][1], nodes[SUMMIT_PATH_NODE][0]))
    if not 6.8 <= best[SUMMIT_PATH_NODE] <= 7.3:
        raise ValueError(f'Unexpected official Acatenango route length: {best[SUMMIT_PATH_NODE]:.3f} km')
    return LineString(coordinates), versions


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    identity = {'familyId': 5449, 'productId': 1,
                'tileStartId': 54_490_001, 'tileEndId': 54_499_999}
    if identities.get(SLUG, identity) != identity or any(
            other != SLUG and value['familyId'] == 5449
            for other, value in identities.items()):
        raise ValueError('Acatenango Garmin family ID 5449 is already assigned')
    identities[SLUG] = identity
    write(identities_path, identities)

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    previews[SLUG] = {'id': SLUG, 'label': 'Acatenango Trail', 'url': preview_url(SLUG)}
    write(previews_path, list(previews.values()))

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    north_america = next(row['regions'] for row in groups if row['label'] == 'North America')
    if SLUG not in north_america:
        north_america.append(SLUG)
    write(groups_path, groups)


def main():
    acquire_source()
    geometry, versions = route_geometry()
    spec = {
        'label': 'Acatenango Trail', 'bundle': 'Acatenango-Trail', 'family': 5449,
        'country': 'Guatemala', 'sources': ['guatemala'],
        'base': 'https://download.geofabrik.de/central-america/guatemala/',
        'overrides': {}, 'zone': 15, 'language': 'es',
        'glyphs': ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                   'ÁÉÍÓÚÜÑáéíóúüñ'),
        'snapshot': SNAPSHOT, 'cache': 'acatenango-inputs',
        'terrain_cache': 'acatenango-inputs', 'route': 'Acatenango Trail',
        'reference': OFFICIAL_REFERENCE,
        'coverage': (
            'The official La Soledad–Acatenango summit trail, with 10 km of '
            'offline topographic coverage on each side of the mapped route. '
            'Access can change at short notice: check the Municipality of '
            'Acatenango, CONRED and INSIVUMEH and use an authorized guide. '
            'The prohibited Volcán de Fuego extension is not included.'),
        'destinations': {
            'start': ('La Soledad entrance', -90.869855, 14.538178),
            'camp': ('Acatenango camps', -90.871449, 14.495496),
            'finish': ('Acatenango summit', -90.875709, 14.500685),
        },
        'minimumRouteLengthKilometres': 6,
        'routeSourceFilename': SOURCE.name, 'routeSourceURL': SOURCE_URL,
        'routeSourceNote': (
            'The route overlay follows the fixed mapped way chain from the '
            'official La Soledad entrance to the Acatenango summit path. The '
            'Volcán de Fuego extension is deliberately excluded and no straight '
            'connector to the summit is invented.'),
    }
    prepare(SLUG, spec, (('Acatenango Trail', geometry),), versions, (SOURCE,))
    path = ROOT / 'regions' / SLUG / 'region.json'
    edition = json.loads(path.read_text())
    edition.update({
        'requireSummitFeatures': True, 'requireIndexContours': True,
        'permanentIce': True, 'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are enabled and audit-counted, including explicit zero results.'),
    })
    write(path, edition)
    register()
    print('Prepared Acatenango Trail with Garmin family 5449.')


if __name__ == '__main__':
    main()
