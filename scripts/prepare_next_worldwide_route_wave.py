#!/usr/bin/env python3
"""Prepare five route products and three paired regional maps."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import re

from pyproj import Transformer
from shapely import Point, box, line_merge, transform, union_all
from shapely.geometry import LineString, MultiLineString, mapping, shape
from shapely.ops import nearest_points, substring

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import (BENTON_MACKAYE_TRAIL, MOUNTAINS_TO_SEA_TRAIL,
                     NEXT_WORLDWIDE_REGIONAL_MAPS,
                     NEXT_WORLDWIDE_ROUTE_WAVE)
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-20'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/next-worldwide-route-wave'
ROUTE_SOURCES = WORK / 'route-sources'
BOUNDARY_SOURCES = WORK / 'boundary-sources'
MST_SOURCE = ROUTE_SOURCES / 'mountains-to-sea-current-route.geojson'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
MST_ATTRIBUTION = 'Friends of the Mountains-to-Sea Trail'
VALHALLA_ATTRIBUTION = 'OpenStreetMap contributors, ODbL; routed with Valhalla'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÃÄÅÆÇÈÉÊËÍÎÏÑÓÔÕÖØÚÛÜÝàáâãäåæçèéêëíîïñóôõöøúûüýÿ’–')

SOUTH_COAST_ROOT = 2712082
TRAVESSIA_ROOT = 17580573
FISH_RIVER_ROOT = 9517875
BENTON_ROOT = 1675439
SOUTH_COAST_APPROACHES = (
    ((-43.422, 146.157), (-43.4952394, 146.2143815)),
    ((-43.5825701, 146.8931877), (-43.570163, 146.920152)),
)

SOUTH_COAST_REFERENCE = (
    'https://parks.tas.gov.au/explore-our-parks/southwest-national-park/'
    'south-coast-track')
TRAVESSIA_REFERENCE = (
    'https://www.gov.br/icmbio/pt-br/assuntos/unidade-de-conservacao/'
    'unidades-de-biomas/mata-atlantica/lista-de-ucs/'
    'parna-da-serra-dos-orgaos/guia-do-visitante/guia-do-visitante-1/'
    'o-que-fazer/travessia-petropolis-teresopolis')
FISH_RIVER_REFERENCE = 'https://www.nwr.com.na/activities/'
BENTON_REFERENCE = 'https://bmta.org/discover-the-trail/'
MST_REFERENCE = 'https://mountainstoseatrail.org/the-trail/map/'
MST_SERVICE = (
    'https://services8.arcgis.com/nphyV0o1nFkPip69/arcgis/rest/services/'
    'Interactive_Map_WFL1/FeatureServer/6')

SOUTH_COAST_DISCLOSURE = (
    'This remote Grade 4 route has unbridged river crossings, including a boat '
    'crossing, and typically takes 6–8 days. Check Tasmania Parks and Wildlife '
    'Service conditions, pass requirements and current safety advice.')
TRAVESSIA_DISCLOSURE = (
    'Both mountain shelters are currently closed; Abrigo do Açu has a structural '
    'risk and no staff or support. Check ICMBio access rules and current notices '
    'before entering the national park.')
FISH_RIVER_DISCLOSURE = (
    'The hiking season, booking rules, group minimum, fitness certificate and '
    'river conditions are controlled by Namibia Wildlife Resorts and MEFT. '
    'Confirm that the trail is open before travel; there are very limited exits.')
BENTON_DISCLOSURE = (
    'This is a remote backcountry route. Great Smoky Mountains National Park '
    'requires permits and advance reservations for backcountry camping; current '
    'BMTA and land-manager closures and conditions take precedence.')
MST_DISCLOSURE = (
    'The highlighted line is the official current hiking route, including road '
    'walks and long-term temporary links. Access spurs, short-term detours, '
    'alternates and the Neuse River paddle route are excluded. Check live trail '
    'updates because the route changes as new trail opens.')


def edition(slug, label, route, family, source, country, group, reference,
            start, finish, geometry, *, relation_ids=(), disclosure=None,
            summits=True):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'sourceProfile': source, 'country': country, 'group': group,
        'reference': reference, 'start': start, 'finish': finish,
        'geometry': geometry, 'relationIds': tuple(relation_ids),
        'disclosure': disclosure, 'summits': summits,
    }


ROUTE_EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition(
        'south-coast-track', 'South Coast Track', 'South Coast Track', 5474,
        'tasmania', 'Australia', 'Oceania', SOUTH_COAST_REFERENCE,
        ('Melaleuca', 146.157, -43.422),
        ('Cockle Creek', 146.920152, -43.570163),
        ('relation', SOUTH_COAST_ROOT), relation_ids=(SOUTH_COAST_ROOT,),
        disclosure=SOUTH_COAST_DISCLOSURE),
    edition(
        'travessia-petropolis-teresopolis',
        'Travessia Petrópolis–Teresópolis',
        'Travessia Petrópolis–Teresópolis', 5475, 'brazil-sudeste', 'Brazil',
        'South America', TRAVESSIA_REFERENCE,
        ('Petrópolis', -43.092, -22.455),
        ('Teresópolis', -42.991, -22.458),
        ('relation', TRAVESSIA_ROOT), relation_ids=(TRAVESSIA_ROOT,),
        disclosure=TRAVESSIA_DISCLOSURE),
    edition(
        'fish-river-canyon-trail', 'Fish River Canyon Trail',
        'Fish River Canyon Trail', 5476, 'namibia', 'Namibia',
        'Asia & Africa', FISH_RIVER_REFERENCE,
        ('Hobas trailhead', 17.700, -27.622), ('Ai-Ais', 17.717, -27.918),
        ('relation', FISH_RIVER_ROOT), relation_ids=(FISH_RIVER_ROOT,),
        disclosure=FISH_RIVER_DISCLOSURE, summits=False),
    edition(
        BENTON_MACKAYE_TRAIL[0],
        'Benton MacKaye Trail 1/2 Springer Mountain–Tellico River',
        'Benton MacKaye Trail', 5477, 'benton', 'United States',
        'North America', BENTON_REFERENCE,
        ('Springer Mountain', -84.193879, 34.626769),
        ('Tellico River', -84.121383, 35.265833),
        ('benton', 1), relation_ids=(BENTON_ROOT,),
        disclosure=BENTON_DISCLOSURE),
    edition(
        BENTON_MACKAYE_TRAIL[1],
        'Benton MacKaye Trail 2/2 Tellico River–Big Creek',
        'Benton MacKaye Trail', 5478, 'benton', 'United States',
        'North America', BENTON_REFERENCE,
        ('Tellico River', -84.121383, 35.265833),
        ('Big Creek', -83.105833, 35.759500),
        ('benton', 2), relation_ids=(BENTON_ROOT,),
        disclosure=BENTON_DISCLOSURE),
    edition(
        MOUNTAINS_TO_SEA_TRAIL[0],
        'Mountains-to-Sea Trail 1/6 Kuwohi–Black Mountain',
        'Mountains-to-Sea Trail', 5479, 'north-carolina', 'United States',
        'North America', MST_REFERENCE,
        ('Kuwohi', -83.498379, 35.562864),
        ('Black Mountain Campground', -82.221192, 35.752303),
        ('mst', 1, 2, 3), disclosure=MST_DISCLOSURE),
    edition(
        MOUNTAINS_TO_SEA_TRAIL[1],
        'Mountains-to-Sea Trail 2/6 Black Mountain–Pilot Mountain',
        'Mountains-to-Sea Trail', 5480, 'north-carolina', 'United States',
        'North America', MST_REFERENCE,
        ('Black Mountain Campground', -82.221192, 35.752303),
        ('Pilot Mountain State Park', -80.537965, 36.289616),
        ('mst', 4, 5, 6), disclosure=MST_DISCLOSURE),
    edition(
        MOUNTAINS_TO_SEA_TRAIL[2],
        'Mountains-to-Sea Trail 3/6 Pilot Mountain–Eno River',
        'Mountains-to-Sea Trail', 5481, 'north-carolina', 'United States',
        'North America', MST_REFERENCE,
        ('Pilot Mountain State Park', -80.537965, 36.289616),
        ('Eno River State Park', -79.017218, 36.074930),
        ('mst', 7, 8, 9), disclosure=MST_DISCLOSURE),
    edition(
        MOUNTAINS_TO_SEA_TRAIL[3],
        'Mountains-to-Sea Trail 4/6 Eno River–Suggs Mill Pond',
        'Mountains-to-Sea Trail', 5482, 'north-carolina', 'United States',
        'North America', MST_REFERENCE,
        ('Eno River State Park', -79.017218, 36.074930),
        ('Suggs Mill Pond', -78.684055, 34.839655),
        ('mst', 10, 11, 12), disclosure=MST_DISCLOSURE, summits=False),
    edition(
        MOUNTAINS_TO_SEA_TRAIL[4],
        'Mountains-to-Sea Trail 5/6 Suggs Mill Pond–Stella',
        'Mountains-to-Sea Trail', 5483, 'north-carolina', 'United States',
        'North America', MST_REFERENCE,
        ('Suggs Mill Pond', -78.684055, 34.839655),
        ('Stella', -77.150507, 34.774328),
        ('mst', 13, 14, 15), disclosure=MST_DISCLOSURE, summits=False),
    edition(
        MOUNTAINS_TO_SEA_TRAIL[5],
        'Mountains-to-Sea Trail 6/6 Stella–Jockey’s Ridge',
        'Mountains-to-Sea Trail', 5484, 'north-carolina', 'United States',
        'North America', MST_REFERENCE,
        ('Stella', -77.150507, 34.774328),
        ('Jockey’s Ridge State Park', -75.668, 35.964),
        ('mst', 16, 17, 18), disclosure=MST_DISCLOSURE, summits=False),
))


REGIONAL_EDITIONS = OrderedDict((row[0], row[1]) for row in (
    ('southwest-tasmania', {
        'label': 'Southwest Tasmania', 'family': 5485, 'country': 'Australia',
        'group': 'Oceania', 'sourceProfile': 'tasmania', 'relation': 6187193,
        'bufferKm': 6, 'reference':
            'https://parks.tas.gov.au/explore-our-parks/southwest-national-park',
        'coverage': ('Southwest National Park and its principal wilderness '
                     'walking country, including the complete South Coast '
                     'Track, Lake Pedder, Mount Anne and Federation Peak. '
                     'Remote tracks, unbridged rivers and rapidly changing '
                     'weather make current Tasmania Parks and Wildlife '
                     'Service advice essential.'),
        'destinations': {
            'melaleuca': ('Melaleuca', 146.157, -43.422),
            'lake-pedder': ('Lake Pedder', 146.134, -42.935),
            'mount-anne': ('Mount Anne', 146.424, -42.943),
            'federation-peak': ('Federation Peak', 146.587, -43.252),
            'cockle-creek': ('Cockle Creek', 146.967, -43.580),
        },
    }),
    ('serra-dos-orgaos', {
        'label': 'Serra dos Órgãos National Park', 'family': 5486,
        'country': 'Brazil', 'group': 'South America',
        'sourceProfile': 'brazil-sudeste', 'relation': 14001723, 'bufferKm': 6,
        'reference': ('https://www.gov.br/icmbio/pt-br/assuntos/'
                      'unidade-de-conservacao/unidades-de-biomas/'
                      'mata-atlantica/lista-de-ucs/parna-da-serra-dos-orgaos'),
        'coverage': ('Serra dos Órgãos National Park, including the '
                     'Petrópolis–Teresópolis traverse, Pedra do Sino, Açu, '
                     'Dedo de Deus and the principal park approaches. ICMBio '
                     'currently reports both high mountain shelters closed, '
                     'with a structural risk at Abrigo do Açu.'),
        'destinations': {
            'petropolis': ('Petrópolis', -43.178, -22.505),
            'acu': ('Açu', -43.104, -22.462),
            'pedra-do-sino': ('Pedra do Sino', -43.039, -22.462),
            'dedo-de-deus': ('Dedo de Deus', -43.016, -22.450),
            'teresopolis': ('Teresópolis', -42.965, -22.416),
        },
    }),
    ('el-cocuy-national-park', {
        'label': 'El Cocuy National Park', 'family': 5487,
        'country': 'Colombia', 'group': 'South America',
        'sourceProfile': 'colombia', 'relation': 912564, 'bufferKm': 8,
        'reference': ('https://www.parquesnacionales.gov.co/nuestros-parques/'
                      'pnn-el-cocuy/'),
        'coverage': ('El Cocuy National Park and its authorised western '
                     'high-mountain access routes, including Ritacuba, Laguna '
                     'Grande de la Sierra and Púlpito del Diablo. Capacity, '
                     'registration and insurance rules apply; glacier entry, '
                     'camping inside the protected area and a complete circuit '
                     'of the range are prohibited.'),
        'destinations': {
            'el-cocuy': ('El Cocuy', -72.444, 6.407),
            'guican': ('Güicán', -72.412, 6.465),
            'ritacuba-blanco': ('Ritacuba Blanco', -72.297, 6.495),
            'laguna-grande': ('Laguna Grande de la Sierra', -72.305, 6.401),
            'pulpito-del-diablo': ('Púlpito del Diablo', -72.326, 6.357),
        },
        'requiredIce': ['glacier'],
    }),
))

EDITIONS = OrderedDict((*ROUTE_EDITIONS.items(), *REGIONAL_EDITIONS.items()))


SOURCE_PROFILES = {
    'tasmania': {
        'sources': ('tasmania',),
        'base': 'https://download.geofabrik.de/australia-oceania/australia/tasmania/',
        'overrides': {}, 'language': 'en'},
    'brazil-sudeste': {
        'sources': ('sudeste',),
        'base': 'https://download.geofabrik.de/south-america/brazil/',
        'overrides': {'sudeste':
                      'https://download.geofabrik.de/south-america/brazil/sudeste/'},
        'language': 'pt'},
    'namibia': {
        'sources': ('namibia',),
        'base': 'https://download.geofabrik.de/africa/namibia/',
        'overrides': {}, 'language': 'en'},
    'benton': {
        'sources': ('georgia', 'tennessee', 'north-carolina'),
        'base': 'https://download.geofabrik.de/north-america/us/',
        'overrides': {state: f'https://download.geofabrik.de/north-america/us/{state}/'
                      for state in ('georgia', 'tennessee', 'north-carolina')},
        'language': 'en'},
    'north-carolina': {
        'sources': ('north-carolina',),
        'base': 'https://download.geofabrik.de/north-america/us/north-carolina/',
        'overrides': {}, 'language': 'en'},
    'colombia': {
        'sources': ('colombia',),
        'base': 'https://download.geofabrik.de/south-america/colombia/',
        'overrides': {}, 'language': 'es'},
}


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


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
        coordinates.append((longitude / 10 ** precision,
                            latitude / 10 ** precision))
    return coordinates


def south_coast_geometry(geometry, versions, sources):
    lines = [geometry]
    for index in range(1, len(SOUTH_COAST_APPROACHES) + 1):
        source_path = ROUTE_SOURCES / f'south-coast-track-approach-{index}.json'
        response = json.loads(source_path.read_text())
        lines.extend(LineString(decode_polyline(leg['shape']))
                     for leg in response['trip']['legs'])
        sources.append({
            'url': 'https://valhalla1.openstreetmap.de/route',
            'path': str(source_path.relative_to(ROOT)),
            'sha256': digest(source_path), 'bytes': source_path.stat().st_size,
            'attribution': VALHALLA_ATTRIBUTION,
            'purpose': 'Complete mapped access between the named terminus and route relation',
        })
    return lineal(union_all(lines)), versions, sources


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    south = geometry.centroid.y < 0
    return zone, f'EPSG:{32700 + zone if south else 32600 + zone}'


def relation_source(root):
    source_path = ROUTE_SOURCES / f'{root}.osm'
    resolved = relation_geometries((source_path,), ((root, None),))
    geometry, versions = resolved[root]
    source = [{
        'url': f'https://api.openstreetmap.org/api/0.6/relation/{root}/full',
        'path': str(source_path.relative_to(ROOT)),
        'sha256': digest(source_path), 'bytes': source_path.stat().st_size,
        'attribution': OSM_ATTRIBUTION, 'selectedRelationIds': [root],
    }]
    return lineal(geometry), versions, source


def benton_geometries(geometry):
    lines = sorted(
        geometry.geoms if geometry.geom_type == 'MultiLineString' else [geometry],
        key=lambda item: item.length, reverse=True)
    if len(lines) < 2:
        raise ValueError('Benton MacKaye relation did not retain its Fontana join')
    primary = lines[0]
    zone, crs = metric_crs(primary)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(primary, project, interleaved=False)
    split_point = nearest_points(metric, Point(*project(-84.121383, 35.265833)))[0]
    distance = metric.project(split_point)
    south = substring(metric, 0, distance)
    north = substring(metric, distance, metric.length)
    north_parts = [north, *(transform(part, project, interleaved=False)
                             for part in lines[1:])]
    return (transform(south, unproject, interleaved=False),
            transform(line_merge(union_all(north_parts)), unproject,
                      interleaved=False))


def mst_geometry(segments):
    data = json.loads(MST_SOURCE.read_text())
    wanted = {f'{segment:02d}' for segment in segments}
    statuses = {
        'Current Route - Road', 'Current Route - Trail',
        'Long-term Temporary Route - Road',
        'Long-term Temporary Route - Trail',
    }
    features = [feature for feature in data['features']
                if feature['properties'].get('Segment') in wanted
                and re.fullmatch(r'\d{2}', feature['properties']['Segment'])
                and feature['properties'].get('status') in statuses]
    if not features:
        raise ValueError(f'No official MST geometry for segments {segments}')
    geometry = lineal(union_all([shape(feature['geometry']) for feature in features]))
    source = [{
        'url': MST_SERVICE + '/query',
        'path': str(MST_SOURCE.relative_to(ROOT)),
        'sha256': digest(MST_SOURCE), 'bytes': MST_SOURCE.stat().st_size,
        'attribution': MST_ATTRIBUTION,
        'selectedSegments': sorted(wanted),
        'selectedStatuses': sorted(statuses),
    }]
    return geometry, {}, source


def geometry_for(spec, relation_cache):
    kind, *arguments = spec['geometry']
    if kind == 'mst':
        return mst_geometry(arguments)
    if kind == 'benton':
        geometry, versions, sources = relation_cache[BENTON_ROOT]
        return benton_geometries(geometry)[arguments[0] - 1], versions, sources
    root = arguments[0]
    geometry, versions, sources = relation_cache[root]
    if root == SOUTH_COAST_ROOT:
        return south_coast_geometry(geometry, versions, list(sources))
    return geometry, versions, sources


def snap(geometry, row, crs):
    name, longitude, latitude = row
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False)
    point = nearest_points(metric, Point(*project(longitude, latitude)))[0]
    geographic = transform(point, unproject, interleaved=False)
    return name, geographic.x, geographic.y


def prepare_route(slug, spec, geometry, versions, route_sources):
    zone, crs = metric_crs(geometry)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False).simplify(
        5, preserve_topology=True)
    if metric.length < 20_000:
        raise ValueError(f'{slug}: route is implausibly short')
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    display = transform(metric, unproject, interleaved=False)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection(spec['route'], display))
    write(directory / 'coverage.geojson', feature_collection(
        '10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection',
                                                'features': []})
    attribution = (MST_ATTRIBUTION if spec['geometry'][0] == 'mst'
                   else VALHALLA_ATTRIBUTION if slug == 'south-coast-track'
                   else OSM_ATTRIBUTION)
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
        'note': ('Pinned route geometry is checked against the linked route '
                 'authority. Mapped gaps are preserved; no straight connectors '
                 'are invented.'),
    })
    start = snap(display, spec['start'], crs)
    finish = snap(display, spec['finish'], crs)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'],
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']),
        'base': source['base'], 'overrides': source['overrides'],
        'cache': 'next-worldwide-route-wave-inputs',
        'terrain_cache': 'next-worldwide-route-wave-inputs',
        'language': source['language'], 'glyphs': GLYPHS,
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic '
                     f'coverage on each side of every mapped line. '
                     f'{spec["disclosure"]}'),
        'destinations': {'start': start, 'finish': finish}, 'inspection': [],
        'ice': True,
        'ice_note': ('Glacier and permanent-snow polygons in the locked '
                     'OpenStreetMap source are included and audit-counted.'),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    centre = display.representative_point()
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
        'overviewLandAnchors': {'route centre': [centre.x, centre.y]},
        'destinations': {**profile['destinations'],
                         'island': [centre.x, centre.y, 8]},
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


def boundary_geometry(slug, relation):
    source_path = BOUNDARY_SOURCES / f'{slug}.json'
    rows = json.loads(source_path.read_text())
    if (len(rows) != 1 or rows[0].get('osm_type') != 'relation'
            or rows[0].get('osm_id') != relation):
        raise ValueError(f'{slug}: unexpected boundary response')
    geometry = shape(rows[0]['geojson'])
    if geometry.geom_type not in {'Polygon', 'MultiPolygon'}:
        raise ValueError(f'{slug}: boundary is not polygonal')
    return geometry, source_path


def prepare_area(slug, spec):
    focus, source_path = boundary_geometry(slug, spec['relation'])
    zone, crs = metric_crs(focus)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    focus_metric = transform(focus, project, interleaved=False)
    coverage_metric = focus_metric.buffer(spec['bufferKm'] * 1000, quad_segs=16)
    for _key, (_name, lon, lat) in spec['destinations'].items():
        point = Point(*project(lon, lat))
        if not coverage_metric.covers(point):
            coverage_metric = union_all([coverage_metric, point.buffer(6000)])
    coverage = transform(coverage_metric, unproject, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    files = {
        'park-boundary.geojson': feature_collection(spec['label'], focus),
        'coverage.geojson': feature_collection('Map coverage limit', coverage),
        'coverage-mask.geojson': feature_collection(
            'Outside map coverage', box(-180, -85, 180, 85).difference(coverage)),
    }
    for name, content in files.items():
        write(directory / name, content)
    write(directory / 'boundary-source.json', {
        'source': ('https://nominatim.openstreetmap.org/lookup?osm_ids='
                   f'R{spec["relation"]}&format=jsonv2&polygon_geojson=1'),
        'sourceKind': 'osm-protected-area-relation',
        'relationId': spec['relation'], 'sourceSHA256': digest(source_path),
        'attribution': OSM_ATTRIBUTION, 'reference': spec['reference'],
        'note': 'Protected-area relation geometry retrieved through Nominatim.',
        'bufferMetres': spec['bufferKm'] * 1000, 'bufferCRS': crs,
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'coverageSquareKilometres': round(coverage_metric.area / 1e6, 1),
        'outputs': {name: digest(directory / name) for name in files},
    })
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'],
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(coverage.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']),
        'base': source['base'], 'overrides': source['overrides'],
        'cache': 'next-worldwide-route-wave-inputs',
        'terrain_cache': 'next-worldwide-route-wave-inputs',
        'language': source['language'], 'glyphs': GLYPHS,
        'coverage': spec['coverage'], 'destinations': spec['destinations'],
        'inspection': [], 'ice': True,
        'required_ice': spec.get('requiredIce', []),
        'ice_note': ('Glacier and permanent-snow polygons in the locked '
                     'OpenStreetMap source are included and audit-counted.'),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = coverage_metric.bounds
    centre = coverage.representative_point()
    profile.update({
        'country': spec['country'], 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'coverageBoundary': True,
        'coverageBoundaryLabel': 'Map coverage limit',
        'boundaryAttribution': OSM_ATTRIBUTION,
        'garminUseSourceOutline': True, 'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True, 'requireSummitFeatures': True,
        'requireIndexContours': True,
        'overviewLandAnchors': {'map centre': [centre.x, centre.y]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000,
                       ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000,
                       ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': [
            'water_name', 'station', 'railway', 'ferry', 'cycling_route',
            'island_name', 'boundary', 'hiking_route', 'natural_line'],
    })
    write(profile_path, profile)
    print(f'{spec["label"]}: {coverage_metric.area / 1e6:,.0f} km²', flush=True)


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
        previews[slug] = {'id': slug, 'label': spec['label'],
                          'url': preview_url(slug)}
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
    if tuple(EDITIONS) != NEXT_WORLDWIDE_ROUTE_WAVE:
        raise ValueError('Next worldwide wave specifications and registry differ')
    relation_cache = {root: relation_source(root) for root in (
        SOUTH_COAST_ROOT, TRAVESSIA_ROOT, FISH_RIVER_ROOT, BENTON_ROOT)}
    for slug, spec in ROUTE_EDITIONS.items():
        geometry, versions, sources = geometry_for(spec, relation_cache)
        prepare_route(slug, spec, geometry, versions, sources)
    for slug, spec in REGIONAL_EDITIONS.items():
        prepare_area(slug, spec)
    register()
    print('Prepared fourteen maps with Garmin families 5474–5487.')


if __name__ == '__main__':
    main()
