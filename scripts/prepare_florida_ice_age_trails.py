#!/usr/bin/env python3
"""Prepare eight Florida Trail and six Ice Age Trail map editions."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import FLORIDA_ICE_AGE_TRAILS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-10'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/florida-ice-age-trails'
ROUTE_SOURCES = ROOT / 'work/famous-complicated-trails/route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÀÁÂÄÇÈÉÊËÍÎÏÓÔÖÚÛÜàáâäçèéêëíîïóôöúûü’'
US = 'https://download.geofabrik.de/north-america/us/'
SOURCE_PROFILES = {
    'florida': {'sources': ('florida',), 'base': US + 'florida/', 'language': 'en'},
    'wisconsin': {'sources': ('wisconsin',), 'base': US + 'wisconsin/', 'language': 'en'},
}
FLORIDA_REFERENCE = 'https://floridatrail.org/faqs/'
ICE_AGE_REFERENCE = 'https://dnr.wisconsin.gov/topic/parks/iceagetrail'


def edition(slug, label, route, family, root, relations, source, start, finish,
            reference, clip, mode='standard'):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'root': root, 'relations': tuple(relations), 'sourceProfile': source,
        'country': 'United States', 'group': 'North America',
        'start': start, 'finish': finish, 'reference': reference,
        'clip': clip, 'mode': mode,
    }


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition('florida-trail-1-western-panhandle', 'Florida Trail 1/8 Western Panhandle', 'Florida Trail', 5339, 1163455, (14480287,), 'florida', ('Fort Pickens', -87.290, 30.320), ('Western Panhandle boundary', -85.600, 30.500), FLORIDA_REFERENCE, (-87.5, 24.0, -85.6, 32.0)),
    edition('florida-trail-2-eastern-panhandle', 'Florida Trail 2/8 Eastern Panhandle', 'Florida Trail', 5340, 1163455, (14480287,), 'florida', ('Western Panhandle boundary', -85.600, 30.500), ('Aucilla region', -84.080, 30.300), FLORIDA_REFERENCE, (-85.6, 24.0, -83.8, 32.0)),
    edition('florida-trail-3-north-florida-west', 'Florida Trail 3/8 North Florida West', 'Florida Trail', 5341, 1163455, (14480288,), 'florida', ('Aucilla region', -84.080, 30.300), ('North Florida boundary', -82.950, 30.100), FLORIDA_REFERENCE, (-84.3, 24.0, -82.95, 32.0)),
    edition('florida-trail-4-north-florida-east', 'Florida Trail 4/8 North Florida East', 'Florida Trail', 5342, 1163455, (14480288,), 'florida', ('North Florida boundary', -82.950, 30.100), ('Ocala region', -81.750, 29.650), FLORIDA_REFERENCE, (-82.95, 24.0, -81.5, 32.0)),
    edition('florida-trail-5-central-florida-north', 'Florida Trail 5/8 Central Florida North', 'Florida Trail', 5343, 1163455, (14480289,), 'florida', ('Ocala region', -81.750, 29.650), ('Central Florida boundary', -81.600, 28.700), FLORIDA_REFERENCE, (-83.0, 28.7, -80.5, 31.0)),
    edition('florida-trail-6-central-florida-south', 'Florida Trail 6/8 Central Florida South', 'Florida Trail', 5344, 1163455, (14480289, 14480373), 'florida', ('Central Florida boundary', -81.600, 28.700), ('Kissimmee region', -81.100, 27.810), FLORIDA_REFERENCE, (-83.0, 27.6, -80.5, 28.7)),
    edition('florida-trail-7-south-florida-north', 'Florida Trail 7/8 South Florida North', 'Florida Trail', 5345, 1163455, (14480290,), 'florida', ('Kissimmee region', -81.100, 27.810), ('South Florida boundary', -80.900, 26.800), FLORIDA_REFERENCE, (-82.0, 26.8, -80.2, 28.2)),
    edition('florida-trail-8-big-cypress', 'Florida Trail 8/8 Big Cypress', 'Florida Trail', 5346, 1163455, (14480290,), 'florida', ('South Florida boundary', -80.900, 26.800), ('Big Cypress Oasis', -80.925, 25.860), FLORIDA_REFERENCE, (-82.0, 25.5, -80.2, 26.8)),
    edition('ice-age-trail-1-western-terminus-st-croix', 'Ice Age Trail 1/6 Western Terminus–St Croix', 'Ice Age Trail', 5347, 2381423, (), 'wisconsin', ('Western terminus', -92.650, 45.400), ('Western Wisconsin boundary', -91.600, 45.300), ICE_AGE_REFERENCE, (-93.0, 41.0, -91.6, 48.0), 'ice'),
    edition('ice-age-trail-2-blue-hills-chippewa', 'Ice Age Trail 2/6 Blue Hills–Chippewa', 'Ice Age Trail', 5348, 2381423, (), 'wisconsin', ('Western Wisconsin boundary', -91.600, 45.300), ('Chippewa boundary', -90.700, 45.200), ICE_AGE_REFERENCE, (-91.6, 41.0, -90.7, 48.0), 'ice'),
    edition('ice-age-trail-3-rib-lake-central-wisconsin', 'Ice Age Trail 3/6 Rib Lake–Central Wisconsin', 'Ice Age Trail', 5349, 2381423, (), 'wisconsin', ('Chippewa boundary', -90.700, 45.200), ('Central Wisconsin boundary', -89.800, 44.900), ICE_AGE_REFERENCE, (-90.7, 41.0, -89.8, 48.0), 'ice'),
    edition('ice-age-trail-4-portage-south-central', 'Ice Age Trail 4/6 Portage–South Central', 'Ice Age Trail', 5350, 2381423, (), 'wisconsin', ('Central Wisconsin boundary', -89.800, 44.000), ('South-central boundary', -89.000, 43.000), ICE_AGE_REFERENCE, (-89.8, 41.0, -89.0, 48.0), 'ice'),
    edition('ice-age-trail-5-kettle-moraine-janesville', 'Ice Age Trail 5/6 Kettle Moraine–Janesville', 'Ice Age Trail', 5351, 2381423, (), 'wisconsin', ('South-central boundary', -89.000, 43.000), ('Kettle Moraine boundary', -88.200, 43.500), ICE_AGE_REFERENCE, (-89.0, 41.0, -88.2, 48.0), 'ice'),
    edition('ice-age-trail-6-eastern-terminus-door-county', 'Ice Age Trail 6/6 Eastern Terminus–Door County', 'Ice Age Trail', 5352, 2381423, (), 'wisconsin', ('Kettle Moraine boundary', -88.200, 43.500), ('Eastern terminus', -87.421, 44.874), ICE_AGE_REFERENCE, (-88.2, 41.0, -87.2, 48.0), 'ice'),
))


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    return zone, f'EPSG:{32600 + zone}'


def lines_only(geometry):
    if geometry.geom_type in ('LineString', 'MultiLineString'):
        return geometry
    lines = [part for part in getattr(geometry, 'geoms', ())
             if part.geom_type in ('LineString', 'MultiLineString')]
    return line_merge(union_all(lines)) if lines else None


_ICE_CACHE = None


def route_features(spec):
    global _ICE_CACHE
    path = ROUTE_SOURCES / f'{spec["root"]}.osm'
    clip = box(*spec['clip'])
    if spec['mode'] == 'ice':
        if _ICE_CACHE is None:
            xml = ET.parse(path).getroot()
            parent = next(relation for relation in xml.findall('relation')
                          if int(relation.attrib['id']) == spec['root'])
            children = [(int(member.attrib['ref']), member.attrib.get('role', ''))
                        for member in parent.findall('member')
                        if member.attrib['type'] == 'relation']
            resolved = relation_geometries(
                (path,), tuple((identifier, None) for identifier, _role in children))
            _ICE_CACHE = (children, resolved)
        children, resolved = _ICE_CACHE
        groups = {'trail': [], 'connection': []}
        versions = {}
        for identifier, role in children:
            geometry, relation_versions = resolved[identifier]
            groups['connection' if role == 'connection' else 'trail'].append(geometry)
            versions.update(relation_versions)
        rows = []
        for kind, geometries in groups.items():
            geometry = lines_only(line_merge(union_all(geometries)).intersection(clip))
            if geometry is not None and not geometry.is_empty:
                rows.append((kind, geometry))
        return rows, versions, path

    resolved = relation_geometries(
        (path,), tuple((identifier, None) for identifier in spec['relations']))
    rows, versions = [], {}
    for identifier in spec['relations']:
        geometry, relation_versions = resolved[identifier]
        geometry = lines_only(geometry.intersection(clip))
        if geometry is not None and not geometry.is_empty:
            kind = 'connection' if identifier == 14480373 else 'trail'
            rows.append((kind, geometry))
        versions.update(relation_versions)
    return rows, versions, path


def snap(geometry, row, crs):
    name, lon, lat = row
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False)
    point = nearest_points(metric, Point(*forward(lon, lat)))[0]
    geographic = transform(point, reverse, interleaved=False)
    return name, geographic.x, geographic.y


def prepare(slug, spec):
    rows, versions, source_path = route_features(spec)
    combined = line_merge(union_all([geometry for _kind, geometry in rows]))
    zone, crs = metric_crs(combined)
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric_rows = [(kind, transform(geometry, forward, interleaved=False).simplify(
        5, preserve_topology=True)) for kind, geometry in rows]
    route_length = sum(geometry.length for _kind, geometry in metric_rows)
    if route_length < 20_000:
        raise ValueError(f'{slug}: route is implausibly short')
    metric = line_merge(union_all([geometry for _kind, geometry in metric_rows]))
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    display_rows = [(kind, transform(geometry, reverse, interleaved=False))
                    for kind, geometry in metric_rows]
    display = line_merge(union_all([geometry for _kind, geometry in display_rows]))
    corridor = transform(corridor_metric, reverse, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', {
        'type': 'FeatureCollection',
        'features': [{
            'type': 'Feature',
            'properties': {
                'name': spec['route'] if kind == 'trail' else spec['route'] + ' connection',
                'class': kind,
            },
            'geometry': mapping(geometry),
        } for kind, geometry in display_rows],
    })
    feature = lambda name, geometry: {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name}, 'geometry': mapping(geometry)}]}
    write(directory / 'coverage.geojson', feature('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    class_lengths = {kind: round(geometry.length / 1000, 2)
                     for kind, geometry in metric_rows}
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'rootRelation': spec['root'], 'sectionRelations': list(spec['relations']),
        'geographicClip': list(spec['clip']), 'routeRelations': versions,
        'routeClassesKilometres': class_lengths,
        'routeSources': [{
            'url': f'https://api.openstreetmap.org/api/0.6/relation/{spec["root"]}/full',
            'path': str(source_path.relative_to(ROOT)), 'sha256': digest(source_path),
            'bytes': source_path.stat().st_size, 'attribution': OSM_ATTRIBUTION,
        }],
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope, status and termini'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(route_length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('Every pinned route member is preserved. Features whose parent '
                 'role is connection are stored and styled separately; no straight '
                 'connectors are invented.'),
    })

    start = snap(display, spec['start'], crs)
    finish = snap(display, spec['finish'], crs)
    parts = display.geoms if hasattr(display, 'geoms') else [display]
    longest = max(parts, key=lambda item: item.length)
    middle = line_interpolate_point(longest, 0.5, normalized=True)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']), 'base': source['base'],
        'cache': 'florida-ice-age-trails-inputs',
        'terrain_cache': 'florida-ice-age-trails-inputs',
        'language': source['language'], 'glyphs': GLYPHS,
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic coverage '
                     'on each side of the mapped trail and connector lines.'),
        'destinations': {'start': start, 'finish': finish},
        'inspection': [], 'ice': True,
        'ice_note': ('Glacier and permanent-snow polygons in the locked OpenStreetMap '
                     'source are included and audit-counted, including zero results.'),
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
        'routeConnectionStyle': True, 'boundaryAttribution': OSM_ATTRIBUTION,
        'garminUseSourceOutline': True, 'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True, 'requireSummitFeatures': False,
        'requireIndexContours': False, 'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'], 'island': [middle.x, middle.y, 7]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry',
                                  'cycling_route', 'island_name', 'boundary',
                                  'hiking_route', 'natural_line'] +
                                 (['mountain'] if slug == 'florida-trail-7-south-florida-north' else []),
    })
    write(profile_path, profile)
    print(f'{spec["label"]}: {route_length / 1000:,.1f} km {class_lengths}', flush=True)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileStartId': family * 10_000 + 1, 'tileEndId': family * 10_000 + 9_999}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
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
    target = next(group['regions'] for group in groups if group['label'] == 'North America')
    for slug in EDITIONS:
        if slug not in target:
            target.append(slug)
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != FLORIDA_ICE_AGE_TRAILS:
        raise ValueError('Florida/Ice Age specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    register()


if __name__ == '__main__':
    main()
