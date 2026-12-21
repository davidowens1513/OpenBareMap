#!/usr/bin/env python3
"""Prepare Sunshine Coast, Chilkoot, Jirisan and Camino del Mayab maps."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, MultiLineString, mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import WORLDWIDE_ROUTE_WAVE
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-20'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/worldwide-route-wave'
ROUTE_SOURCES = WORK / 'route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
VALHALLA_ATTRIBUTION = 'OpenStreetMap contributors, ODbL; routed with Valhalla'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÃÄÅÆÇÈÉÊËÍÎÏÑÓÔÕÖØÚÛÜÝàáâãäåæçèéêëíîïñóôõöøúûüýÿ’–')

SUNSHINE_ROOT = 7406716
CHILKOOT_ROOT = 1225005
JIRISAN_ROOT = 15691517
JIRISAN_SECTIONS = (
    15691452, 15688948, 15635711, 15635389, 15635510, 15635509,
    15635568, 15635698, 15635697, 15635696, 15663108, 15664473,
    15662694, 15688970, 15635353, 15664838, 15664903, 15688853,
    15662861, 15663109, 15689317,
)
JIRISAN_NORTH_EAST = JIRISAN_SECTIONS[:10]
JIRISAN_SOUTH_WEST = JIRISAN_SECTIONS[10:]

SUNSHINE_REFERENCE = 'https://sunshinecoasttrail.com/'
CHILKOOT_REFERENCE = 'https://www.nps.gov/klgo/planyourvisit/planning-your-hike.htm'
JIRISAN_REFERENCE = (
    'https://www.korea.net/K-InfoHub/SubMainDetail/view?articleId=4011'
    '&headwordCd=47&headwordGroupCd=22&pageIndex=1')
CAMINO_REFERENCE = 'https://caminodelmayab.com/'

# The Camino operator publishes the termini and community sequence but no
# reusable official GPX. These two groups (Valhalla permits at most ten
# locations) pin an OSM pedestrian representation through that sequence.
CAMINO_POINTS = (
    (20.7876840, -89.5899071),  # Dzoyaxché
    (20.7887480, -89.6202060),  # Yaxnic
    (20.7507080, -89.6533680),  # Tzacalá
    (20.7207760, -89.6872740),  # Pebá
    (20.7455725, -89.7226344),  # Yaxcopoil
    (20.6683090, -89.7541734),  # San Antonio Mulix
    (20.6474031, -89.7166919),  # Ochil
    (20.6477580, -89.6800670),  # Abalá
    (20.5777063, -89.6025136),  # Yunkú
    (20.6230990, -89.6026450),  # Mucuyché
    (20.6949082, -89.5944180),  # Uayalceh de Peón
    (20.7131830, -89.4981020),  # Lepán
    (20.6252459, -89.5020078),  # Xcanchacán
    (20.6292414, -89.4603666),  # Mayapán archaeological zone
)
CAMINO_GROUPS = (CAMINO_POINTS[:8], CAMINO_POINTS[7:])
CAMINO_DISCLOSURE = (
    'The highlighted line is a pinned OSM pedestrian representation through '
    'the official Dzoyaxché–Mayapán community sequence, not an official '
    'Camino del Mayab GPX. Guided access, waymarking and land access can change.')
CHILKOOT_DISCLOSURE = (
    'The map covers the complete historic route, but the international border '
    'on the trail is closed: hikers must remain on one side and turn around at '
    'Chilkoot Pass. Current permits and official safety guidance are essential.')


def edition(slug, label, route, family, source, country, group, reference,
            start, finish, geometry, *, relation_ids=(), summits=True,
            disclosure=None):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'sourceProfile': source, 'country': country, 'group': group,
        'reference': reference, 'start': start, 'finish': finish,
        'geometry': geometry, 'relationIds': tuple(relation_ids),
        'summits': summits, 'disclosure': disclosure,
    }


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition(
        'sunshine-coast-trail', 'Sunshine Coast Trail',
        'Sunshine Coast Trail', 5469, 'british-columbia', 'Canada',
        'North America', SUNSHINE_REFERENCE,
        ('Sarah Point', -124.8372, 50.0589),
        ('Saltery Bay', -124.1914, 49.8205),
        ('relation', SUNSHINE_ROOT), relation_ids=(SUNSHINE_ROOT,)),
    edition(
        'chilkoot-trail', 'Chilkoot Trail', 'Chilkoot Trail', 5470,
        'chilkoot', 'United States / Canada', 'North America',
        CHILKOOT_REFERENCE, ('Dyea', -135.346648, 59.511895),
        ('Bennett', -134.996114, 59.845092), ('relation', CHILKOOT_ROOT),
        relation_ids=(CHILKOOT_ROOT,), disclosure=CHILKOOT_DISCLOSURE),
    edition(
        'jirisan-dulle-gil-1-jucheon-hadongho',
        'Jirisan Dulle-gil 1/2 Jucheon–Hadongho', 'Jirisan Dulle-gil',
        5471, 'south-korea', 'South Korea', 'Asia & Africa',
        JIRISAN_REFERENCE, ('Jucheon', 127.43937, 35.36915),
        ('Hadongho', 127.80278, 35.14497),
        ('relations', *JIRISAN_NORTH_EAST),
        relation_ids=JIRISAN_NORTH_EAST),
    edition(
        'jirisan-dulle-gil-2-hadongho-jucheon',
        'Jirisan Dulle-gil 2/2 Hadongho–Jucheon', 'Jirisan Dulle-gil',
        5472, 'south-korea', 'South Korea', 'Asia & Africa',
        JIRISAN_REFERENCE, ('Hadongho', 127.80278, 35.14497),
        ('Jucheon', 127.43937, 35.36915),
        ('relations', *JIRISAN_SOUTH_WEST),
        relation_ids=JIRISAN_SOUTH_WEST),
    edition(
        'camino-del-mayab', 'Camino del Mayab', 'Camino del Mayab', 5473,
        'mexico', 'Mexico', 'North America', CAMINO_REFERENCE,
        ('Dzoyaxché', -89.5899071, 20.7876840),
        ('Mayapán', -89.4603666, 20.6292414), ('valhalla',),
        summits=False, disclosure=CAMINO_DISCLOSURE),
))


SOURCE_PROFILES = {
    'british-columbia': {
        'sources': ('british-columbia',),
        'base': 'https://download.geofabrik.de/north-america/canada/',
        'overrides': {'british-columbia':
                      'https://download.geofabrik.de/north-america/canada/british-columbia/'},
        'language': 'en',
    },
    'chilkoot': {
        'sources': ('alaska', 'british-columbia'),
        'base': 'https://download.geofabrik.de/north-america/',
        'overrides': {
            'alaska': 'https://download.geofabrik.de/north-america/us/alaska/',
            'british-columbia':
                'https://download.geofabrik.de/north-america/canada/british-columbia/',
        },
        'language': 'en',
    },
    'south-korea': {
        'sources': ('south-korea',),
        'base': 'https://download.geofabrik.de/asia/',
        'overrides': {'south-korea': 'https://download.geofabrik.de/asia/south-korea/'},
        'language': 'en',
    },
    'mexico': {
        'sources': ('mexico',),
        'base': 'https://download.geofabrik.de/north-america/',
        'overrides': {'mexico': 'https://download.geofabrik.de/north-america/mexico/'},
        'language': 'es',
    },
}


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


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


def lineal(geometry):
    if geometry.is_empty:
        return MultiLineString()
    if geometry.geom_type in {'LineString', 'MultiLineString'}:
        return geometry
    lines = []
    for part in geometry.geoms:
        selected = lineal(part)
        if selected.geom_type == 'LineString':
            lines.append(selected)
        elif selected.geom_type == 'MultiLineString':
            lines.extend(selected.geoms)
    return line_merge(union_all(lines)) if lines else MultiLineString()


def valhalla_geometry():
    lines, records = [], []
    for index in range(1, len(CAMINO_GROUPS) + 1):
        path = ROUTE_SOURCES / f'camino-del-mayab-{index}.json'
        response = json.loads(path.read_text())
        lines.extend(LineString(decode_polyline(leg['shape']))
                     for leg in response['trip']['legs'])
        records.append({
            'url': 'https://valhalla1.openstreetmap.de/route',
            'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
            'bytes': path.stat().st_size, 'attribution': VALHALLA_ATTRIBUTION,
        })
    return line_merge(union_all(lines)), {}, records


def relation_source(root, relation_ids):
    path = ROUTE_SOURCES / f'{root}.osm'
    identifiers = tuple(dict.fromkeys((root, *relation_ids)))
    resolved = relation_geometries(
        (path,), tuple((identifier, None) for identifier in identifiers))
    return path, resolved


def geometry_for(spec, relation_cache):
    kind, *arguments = spec['geometry']
    if kind == 'valhalla':
        return valhalla_geometry()
    if spec['route'] == 'Sunshine Coast Trail':
        root = SUNSHINE_ROOT
    elif spec['route'] == 'Chilkoot Trail':
        root = CHILKOOT_ROOT
    else:
        root = JIRISAN_ROOT
    path, resolved = relation_cache[root]
    if kind == 'relation':
        geometry = resolved[arguments[0]][0]
    elif kind == 'relations':
        geometry = line_merge(union_all(
            [resolved[identifier][0] for identifier in arguments]))
    else:
        raise ValueError(f'Unsupported geometry selector: {kind}')
    versions = {
        key: value for identifier in spec['relationIds']
        for key, value in resolved[identifier][1].items()
    }
    source = [{
        'url': f'https://api.openstreetmap.org/api/0.6/relation/{root}/full',
        'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
        'bytes': path.stat().st_size, 'attribution': OSM_ATTRIBUTION,
        'selectedRelationIds': list(spec['relationIds']),
    }]
    return lineal(geometry), versions, source


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    return zone, f'EPSG:{32600 + zone}'


def snap(geometry, row, crs):
    name, longitude, latitude = row
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False)
    point = nearest_points(metric, Point(*forward(longitude, latitude)))[0]
    geographic = transform(point, reverse, interleaved=False)
    return name, geographic.x, geographic.y


def prepare(slug, spec, geometry, versions, route_sources):
    zone, crs = metric_crs(geometry)
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False).simplify(
        5, preserve_topology=True)
    if metric.length < 20_000:
        raise ValueError(f'{slug}: route is implausibly short')
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    display = transform(metric, reverse, interleaved=False)
    corridor = transform(corridor_metric, reverse, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection(spec['route'], display))
    write(directory / 'coverage.geojson', feature_collection(
        '10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    attribution = VALHALLA_ATTRIBUTION if spec['geometry'][0] == 'valhalla' else OSM_ATTRIBUTION
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'sectionRelations': list(spec['relationIds']),
        'routeRelations': versions, 'routeSources': route_sources,
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope, status and termini'},
        'attribution': attribution, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'disclosure': spec['disclosure'],
        'note': ('Pinned open route geometry is checked against the linked route '
                 'authority. Mapped gaps and formal alternatives are preserved; '
                 'no straight connectors are invented.'),
    })

    start = snap(display, spec['start'], crs)
    finish = snap(display, spec['finish'], crs)
    parts = display.geoms if display.geom_type == 'MultiLineString' else [display]
    middle = line_interpolate_point(max(parts, key=lambda item: item.length),
                                    0.5, normalized=True)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    disclosure = f' {spec["disclosure"]}' if spec['disclosure'] else ''
    prepare_profile(slug, {
        'label': spec['label'],
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']), 'base': source['base'],
        'overrides': source['overrides'], 'cache': 'worldwide-route-wave-inputs',
        'terrain_cache': 'worldwide-route-wave-inputs',
        'language': source['language'], 'glyphs': GLYPHS,
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic '
                     f'coverage on each side of every mapped line.{disclosure}'),
        'destinations': {'start': start, 'finish': finish}, 'inspection': [],
        'ice': True,
        'required_ice': ['glacier'] if slug == 'chilkoot-trail' else [],
        'ice_note': ('Glacier and permanent-snow polygons in the locked '
                     'OpenStreetMap source are included and audit-counted.'),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    profile.update({
        'country': spec['country'], 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES, 'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': spec['route'],
        'boundaryAttribution': attribution, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': spec['summits'],
        'requireIndexContours': spec['summits'],
        'routeDisclosure': spec['disclosure'],
        'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'], 'island': [middle.x, middle.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000,
                       ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000,
                       ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': [
            'water_name', 'station', 'railway', 'ferry', 'cycling_route',
            'island_name', 'boundary', 'hiking_route', 'natural_line',
            *([] if spec['summits'] else ['mountain'])],
    })
    write(profile_path, profile)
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
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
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
    if tuple(EDITIONS) != WORLDWIDE_ROUTE_WAVE:
        raise ValueError('Worldwide route specifications and registry differ')
    relation_cache = {
        SUNSHINE_ROOT: relation_source(SUNSHINE_ROOT, (SUNSHINE_ROOT,)),
        CHILKOOT_ROOT: relation_source(CHILKOOT_ROOT, (CHILKOOT_ROOT,)),
        JIRISAN_ROOT: relation_source(JIRISAN_ROOT, JIRISAN_SECTIONS),
    }
    for slug, spec in EDITIONS.items():
        geometry, versions, sources = geometry_for(spec, relation_cache)
        prepare(slug, spec, geometry, versions, sources)
    register()
    print('Prepared five maps with Garmin families 5469–5473.')


if __name__ == '__main__':
    main()
