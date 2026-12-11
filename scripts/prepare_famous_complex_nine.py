#!/usr/bin/env python3
"""Prepare nine E5, Turkish and Peruvian long-distance trail editions."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import FAMOUS_COMPLEX_NINE
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-10'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/famous-complicated-trails'
ROUTE_SOURCES = WORK / 'route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÄÅÆÇÈÉÊËÍÎÏÓÔÖØÚÛÜÝàáâäåæçèéêëíîïóôöøúûüýÿ'
    'ÇĞİÖŞÜçğıöşüČĐŠŽčđšžðþÐÞ’')

EUROPE = 'https://download.geofabrik.de/europe/'
ASIA = 'https://download.geofabrik.de/asia/'
SOUTH_AMERICA = 'https://download.geofabrik.de/south-america/'

SOURCE_PROFILES = {
    'e5': {
        'sources': ('bayern', 'austria', 'nord-est'), 'base': EUROPE,
        'overrides': {
            'bayern': EUROPE + 'germany/',
            'nord-est': EUROPE + 'italy/'},
        'language': 'en'},
    'turkey': {
        'sources': ('turkey',), 'base': EUROPE + 'turkey/', 'language': 'tr'},
    'peru': {
        'sources': ('peru',), 'base': SOUTH_AMERICA, 'language': 'es'},
}

E5 = 'https://www.tirolwest.at/en/tours/weitwanderweg-e5.html'
ST_PAUL = 'https://cultureroutesinturkey.com/st-paul-trail/'
CARIAN = 'https://www.cariantrail.com/guidebook/'
PERU = 'https://www.peru.travel/en/masperu/trekking-routes-in-cusco'


def edition(slug, label, route, family, roots, relations, source, country,
            group, start, finish, reference, clip=None):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'roots': tuple(roots), 'relations': tuple(relations),
        'sourceProfile': source, 'country': country, 'group': group,
        'start': start, 'finish': finish, 'reference': reference, 'clip': clip,
    }


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition(
        'e5-alpine-crossing-oberstdorf-meran',
        'E5 Alpine Crossing Oberstdorf–Meran', 'E5 Alpine Crossing', 5330,
        (300393,), (300392, 14073053, 934999), 'e5',
        'Germany, Austria & Italy', 'European Alps',
        ('Oberstdorf', 10.279, 47.409), ('Meran', 11.159, 46.671), E5,
        (10.24, 46.62, 11.31, 47.44)),
    edition(
        'st-paul-trail-1-antalya-sutculer',
        'St Paul Trail 1/2 Antalya–Sütçüler', 'St Paul Trail', 5331,
        (569620,), (569620,), 'turkey', 'Türkiye', 'Asia & Africa',
        ('Perge / Aspendos approaches', 30.852, 36.962),
        ('Sütçüler region', 30.990, 37.650), ST_PAUL,
        (30.60, 36.85, 31.35, 37.65)),
    edition(
        'st-paul-trail-2-sutculer-yalvac',
        'St Paul Trail 2/2 Sütçüler–Yalvaç', 'St Paul Trail', 5332,
        (569620,), (569620,), 'turkey', 'Türkiye', 'Asia & Africa',
        ('Sütçüler region', 30.990, 37.650), ('Yalvaç', 31.178, 38.297), ST_PAUL,
        (30.60, 37.65, 31.35, 38.45)),
    edition(
        'carian-trail-1-bozburun-datca',
        'Carian Trail 1/3 Bozburun–Datça', 'Carian Trail', 5333,
        (7235931,), (19834307, 19836740), 'turkey', 'Türkiye', 'Asia & Africa',
        ('Bozburun Peninsula', 28.020, 36.690),
        ('Datça Peninsula', 27.450, 36.720), CARIAN),
    edition(
        'carian-trail-2-dalyan-gokova',
        'Carian Trail 2/3 Dalyan–Gökova', 'Carian Trail', 5334,
        (7235931,), (19853027, 19859498), 'turkey', 'Türkiye', 'Asia & Africa',
        ('Dalyan', 28.630, 36.830), ('Gökova Gulf', 28.100, 37.050), CARIAN),
    edition(
        'carian-trail-3-inner-caria-mugla',
        'Carian Trail 3/3 Inner Caria–Muğla', 'Carian Trail', 5335,
        (7235931,), (18008064, 19840150), 'turkey', 'Türkiye', 'Asia & Africa',
        ('Inner Caria', 27.700, 37.400), ('Muğla', 28.360, 37.210), CARIAN),
    edition(
        'salkantay-trek', 'Salkantay Trek', 'Salkantay Trek', 5336,
        (2376237,), (2376237,), 'peru', 'Peru', 'South America',
        ('Mollepata / Soraypampa', -72.625, -13.500),
        ('Machu Picchu', -72.545, -13.165), PERU),
    edition(
        'choquequirao-trek', 'Choquequirao Trek', 'Choquequirao Trek', 5337,
        (2072730, 16221089), (2072730, 16221089), 'peru', 'Peru',
        'South America', ('Cachora', -72.815, -13.512),
        ('Machu Picchu continuation', -72.545, -13.165), PERU),
    edition(
        'ausangate-circuit', 'Ausangate Circuit', 'Ausangate Circuit', 5338,
        (3475867,), (3475867,), 'peru', 'Peru', 'South America',
        ('Tinqui', -71.228, -13.690), ('Tinqui circuit', -71.228, -13.690), PERU),
))


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    return zone, f'EPSG:{32700 + zone if geometry.centroid.y < 0 else 32600 + zone}'


def combine(spec):
    paths = tuple(ROUTE_SOURCES / f'{root}.osm' for root in spec['roots'])
    resolved = relation_geometries(
        paths, tuple((identifier, None) for identifier in spec['relations']))
    geometry = line_merge(union_all([
        resolved[identifier][0] for identifier in spec['relations']]))
    versions = {}
    for identifier in spec['relations']:
        versions.update(resolved[identifier][1])
    if spec.get('clip'):
        geometry = line_merge(geometry.intersection(box(*spec['clip'])))
    return geometry, versions, paths


def snap(geometry, row, crs):
    name, lon, lat = row
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False)
    point = nearest_points(metric, Point(*forward(lon, lat)))[0]
    geographic = transform(point, reverse, interleaved=False)
    return name, geographic.x, geographic.y


def prepare(slug, spec):
    geometry, versions, source_paths = combine(spec)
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
    write(directory / 'park-boundary.geojson',
          {'type': 'FeatureCollection', 'features': []})
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'rootRelations': list(spec['roots']),
        'sectionRelations': list(spec['relations']),
        'geographicClip': list(spec['clip']) if spec.get('clip') else None,
        'routeRelations': versions,
        'routeSources': [{
            'url': f'https://api.openstreetmap.org/api/0.6/relation/{root}/full',
            'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
            'bytes': path.stat().st_size, 'attribution': OSM_ATTRIBUTION,
        } for root, path in zip(spec['roots'], source_paths)],
        'reference': {'url': spec['reference'],
                      'purpose': 'Promoted route scope, distance and termini'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('Pinned relation members preserve mapped branches and formal '
                 'alternatives. No straight route connectors are invented.'),
    })

    start = snap(display, spec['start'], crs)
    finish = snap(display, spec['finish'], crs)
    parts = display.geoms if hasattr(display, 'geoms') else [display]
    longest = max(parts, key=lambda item: item.length)
    middle = line_interpolate_point(longest, 0.5, normalized=True)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'],
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']),
        'base': source['base'], 'overrides': source.get('overrides', {}),
        'cache': 'famous-complicated-trails-inputs',
        'terrain_cache': 'famous-complicated-trails-inputs',
        'language': source['language'], 'glyphs': GLYPHS,
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic '
                     'coverage on each side of every formally mapped line.'),
        'destinations': {'start': start, 'finish': finish},
        'inspection': [], 'ice': True,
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
        'boundaryAttribution': OSM_ATTRIBUTION, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': True, 'requireIndexContours': True,
        'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'],
                         'island': [middle.x, middle.y, 8]},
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
    if tuple(EDITIONS) != FAMOUS_COMPLEX_NINE:
        raise ValueError('Nine-map specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    register()


if __name__ == '__main__':
    main()
