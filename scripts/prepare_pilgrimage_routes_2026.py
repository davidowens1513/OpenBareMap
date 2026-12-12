#!/usr/bin/env python3
"""Prepare seven worldwide pilgrimage-route editions."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, MultiLineString, mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import PILGRIMAGE_ROUTES_2026
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-11'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/pilgrimage-routes-2026'
ROUTE_SOURCES = WORK / 'route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
VALHALLA_ATTRIBUTION = 'OpenStreetMap contributors, ODbL; routed with Valhalla'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÃÄÅÆÇÈÉÊËÍÎÏÑÓÔÕÖØÚÛÜÝàáâãäåæçèéêëíîïñóôõöøúûüýÿ'
    'ĄĆĘŁŃÓŚŹŻąćęłńóśźż’')


def edition(slug, label, route, family, source, country, group, reference,
            start, finish, *, relation=None, valhalla=(), disclosure=None,
            glyphs=GLYPHS):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'sourceProfile': source, 'country': country, 'group': group,
        'reference': reference, 'start': start, 'finish': finish,
        'relation': relation, 'valhalla': valhalla, 'disclosure': disclosure,
        'glyphs': glyphs,
    }


CAMINHO_POINTS = (
    (-21.9464285, -46.7192121), (-22.0574676, -46.5602774),
    (-22.2664678, -46.3641142), (-22.3168866, -46.3279182),
    (-22.2741670, -46.1652780), (-22.3706152, -46.0964763),
    (-22.4638686, -46.0182101), (-22.5513890, -45.9211110),
    (-22.5541683, -45.7800024), (-22.5925935, -45.6132648),
    (-22.7382990, -45.5903769), (-22.9364000, -45.4622602),
    (-22.8057839, -45.1908926), (-22.8515520, -45.2340924),
)
ARBAEEN_POINTS = ((32.0305, 44.3158), (32.10, 44.36), (32.25, 44.39),
                   (32.38, 44.31), (32.50, 44.18), (32.616, 44.032))
SRI_PADA_POINTS = (
    ((6.826, 80.475), (6.8096, 80.4997)),
    ((6.772, 80.452), (6.8096, 80.4997)),
    ((6.804, 80.408), (6.8096, 80.4997)),
)


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition(
        'caminho-da-fe', 'Caminho da Fé · Main Route', 'Caminho da Fé', 5367,
        'brazil', 'Brazil', 'South America',
        'https://caminhodafe.com.br/ptbr/mapa-do-caminho/',
        ('Águas da Prata', -46.7192121, -21.9464285),
        ('Aparecida', -45.2340924, -22.8515520),
        valhalla=tuple((a, b) for a, b in zip(CAMINHO_POINTS, CAMINHO_POINTS[1:])),
        disclosure=('This edition covers the canonical Águas da Prata–Aparecida '
                    'main branch. The highlighted line is an OSM-routed '
                    'representation through the official sequence of route '
                    'communities, not an official association GPX.')),
    edition(
        'arbaeen-walk', 'Arba’een Walk · Najaf–Karbala', 'Arba’een Walk', 5368,
        'iraq', 'Iraq', 'Asia & Africa',
        'https://www.najaf2karbala.com/',
        ('Imam Ali Shrine, Najaf', 44.3158, 32.0305),
        ('Imam Husayn Shrine, Karbala', 44.032, 32.616),
        valhalla=(ARBAEEN_POINTS,),
        disclosure=('This is the established Najaf–Karbala pilgrimage corridor. '
                    'Arba’een is a managed mass event: security controls, '
                    'pedestrian roads and access arrangements can change each '
                    'year. Confirm current official instructions before travel.')),
    edition(
        'mount-kailash-outer-kora', 'Mount Kailash Outer Kora',
        'Mount Kailash Outer Kora', 5369, 'tibet', 'China', 'Asia & Africa',
        'https://travel.state.gov/en/international-travel/planning/safety-tips/kora-pilgrimage-to-mount-kailash.html',
        ('Darchen', 81.303, 30.981), ('Darchen', 81.303, 30.981),
        disclosure=('The map covers the mapped outer kora only. Tibet travel '
                    'permits, authorised arrangements, altitude preparation and '
                    'current local access rules are required; the inner kora is '
                    'not included.')),
    edition(
        'vaishno-devi', 'Vaishno Devi Pilgrimage', 'Vaishno Devi', 5370,
        'india', 'India', 'Asia & Africa', 'https://maavaishnodevi.org/faq',
        ('Katra', 74.935, 32.991), ('Vaishno Devi Bhawan', 74.949, 33.031),
        relation=15803851,
        disclosure=('The highlighted line follows the mapped pilgrimage route. '
                    'Yatra registration and current Shrine Board access and '
                    'weather instructions remain essential.')),
    edition(
        'sri-pada-adams-peak', 'Sri Pada / Adam’s Peak Pilgrim Routes',
        'Sri Pada / Adam’s Peak', 5371, 'sri-lanka', 'Sri Lanka',
        'Asia & Africa',
        'https://documents.gov.lk/view/extra-gazettes/2024/12/2414-32_E.pdf#page=2',
        ('Nallathanniya', 80.475, 6.826), ('Sri Pada', 80.4997, 6.8096),
        valhalla=SRI_PADA_POINTS,
        disclosure=('The map includes the three government-recognised main '
                    'approaches: Hatton–Nallathanniya, Palabaddala and '
                    'Kuruwita–Erathna. Seasonal controls and sanctuary rules '
                    'must be checked locally.')),
    edition(
        'tochar-phadraig-croagh-patrick',
        'Tóchar Phádraig & Croagh Patrick', 'Tóchar Phádraig', 5372,
        'ireland', 'Ireland', 'Ireland & British Isles',
        'https://www.pilgrimpath.ie/pilgrim-passport/tochar-phadraig-pilgrim-passport/',
        ('Ballintubber Abbey', -9.281, 53.757),
        ('Croagh Patrick, Murrisk', -9.639, 53.779), relation=1969406,
        disclosure=('The highlighted route is the registered Tóchar Phádraig '
                    'pilgrim path from Ballintubber Abbey to Murrisk, with '
                    'Croagh Patrick mountain coverage. Registration, private '
                    'land conditions and group-safety rules may apply.')),
    edition(
        'warsaw-jasna-gora-pilgrimage',
        'Warsaw–Jasna Góra Pilgrimage', 'Warsaw Way of St James', 5373,
        'poland', 'Poland', 'Eastern Europe',
        'https://camino-europe.eu/en/eu/polen-en-US/jakobswege-en-US/warszawska-droga-sw-jakuba-warszawa-czestochowa/warszawska-droga-sw-jakuba-swieta-anna-czestochowa',
        ('Warsaw', 21.012, 52.230), ('Jasna Góra, Częstochowa', 19.097, 50.813),
        relation=15711552,
        disclosure=('This edition follows the permanently mapped Warsaw Way of '
                    'St James to Częstochowa. It does not represent every '
                    'annually organised Jasna Góra pilgrimage: event '
                    'alignments, road controls and access arrangements vary.')),
))


SOURCE_PROFILES = {
    'brazil': {'sources': ('sudeste',),
               'base': 'https://download.geofabrik.de/south-america/brazil/', 'language': 'pt'},
    'iraq': {'sources': ('iraq',), 'base': 'https://download.geofabrik.de/asia/', 'language': 'en'},
    'tibet': {'sources': ('tibet',), 'base': 'https://download.geofabrik.de/asia/china/', 'language': 'en'},
    'india': {'sources': ('northern-zone',), 'base': 'https://download.geofabrik.de/asia/india/', 'language': 'en'},
    'sri-lanka': {'sources': ('sri-lanka',), 'base': 'https://download.geofabrik.de/asia/', 'language': 'en'},
    'ireland': {'sources': ('ireland-and-northern-ireland',), 'base': 'https://download.geofabrik.de/europe/', 'language': 'en'},
    'poland': {'sources': ('poland',), 'base': 'https://download.geofabrik.de/europe/', 'language': 'pl'},
}


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry)}]}


def decode_polyline(value, precision=6):
    coordinates, index, latitude, longitude = [], 0, 0, 0
    while index < len(value):
        shifts = []
        for _axis in range(2):
            result = shift = 0
            while True:
                byte = ord(value[index]) - 63
                index += 1
                result |= (byte & 0x1f) << shift
                shift += 5
                if byte < 0x20:
                    break
            shifts.append(~(result >> 1) if result & 1 else result >> 1)
        latitude += shifts[0]
        longitude += shifts[1]
        coordinates.append((longitude / 10 ** precision, latitude / 10 ** precision))
    return coordinates


def valhalla_geometry(slug, groups):
    lines, records = [], []
    for index, _group in enumerate(groups, 1):
        path = ROUTE_SOURCES / f'{slug}-{index}.json'
        response = json.loads(path.read_text())
        for leg in response['trip']['legs']:
            lines.append(LineString(decode_polyline(leg['shape'])))
        records.append({
            'url': 'https://valhalla1.openstreetmap.de/route',
            'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
            'bytes': path.stat().st_size, 'attribution': VALHALLA_ATTRIBUTION,
        })
    return line_merge(union_all(lines)), {}, records


def relation_geometry(spec):
    path = ROUTE_SOURCES / f'{spec["relation"]}.osm'
    geometry, versions = relation_geometries(
        (path,), ((spec['relation'], None),))[spec['relation']]
    return geometry, versions, [{
        'url': f'https://api.openstreetmap.org/api/0.6/relation/{spec["relation"]}/full',
        'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
        'bytes': path.stat().st_size, 'attribution': OSM_ATTRIBUTION}]


def kailash_geometry():
    path = ROUTE_SOURCES / 'mount-kailash-outer-kora.osm'
    document = ET.parse(path).getroot()
    nodes = {int(node.attrib['id']): (float(node.attrib['lon']), float(node.attrib['lat']))
             for node in document.findall('node')}
    lines, way_ids = [], []
    for way in document.findall('way'):
        tags = {tag.attrib['k']: tag.attrib['v'] for tag in way.findall('tag')}
        if tags.get('name') == '冈仁波齐转山':
            lines.append(LineString(nodes[int(nd.attrib['ref'])]
                                    for nd in way.findall('nd')))
            way_ids.append(int(way.attrib['id']))
    if not lines:
        raise ValueError('Mount Kailash source contains no named outer-kora ways')
    return line_merge(union_all(lines)), {}, [{
        'url': 'https://api.openstreetmap.org/api/0.6/map?bbox=81.22,30.95,81.39,31.12',
        'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
        'bytes': path.stat().st_size, 'attribution': OSM_ATTRIBUTION,
        'selectedWayIds': way_ids}]


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    return zone, f'EPSG:{32700 + zone if geometry.centroid.y < 0 else 32600 + zone}'


def snap(geometry, row, crs):
    name, lon, lat = row
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    point = nearest_points(transform(geometry, forward, interleaved=False),
                           Point(*forward(lon, lat)))[0]
    result = transform(point, reverse, interleaved=False)
    return name, result.x, result.y


def prepare(slug, spec):
    if slug == 'mount-kailash-outer-kora':
        geometry, versions, sources = kailash_geometry()
    elif spec['relation']:
        geometry, versions, sources = relation_geometry(spec)
    else:
        geometry, versions, sources = valhalla_geometry(slug, spec['valhalla'])
    zone, crs = metric_crs(geometry)
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False).simplify(
        5, preserve_topology=True)
    if metric.length < 10_000:
        raise ValueError(f'{slug}: route is implausibly short')
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    display = transform(metric, reverse, interleaved=False)
    corridor = transform(corridor_metric, reverse, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection(spec['route'], display))
    write(directory / 'coverage.geojson', feature_collection('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    attribution = VALHALLA_ATTRIBUTION if spec['valhalla'] else OSM_ATTRIBUTION
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'routeRelations': versions, 'routeSources': sources,
        'reference': {'url': spec['reference'], 'purpose': 'Route scope, status and access'},
        'attribution': attribution, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'disclosure': spec['disclosure'],
        'note': ('The highlighted line uses pinned open route geometry. No '
                 'straight connectors are invented across gaps.'),
    })
    start, finish = snap(display, spec['start'], crs), snap(display, spec['finish'], crs)
    parts = display.geoms if hasattr(display, 'geoms') else [display]
    middle = line_interpolate_point(max(parts, key=lambda line: line.length),
                                    0.5, normalized=True)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'],
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']), 'base': source['base'],
        'cache': 'pilgrimage-routes-2026-inputs',
        'terrain_cache': 'pilgrimage-routes-2026-inputs',
        'language': source['language'], 'glyphs': spec['glyphs'],
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic '
                     f'coverage around every mapped route line. {spec["disclosure"]}'),
        'destinations': {'start': start, 'finish': finish}, 'inspection': [],
        'ice': True,
        'required_ice': ['glacier'] if slug == 'mount-kailash-outer-kora' else [],
        'ice_note': ('Glacier and permanent-snow polygons in the '
                                  'locked OpenStreetMap source are included and audit-counted.'),
    })
    path = directory / 'region.json'
    profile = json.loads(path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    profile.update({
        'country': spec['country'], 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES, 'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': spec['route'],
        'boundaryAttribution': attribution, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': True,
        'requireIndexContours': slug != 'arbaeen-walk',
        'routeDisclosure': spec['disclosure'],
        'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'], 'island': [middle.x, middle.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'projectedCRS': crs, 'gridCRS': crs,
        'gridName': f'WGS 84 / UTM zone {zone}{"S" if crs.startswith("EPSG:327") else "N"}',
        'gridExtent': [floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry',
                                  'cycling_route', 'island_name', 'boundary',
                                  'hiking_route', 'natural_line'],
    })
    write(path, profile)
    print(f'{spec["label"]}: {metric.length / 1000:,.1f} km', flush=True)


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
            raise ValueError(f'{slug}: Garmin family ID {family} is in use')
        identities[slug] = identity
    write(identities_path, identities)
    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug, spec in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    write(previews_path, list(previews.values()))
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    by_label = {group['label']: group for group in groups}
    for slug, spec in EDITIONS.items():
        target = by_label[spec['group']]['regions']
        if slug not in target:
            target.append(slug)
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != PILGRIMAGE_ROUTES_2026:
        raise ValueError('Pilgrimage specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    register()
    print('Prepared seven pilgrimage editions with Garmin families 5367–5373.')


if __name__ == '__main__':
    main()
