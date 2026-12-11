#!/usr/bin/env python3
"""Prepare Israel National Trail, Via Adriatica and Tokai Nature Trail maps."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import os
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, mapping
from shapely.ops import nearest_points, substring

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import THREE_MAJOR_TRAILS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-10'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/three-major-trails'
ROUTE_SOURCES = WORK / 'route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
MOE_ATTRIBUTION = ('Ministry of the Environment, Government of Japan, '
                   'Public Data License 1.0; edited by OpenBareMap')
LATIN = ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
         'ÀÁÂÄČĆÇÈÉÊËÍÎÏÓÔÖŠÚÛÜŽàáâäčćçèéêëíîïóôöšúûüž’')
JAPANESE = LATIN + '東海自然歩道箕面名張亀山揖斐川設楽静岡高尾山'

SOURCE_PROFILES = {
    'israel': {
        'sources': ('israel-and-palestine',),
        'base': 'https://download.geofabrik.de/asia/israel-and-palestine/',
        'language': 'en', 'glyphs': LATIN,
    },
    'croatia': {
        'sources': ('croatia',),
        'base': 'https://download.geofabrik.de/europe/croatia/',
        'language': 'hr', 'glyphs': LATIN,
    },
    'japan-kansai': {
        'sources': ('kansai',), 'base': 'https://download.geofabrik.de/asia/japan/',
        'language': 'ja', 'glyphs': JAPANESE,
    },
    'japan-kansai-chubu': {
        'sources': ('kansai', 'chubu'), 'base': 'https://download.geofabrik.de/asia/japan/',
        'language': 'ja', 'glyphs': JAPANESE,
    },
    'japan-chubu': {
        'sources': ('chubu',), 'base': 'https://download.geofabrik.de/asia/japan/',
        'language': 'ja', 'glyphs': JAPANESE,
    },
    'japan-chubu-kanto': {
        'sources': ('chubu', 'kanto'), 'base': 'https://download.geofabrik.de/asia/japan/',
        'language': 'ja', 'glyphs': JAPANESE,
    },
}


def edition(slug, label, route, family, source, country, group, start, finish,
            reference, mode, part):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'sourceProfile': source, 'country': country, 'group': group,
        'start': start, 'finish': finish, 'reference': reference,
        'mode': mode, 'part': part,
    }


ISRAEL_REFERENCE = 'https://www.teva.org.il/israel-national-trail/maps'
VIA_REFERENCE = 'https://trailbook.eu/en/trails/via-adriatica'
TOKAI_REFERENCE = 'https://www.env.go.jp/nature/long-trail.html'

EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition('israel-national-trail-1-hermon-tel-aviv', 'Israel National Trail 1/4 Hermon–Tel Aviv', 'Israel National Trail', 5353, 'israel', 'Israel', 'Asia & Africa', ('Mount Hermon', 35.76, 33.29), ('Tel Aviv', 34.79, 32.05), ISRAEL_REFERENCE, 'israel', 0),
    edition('israel-national-trail-2-tel-aviv-arad', 'Israel National Trail 2/4 Tel Aviv–Arad', 'Israel National Trail', 5354, 'israel', 'Israel', 'Asia & Africa', ('Tel Aviv', 34.79, 32.05), ('Arad', 35.21, 31.26), ISRAEL_REFERENCE, 'israel', 1),
    edition('israel-national-trail-3-arad-mitzpe-ramon', 'Israel National Trail 3/4 Arad–Mitzpe Ramon', 'Israel National Trail', 5355, 'israel', 'Israel', 'Asia & Africa', ('Arad', 35.21, 31.26), ('Mitzpe Ramon', 34.80, 30.61), ISRAEL_REFERENCE, 'israel', 2),
    edition('israel-national-trail-4-mitzpe-ramon-eilat', 'Israel National Trail 4/4 Mitzpe Ramon–Eilat', 'Israel National Trail', 5356, 'israel', 'Israel', 'Asia & Africa', ('Mitzpe Ramon', 34.80, 30.61), ('Eilat', 34.92, 29.51), ISRAEL_REFERENCE, 'israel', 3),
    edition('via-adriatica-1-kamenjak-oltari', 'Via Adriatica 1/4 Kamenjak–Oltari', 'Via Adriatica', 5357, 'croatia', 'Croatia', 'Eastern Europe', ('Kamenjak', 13.9114, 44.7713), ('Oltari', 14.9839, 44.8738), VIA_REFERENCE, 'via', 0),
    edition('via-adriatica-2-oltari-knin', 'Via Adriatica 2/4 Oltari–Knin', 'Via Adriatica', 5358, 'croatia', 'Croatia', 'Eastern Europe', ('Oltari', 14.9839, 44.8738), ('Knin', 16.1941, 44.0346), VIA_REFERENCE, 'via', 1),
    edition('via-adriatica-3-knin-ploce', 'Via Adriatica 3/4 Knin–Ploče', 'Via Adriatica', 5359, 'croatia', 'Croatia', 'Eastern Europe', ('Knin', 16.1941, 44.0346), ('Ploče', 16.9317, 43.3673), VIA_REFERENCE, 'via', 2),
    edition('via-adriatica-4-ploce-prevlaka', 'Via Adriatica 4/4 Ploče–Prevlaka', 'Via Adriatica', 5360, 'croatia', 'Croatia', 'Eastern Europe', ('Ploče', 16.9317, 43.3673), ('Prevlaka', 18.5328, 42.3932), VIA_REFERENCE, 'via', 3),
    edition('tokai-nature-trail-1-minoo-nabari', 'Tōkai Nature Trail 1/6 Minoo–Nabari', 'Tōkai Nature Trail', 5361, 'japan-kansai', 'Japan', 'Asia & Africa', ('Minoo', 135.4790, 34.8582), ('Nabari', 136.0103, 34.7542), TOKAI_REFERENCE, 'tokai', 0),
    edition('tokai-nature-trail-2-nabari-kameyama', 'Tōkai Nature Trail 2/6 Nabari–Kameyama', 'Tōkai Nature Trail', 5362, 'japan-kansai', 'Japan', 'Asia & Africa', ('Nabari', 136.0103, 34.7542), ('Kameyama', 136.3558, 34.8876), TOKAI_REFERENCE, 'tokai', 1),
    edition('tokai-nature-trail-3-kameyama-ibigawa', 'Tōkai Nature Trail 3/6 Kameyama–Ibigawa', 'Tōkai Nature Trail', 5363, 'japan-kansai-chubu', 'Japan', 'Asia & Africa', ('Kameyama', 136.3558, 34.8876), ('Ibigawa', 136.5612, 35.5540), TOKAI_REFERENCE, 'tokai', 2),
    edition('tokai-nature-trail-4-ibigawa-shitara', 'Tōkai Nature Trail 4/6 Ibigawa–Shitara', 'Tōkai Nature Trail', 5364, 'japan-chubu', 'Japan', 'Asia & Africa', ('Ibigawa', 136.5612, 35.5540), ('Shitara', 137.5188, 35.1226), TOKAI_REFERENCE, 'tokai', 3),
    edition('tokai-nature-trail-5-shitara-shizuoka', 'Tōkai Nature Trail 5/6 Shitara–Shizuoka', 'Tōkai Nature Trail', 5365, 'japan-chubu', 'Japan', 'Asia & Africa', ('Shitara', 137.5188, 35.1226), ('Shizuoka', 138.4249, 35.1185), TOKAI_REFERENCE, 'tokai', 4),
    edition('tokai-nature-trail-6-shizuoka-mount-takao', 'Tōkai Nature Trail 6/6 Shizuoka–Mount Takao', 'Tōkai Nature Trail', 5366, 'japan-chubu-kanto', 'Japan', 'Asia & Africa', ('Shizuoka', 138.4249, 35.1185), ('Mount Takao', 139.2677, 35.6313), TOKAI_REFERENCE, 'tokai', 5),
))


def gpx_tracks(path):
    root = ET.parse(path).getroot()
    ns = {'g': 'http://www.topografix.com/GPX/1/1'}
    rows = []
    for track in root.findall('g:trk', ns):
        name = track.findtext('g:name', default='', namespaces=ns)
        points = [(float(point.attrib['lon']), float(point.attrib['lat']))
                  for point in track.findall('.//g:trkpt', ns)]
        if len(points) > 1:
            rows.append((name, LineString(points)))
    return rows


def split_line(line, parts, crs):
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(line, forward, interleaved=False)
    return [transform(substring(metric, metric.length * index / parts,
                                metric.length * (index + 1) / parts),
                      reverse, interleaved=False) for index in range(parts)]


_ROUTES = None


def all_routes():
    global _ROUTES
    if _ROUTES is not None:
        return _ROUTES
    israel_path = ROUTE_SOURCES / '282071.osm'
    israel, versions = relation_geometries((israel_path,), ((282071, None),))[282071]
    israel_clips = (
        box(-180, 32.05, 180, 90), box(-180, 31.26, 180, 32.05),
        box(-180, 30.61, 180, 31.26), box(-180, -90, 180, 30.61),
    )
    israel_rows = [[('trail', israel.intersection(clip))] for clip in israel_clips]

    via_path = ROUTE_SOURCES / 'via-adriatica-trailbook.gpx'
    via = gpx_tracks(via_path)[0][1]
    via_points = [(13.9114408, 44.7712939), (14.9838941, 44.8738037),
                  (16.1940700, 44.0346370), (16.9316500, 43.3672700),
                  (18.5327770, 42.3931970)]
    project = Transformer.from_crs(4326, 32633, always_xy=True).transform
    unproject = Transformer.from_crs(32633, 4326, always_xy=True).transform
    via_metric = transform(via, project, interleaved=False)
    cuts = [via_metric.project(Point(*project(*point))) for point in via_points]
    via_rows = [[('trail', transform(substring(via_metric, cuts[index], cuts[index + 1]),
                                     unproject, interleaved=False))]
                for index in range(4)]

    tokai_path = ROUTE_SOURCES / 'tokai-moe-2025-03.gpx'
    tokai_tracks = gpx_tracks(tokai_path)
    main = tokai_tracks[0][1]
    main_parts = split_line(main, 6, 'EPSG:32653')
    project = Transformer.from_crs(4326, 32653, always_xy=True).transform
    metric_parts = [transform(part, project, interleaved=False) for part in main_parts]
    tokai_rows = [[('trail', part)] for part in main_parts]
    for _name, branch in tokai_tracks[1:]:
        metric_branch = transform(branch, project, interleaved=False)
        owner = min(range(6), key=lambda index: metric_parts[index].distance(metric_branch))
        tokai_rows[owner].append(('alternate', branch))
    _ROUTES = {
        'israel': (israel_rows, israel_path, OSM_ATTRIBUTION, versions),
        'via': (via_rows, via_path, OSM_ATTRIBUTION, {}),
        'tokai': (tokai_rows, tokai_path, MOE_ATTRIBUTION, {}),
    }
    return _ROUTES


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    return zone, f'EPSG:{32600 + zone}'


def snap(geometry, row, crs):
    name, lon, lat = row
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False)
    point = nearest_points(metric, Point(*forward(lon, lat)))[0]
    geographic = transform(point, reverse, interleaved=False)
    return name, geographic.x, geographic.y


def prepare(slug, spec):
    rows_by_part, source_path, attribution, versions = all_routes()[spec['mode']]
    rows = [(kind, geometry) for kind, geometry in rows_by_part[spec['part']]
            if not geometry.is_empty]
    combined = union_all([geometry for _kind, geometry in rows])
    zone, crs = metric_crs(combined)
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    # Published tracks can contain sub-metre recording noise. Twenty metres is
    # below the rendered line width at overview scales and makes the 10 km
    # corridor deterministic without altering junction topology.
    metric_rows = [(kind, transform(geometry, forward, interleaved=False).simplify(
        20, preserve_topology=False)) for kind, geometry in rows]
    route_length = sum(geometry.length for _kind, geometry in metric_rows)
    if route_length < 20_000:
        raise ValueError(f'{slug}: route is implausibly short')
    corridor_metric = union_all([geometry for _kind, geometry in metric_rows]).buffer(
        BUFFER_METRES, quad_segs=8)
    display_rows = [(kind, transform(geometry, reverse, interleaved=False))
                    for kind, geometry in metric_rows]
    display = union_all([geometry for _kind, geometry in display_rows])
    corridor = transform(corridor_metric, reverse, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', {
        'type': 'FeatureCollection',
        'features': [{
            'type': 'Feature',
            'properties': {'name': spec['route'] + (' branch' if kind == 'alternate' else ''),
                           'class': kind},
            'geometry': mapping(geometry),
        } for kind, geometry in display_rows],
    })
    feature = lambda name, geometry: {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name}, 'geometry': mapping(geometry)}]}
    write(directory / 'coverage.geojson', feature('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    class_lengths = {}
    for kind, geometry in metric_rows:
        class_lengths[kind] = class_lengths.get(kind, 0) + geometry.length / 1000
    class_lengths = {key: round(value, 2) for key, value in class_lengths.items()}
    source_url = {
        'israel': 'https://api.openstreetmap.org/api/0.6/relation/282071/full',
        'via': 'https://trailbook.eu/uploads/obilaznice/tragovi/via-adriatica.gpx',
        'tokai': 'https://www.env.go.jp/content/000304454.zip',
    }[spec['mode']]
    notes = {
        'israel': 'Every mapped member of OSM relation 282071 is preserved within the four adjoining latitude sections.',
        'via': 'The complete published track is divided at the official section endpoints; no straight connectors are invented.',
        'tokai': 'The continuous Tokyo–Osaka main line and every official branch track are preserved; branches are classified separately.',
    }
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'routeRelations': versions, 'routeClassesKilometres': class_lengths,
        'routeSources': [{'url': source_url, 'path': str(source_path.relative_to(ROOT)),
                          'sha256': digest(source_path), 'bytes': source_path.stat().st_size,
                          'attribution': attribution}],
        'reference': {'url': spec['reference'], 'purpose': 'Official route scope and termini'},
        'attribution': attribution, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(route_length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': notes[spec['mode']],
    })

    start = snap(display, spec['start'], crs)
    finish = snap(display, spec['finish'], crs)
    middle = line_interpolate_point(line_merge(union_all(
        [geometry for kind, geometry in display_rows if kind == 'trail'])), 0.5, normalized=True)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']), 'base': source['base'],
        'cache': 'three-major-trails-inputs', 'terrain_cache': 'three-major-trails-inputs',
        'language': source['language'], 'glyphs': source['glyphs'],
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic coverage '
                     'on each side of the mapped trail and official branches.'),
        'destinations': {'start': start, 'finish': finish}, 'inspection': [], 'ice': True,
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
        'boundaryAttribution': attribution, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': True, 'requireIndexContours': False,
        'overviewLandAnchors': ({'Dubrovnik': [18.110, 42.660]}
                                if slug == 'via-adriatica-4-ploce-prevlaka'
                                else {'route centre': [middle.x, middle.y]}),
        'destinations': {**profile['destinations'], 'island': [middle.x, middle.y, 7]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry',
                                  'cycling_route', 'island_name', 'boundary',
                                  'hiking_route', 'natural_line'],
    })
    write(profile_path, profile)
    if spec['mode'] == 'tokai':
        fonts = directory / 'fonts'
        if not fonts.exists():
            os.symlink('../shikoku-henro/fonts', fonts, target_is_directory=True)
    print(f'{spec["label"]}: {route_length / 1000:,.1f} km {class_lengths}', flush=True)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileStartId': family * 10_000 + 1,
                    'tileEndId': family * 10_000 + 9_999}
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
    for label in ('Eastern Europe', 'Asia & Africa'):
        target = next(group['regions'] for group in groups if group['label'] == label)
        for slug, spec in EDITIONS.items():
            if spec['group'] == label and slug not in target:
                target.append(slug)
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != THREE_MAJOR_TRAILS:
        raise ValueError('Three-trail specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    register()


if __name__ == '__main__':
    main()
