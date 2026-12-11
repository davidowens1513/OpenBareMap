#!/usr/bin/env python3
"""Prepare the missing dedicated editions from worldwide trail priorities 7–14."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, mapping
from shapely.ops import nearest_points, substring

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import WORLDWIDE_TRAILS_7_14
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-10'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/worldwide-trails-7-14'
ROUTE_SOURCES = WORK / 'route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÄÅÆÇÈÉÊËÍÎÏÓÔÖØÚÛÜÝàáâäåæçèéêëíîïóôöøúûüýÿ'
    'ČĐŠŽčđšžðþÐÞ’')

NA_US = 'https://download.geofabrik.de/north-america/us/'
EUROPE = 'https://download.geofabrik.de/europe/'
ASIA = 'https://download.geofabrik.de/asia/'
AUSTRALIA = 'https://download.geofabrik.de/australia-oceania/australia/'


SOURCE_PROFILES = {
    'long-trail': {
        'sources': ('massachusetts', 'vermont'), 'base': NA_US,
        'overrides': {
            'massachusetts': NA_US + 'massachusetts/',
            'vermont': NA_US + 'vermont/'},
        'language': 'en'},
    'new-south-wales': {
        'sources': ('new-south-wales',), 'base': AUSTRALIA,
        'overrides': {'new-south-wales': AUSTRALIA + 'new-south-wales/'},
        'language': 'en'},
    'jordan': {
        'sources': ('jordan',), 'base': ASIA,
        'overrides': {'jordan': ASIA + 'jordan/'}, 'language': 'en'},
    'monte-rosa': {
        'sources': ('switzerland', 'nord-ovest'), 'base': EUROPE,
        'overrides': {
            'switzerland': EUROPE + 'switzerland/',
            'nord-ovest': EUROPE + 'italy/nord-ovest/'},
        'language': 'en'},
    'tahoe': {
        'sources': ('california', 'nevada'), 'base': NA_US,
        'overrides': {
            'california': NA_US + 'california/',
            'nevada': NA_US + 'nevada/'},
        'language': 'en'},
    'pekoe': {
        'sources': ('sri-lanka',), 'base': ASIA,
        'overrides': {'sri-lanka': ASIA + 'sri-lanka/'}, 'language': 'en'},
}


LONG_TRAIL_REFERENCE = 'https://www.greenmountainclub.org/hiking/long-trail/'
GREAT_NORTH_REFERENCE = (
    'https://www.nationalparks.nsw.gov.au/things-to-do/'
    'great-north-walk-sections')
JORDAN_REFERENCE = 'https://www.jordantrail.org/discover-the-jordan-trail/'
MONTE_ROSA_REFERENCE = 'https://percorsi.estmonterosa.it/b/TMR.pdf'
TAHOE_REFERENCE = 'https://tahoerimtrail.org/maps-trail-info/'
PEKOE_REFERENCE = 'https://thepekoetrail.org/'
MIDDLE_JORDAN = 'jordan-trail-dana-petra-wadi-rum'

PEKOE_RELATIONS = (
    19413305, 19413304, 19413303, 19413302, 19413301, 19413844,
    19413900, 19414206, 19414205, 19414315, 19414328, 19414512,
    19414511, 19414580, 19414634, 19414688, 19414802, 19414994,
    19415123, 19415211, 19415265, 19415325,
)
JORDAN_NORTH_RELATIONS = (
    19021333, 19065616, 19066161, 19067480,
    19069607, 19071132, 19072591,
    19073358, 19325255, 19074508, 19093096,
    19094283, 19097571, 19104183,
    19108657, 19126026, 19147733, 19230855,
    19235094, 19236832, 19250445, 19298691,
)
JORDAN_SOUTH_RELATIONS = (19313461, 19313654, 19313687)


def edition(slug, label, route, family, relations, source, country, group,
            start, finish, reference, **options):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'relations': tuple(relations), 'sourceProfile': source,
        'country': country, 'group': group, 'start': start, 'finish': finish,
        'reference': reference, **options,
    }


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition(
        'long-trail-1-massachusetts-us-4',
        'Long Trail 1/2 Massachusetts–US 4', 'Long Trail', 5321,
        (391736,), 'long-trail', 'United States', 'North America',
        ('Massachusetts border', -73.1555, 42.7438),
        ('US 4 / Sherburne Pass', -72.8129, 43.6628),
        LONG_TRAIL_REFERENCE,
        roles=None,
        segment=((-73.1555, 42.7438), (-72.8129, 43.6628))),
    edition(
        'long-trail-2-us-4-canada',
        'Long Trail 2/2 US 4–Canada', 'Long Trail', 5322,
        (391736,), 'long-trail', 'United States', 'North America',
        ('US 4 / Sherburne Pass', -72.8129, 43.6628),
        ('Canadian border', -72.4883, 45.0087),
        LONG_TRAIL_REFERENCE,
        roles=None,
        segment=((-72.8129, 43.6628), (-72.4883, 45.0087))),
    edition(
        'great-north-walk', 'Great North Walk', 'Great North Walk', 5323,
        (1388126,), 'new-south-wales', 'Australia', 'Oceania',
        ('Sydney', 151.2093, -33.8630), ('Newcastle', 151.7832, -32.9260),
        GREAT_NORTH_REFERENCE, roles=('', 'forward')),
    edition(
        'jordan-trail-1-um-qais-dana',
        'Jordan Trail 1/3 Um Qais–Dana', 'Jordan Trail', 5324,
        JORDAN_NORTH_RELATIONS, 'jordan', 'Jordan', 'Asia & Africa',
        ('Um Qais', 35.6820, 32.6538), ('Dana', 35.6117, 30.6744),
        JORDAN_REFERENCE, direct=True),
    edition(
        'jordan-trail-3-wadi-rum-aqaba',
        'Jordan Trail 3/3 Wadi Rum–Aqaba', 'Jordan Trail', 5325,
        JORDAN_SOUTH_RELATIONS, 'jordan', 'Jordan', 'Asia & Africa',
        ('Wadi Rum', 35.4204, 29.5744), ('Aqaba', 34.9732, 29.5267),
        JORDAN_REFERENCE, direct=True),
    edition(
        'tour-monte-rosa', 'Tour Monte Rosa', 'Tour Monte Rosa', 5326,
        (10353523,), 'monte-rosa', 'Switzerland & Italy', 'European Alps',
        ('Zermatt', 7.7470, 46.0149), ('Zermatt circuit', 7.7470, 46.0149),
        MONTE_ROSA_REFERENCE, roles=('',)),
    edition(
        'tahoe-rim-trail', 'Tahoe Rim Trail', 'Tahoe Rim Trail', 5327,
        (3094865,), 'tahoe', 'United States', 'North America',
        ('Tahoe City', -120.1450, 39.1670),
        ('Tahoe City circuit', -120.1450, 39.1670),
        TAHOE_REFERENCE, roles=None),
    edition(
        'pekoe-trail-1-hantana-udaweriya',
        'Pekoe Trail 1/2 Hantana–Udaweriya', 'Pekoe Trail', 5328,
        PEKOE_RELATIONS[:11], 'pekoe', 'Sri Lanka', 'Asia & Africa',
        ('Hantana', 80.6310, 7.2685), ('Udaweriya', 80.8579, 6.7947),
        PEKOE_REFERENCE, direct=True),
    edition(
        'pekoe-trail-2-udaweriya-pedro-estate',
        'Pekoe Trail 2/2 Udaweriya–Pedro Estate', 'Pekoe Trail', 5329,
        PEKOE_RELATIONS[11:], 'pekoe', 'Sri Lanka', 'Asia & Africa',
        ('Udaweriya', 80.8579, 6.7947), ('Pedro Estate', 80.7926, 6.9700),
        PEKOE_REFERENCE, direct=True),
))


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    south = geometry.centroid.y < 0
    return zone, f'EPSG:{32700 + zone if south else 32600 + zone}'


def direct_geometries(paths, relation_ids):
    """Resolve only direct way members, avoiding malformed cyclic superroutes."""
    nodes, ways, relations = {}, {}, {}
    for path in paths:
        root = ET.parse(path).getroot()
        for node in root.findall('node'):
            nodes[int(node.attrib['id'])] = (
                float(node.attrib['lon']), float(node.attrib['lat']))
        for way in root.findall('way'):
            ways[int(way.attrib['id'])] = tuple(
                int(node.attrib['ref']) for node in way.findall('nd'))
        for relation in root.findall('relation'):
            identifier = int(relation.attrib['id'])
            if (identifier not in relations or
                    int(relation.attrib['version']) > relations[identifier][0]):
                relations[identifier] = (int(relation.attrib['version']), relation)
    geometries, versions = [], {}
    for identifier in relation_ids:
        version, relation = relations[identifier]
        members = [int(member.attrib['ref']) for member in relation.findall('member')
                   if member.attrib['type'] == 'way']
        missing = set(members) - set(ways)
        if missing:
            raise ValueError(f'Relation {identifier} is missing {len(missing)} ways')
        lines = [LineString(nodes[node] for node in ways[member])
                 for member in members if len(ways[member]) > 1]
        geometries.append(line_merge(union_all(lines)))
        versions[str(identifier)] = version
    return line_merge(union_all(geometries)), versions


def relation_geometry(spec):
    paths = tuple(ROUTE_SOURCES / f'{identifier}.osm'
                  for identifier in spec['relations'])
    if spec.get('direct'):
        geometry, versions = direct_geometries(paths, spec['relations'])
    else:
        root = spec['relations'][0]
        resolved = relation_geometries(
            paths, ((root, spec.get('roles')),))
        geometry, versions = resolved[root]
    return geometry, versions, paths


def segment_geometry(geometry, endpoints, crs):
    if geometry.geom_type != 'LineString':
        raise ValueError('Segmented route is no longer one continuous line')
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    line = transform(geometry, project, interleaved=False)
    distances = [line.line_locate_point(Point(*project(*point)))
                 for point in endpoints]
    start, finish = sorted(distances)
    return transform(substring(line, start, finish), unproject, interleaved=False)


def snap(geometry, row, crs):
    name, lon, lat = row
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False)
    point = nearest_points(metric, Point(*project(lon, lat)))[0]
    geographic = transform(point, unproject, interleaved=False)
    return name, geographic.x, geographic.y


def prepare(slug, spec):
    complete, versions, source_paths = relation_geometry(spec)
    _zone, complete_crs = metric_crs(complete)
    if spec.get('segment'):
        complete = segment_geometry(complete, spec['segment'], complete_crs)
    zone, crs = metric_crs(complete)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(complete, project, interleaved=False).simplify(
        5, preserve_topology=True)
    if metric.length < 25_000:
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
    write(directory / 'park-boundary.geojson',
          {'type': 'FeatureCollection', 'features': []})
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'rootRelations': list(spec['relations']),
        'relationRoles': (list(spec['roles'])
                          if spec.get('roles') is not None else None),
        'directWayMembersOnly': bool(spec.get('direct')),
        'routeRelations': versions,
        'routeSources': [{
            'url': ('https://api.openstreetmap.org/api/0.6/relation/'
                    f'{identifier}/full'),
            'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
            'bytes': path.stat().st_size, 'attribution': OSM_ATTRIBUTION,
        } for identifier, path in zip(spec['relations'], source_paths)],
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope, distance and termini'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('Pinned relation members preserve formal alternatives and mapped '
                 'gaps. No straight route connectors are invented.'),
    })

    start = snap(display, spec['start'], crs)
    finish = snap(display, spec['finish'], crs)
    centre_metric = nearest_points(metric, metric.centroid)[0]
    centre = transform(centre_metric, unproject, interleaved=False)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'],
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']),
        'base': source['base'], 'overrides': source.get('overrides', {}),
        'cache': 'worldwide-trails-7-14-inputs',
        'terrain_cache': 'worldwide-trails-7-14-inputs',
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
    previews[MIDDLE_JORDAN]['label'] = 'Jordan Trail 2/3 Dana–Wadi Rum'
    write(previews_path, list(previews.values()))

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    by_label = {group['label']: group for group in groups}
    for slug, spec in EDITIONS.items():
        target = by_label[spec['group']]['regions']
        if slug not in target:
            target.append(slug)
    write(groups_path, groups)


def refresh_middle_jordan():
    """Present the existing Dana–Wadi Rum edition as section 2 of the full set."""
    path = ROOT / 'regions' / MIDDLE_JORDAN / 'region.json'
    edition = json.loads(path.read_text())
    label = 'Jordan Trail 2/3 Dana–Wadi Rum'
    edition.update({
        'label': label,
        'name': f'OpenBareMap {label}',
        'garminName': f'OpenBareMap {label}',
        'sourceDate': SNAPSHOT,
        'sourceBaseURL': ASIA,
        'sourceBaseOverrides': {'jordan': ASIA + 'jordan/'},
        'sourceCacheRegion': 'worldwide-trails-7-14-inputs',
        'terrainCacheRegion': 'worldwide-trails-7-14-inputs',
        'coverage': ('Jordan Trail section 2/3 from Dana through Petra and '
                     'Al-Humeima to Wadi Rum, including the complete official '
                     'stages and walking and vehicle approaches.'),
        'styleRevision': '2.0.0-jordan-trail-dana-petra-wadi-rum-r2',
    })
    # Keep the catalogue/preview anchor inside the exact route corridor.  The
    # former generic midpoint sat east of the mapped trail near Petra.
    edition['destinations']['island'] = [35.478, 30.322, 9]
    write(path, edition)


def main():
    if tuple(EDITIONS) != WORLDWIDE_TRAILS_7_14:
        raise ValueError('Worldwide 7–14 specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    refresh_middle_jordan()
    register()
    print('Prepared 9 new worldwide trail editions with Garmin families 5321–5329.')


if __name__ == '__main__':
    main()
