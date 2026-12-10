#!/usr/bin/env python3
"""Prepare eight editions covering seven high-priority catalogue gaps."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import shutil
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, make_valid, transform
from shapely.geometry import LineString, MultiLineString, mapping, shape
from shapely.ops import nearest_points, unary_union

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import GLOBAL_GAP_MAPS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-09'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/global-gap-maps'
ROUTE_SOURCES = WORK / 'route-sources'
BOUNDARY_SOURCES = WORK / 'boundary-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
NOMINATIM = 'https://nominatim.openstreetmap.org/lookup'
OFFICIAL_CAMINO = 'https://caminodecostarica.org/plan/self-guided/'
OFFICIAL_CAMINO_DOWNLOAD = (
    'https://www.dropbox.com/scl/fo/6glw7ze6pl2zmc8qebtz3/'
    'AP1BMWUjSBGFwqqt0Hey8KM?rlkey=8spr1ammzzuyeed15u4psdi6d&dl=1')
LATIN_GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÁÉÍÑÓÚÜáéíñóúüÀÈÌÒÙàèìòùÇç’')
JAPANESE_GLYPHS = LATIN_GLYPHS + '四国遍路霊山寺大窪寺徳島高知松山'
AMHARIC_GLYPHS = LATIN_GLYPHS + 'ስሜንተራሮችዳሸንደባርቅ'


def prepare_offline_glyphs():
    """Install pinned Japanese and Ethiopic fallback glyphs for this batch."""
    japanese_source = ROOT / 'regions/northern-japan-alps/fonts'
    japanese_lock = json.loads(
        (japanese_source / 'japanese-glyphs.lock.json').read_text())
    for asset in japanese_lock['assets']:
        path = japanese_source / asset['path']
        if digest(path) != asset['sha256']:
            raise ValueError(f'Pinned Japanese glyph changed: {path}')
    shutil.copytree(japanese_source, ROOT / 'regions/shikoku-henro/fonts',
                    dirs_exist_ok=True)
    from prepare_ethiopic_glyphs import main as prepare_ethiopic_glyphs
    prepare_ethiopic_glyphs()


def route(label, family, source, root, country, group, reference, start,
          finish, *, language='en', glyphs=LATIN_GLYPHS, roles=None):
    return {
        'kind': 'route', 'label': label, 'family': family, 'source': source,
        'root': root, 'country': country, 'group': group,
        'reference': reference, 'start': start, 'finish': finish,
        'language': language, 'glyphs': glyphs, 'roles': roles,
    }


def area(label, family, source, country, group, reference, destinations,
         coverage, *, relation=None, buffer_km=15, language='en',
         glyphs=LATIN_GLYPHS):
    return {
        'kind': 'area', 'label': label, 'family': family, 'source': source,
        'country': country, 'group': group, 'reference': reference,
        'destinations': destinations, 'coverage': coverage,
        'relation': relation, 'bufferKm': buffer_km,
        'language': language, 'glyphs': glyphs,
    }


EDITIONS = OrderedDict((item[0], item[1]) for item in (
    ('camino-de-costa-rica', route(
        'Camino de Costa Rica', 5276, 'costa-rica', None, 'Costa Rica',
        'North America', OFFICIAL_CAMINO,
        ('Parismina', -83.35230, 10.30322),
        ('Quepos', -84.16514, 9.43202), language='es')),
    ('shikoku-henro', route(
        'Shikoku Henro', 5277, 'shikoku', 13653655, 'Japan',
        'Asia & Africa', 'https://shikokuhenro.jp/en/',
        ('Ryōzen-ji (Temple 1)', 134.5020, 34.1198),
        ('Ōkubo-ji (Temple 88)', 134.1727, 34.1914), language='ja',
        glyphs=JAPANESE_GLYPHS)),
    ('otter-trail', route(
        'Otter Trail', 5278, 'south-africa', 1383551, 'South Africa',
        'Asia & Africa',
        'https://www.sanparks.org/parks/garden-route/what-to-do/activities/otter-trail',
        ('Storms River Mouth', 23.8972, -34.0224),
        ("Nature's Valley", 23.5604, -33.9840))),
    ('dientes-de-navarino', route(
        'Dientes de Navarino', 5279, 'chile', 2683305, 'Chile',
        'South America',
        'https://chile.travel/en/attractions/dientes-de-navarino/',
        ('Puerto Williams', -67.6162, -54.9336),
        ('Puerto Williams', -67.6162, -54.9336), language='es')),
    ('hebridean-way', route(
        'Hebridean Way', 5280, 'scotland', 7610425, 'Scotland',
        'Ireland & British Isles',
        'https://www.visitouterhebrides.co.uk/hebrideanway/walking',
        ('Vatersay', -7.5365, 56.9308),
        ('Stornoway', -6.3865, 58.2094))),
    ('simien-mountains', area(
        'Simien Mountains National Park', 5281, 'ethiopia', 'Ethiopia',
        'Asia & Africa', 'https://whc.unesco.org/en/list/9/', {
            'debark': ('Debark', 37.8990, 13.1560),
            'sankaber': ('Sankaber', 38.0380, 13.2330),
            'ras-dashen': ('Ras Dashen', 38.3720, 13.2365),
        }, ('Simien Mountains National Park and its approaches, including '
            'Debark, Sankaber, the escarpment and Ras Dashen.'),
        relation=3308134, buffer_km=15, language='am', glyphs=AMHARIC_GLYPHS)),
    ('rwenzori-mountains', area(
        'Rwenzori Mountains National Park', 5282, 'uganda', 'Uganda',
        'Asia & Africa', 'https://ugandawildlife.org/national-parks/rwenzori-mountains-national-park/', {
            'nyakalengija': ('Nyakalengija', 30.0060, 0.3390),
            'kilembe': ('Kilembe', 30.0130, 0.1990),
            'margherita-peak': ('Margherita Peak', 29.8733, 0.3861),
        }, ('Rwenzori Mountains National Park and its principal approaches, '
            'including Nyakalengija, Kilembe, the Central Circuit and the '
            'glaciated Mount Stanley massif.'), relation=4576934, buffer_km=15)),
    ('cordillera-real-condoriri-huayna-potosi', area(
        'Cordillera Real: Condoriri & Huayna Potosí', 5283, 'bolivia',
        'Bolivia', 'South America',
        'https://www.bolivia.travel/destination/cordillera-real', {
            'laguna-tuni': ('Laguna Tuni', -68.2380, -16.0390),
            'condoriri': ('Condoriri', -68.2440, -16.1660),
            'huayna-potosi': ('Huayna Potosí', -68.1510, -16.2620),
            'zongo-pass': ('Zongo Pass', -68.1070, -16.2910),
        }, ('The central Cordillera Real around Condoriri and Huayna Potosí, '
            'including Laguna Tuni, the principal trekking approaches, high '
            'passes, named summits and mapped glaciers.'), buffer_km=15,
        language='es')),
))


SOURCE_PROFILES = {
    'costa-rica': ('https://download.geofabrik.de/central-america/costa-rica/', 16),
    'shikoku': ('https://download.geofabrik.de/asia/japan/shikoku/', 53),
    'south-africa': ('https://download.geofabrik.de/africa/south-africa/', 34),
    'chile': ('https://download.geofabrik.de/south-america/chile/', 19),
    'scotland': ('https://download.geofabrik.de/europe/united-kingdom/scotland/', 29),
    'ethiopia': ('https://download.geofabrik.de/africa/ethiopia/', 37),
    'uganda': ('https://download.geofabrik.de/africa/uganda/', 35),
    'bolivia': ('https://download.geofabrik.de/south-america/bolivia/', 19),
}


def feature_collection(name, geometry, **properties):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name, **properties},
        'geometry': mapping(geometry),
    }]}


def bundle_name(slug):
    return '-'.join(part.capitalize() for part in slug.split('-'))


def metric_crs(geometry):
    longitude, latitude = geometry.centroid.x, geometry.centroid.y
    zone = max(1, min(60, int((longitude + 180) // 6) + 1))
    return zone, f'EPSG:{(32700 if latitude < 0 else 32600) + zone}'


def route_middle(geometry):
    parts = geometry.geoms if geometry.geom_type == 'MultiLineString' else [geometry]
    longest = max(parts, key=lambda item: item.length)
    return line_interpolate_point(longest, 0.5, normalized=True)


def snapped_point(geometry, lon, lat, crs):
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False)
    candidate = Point(*Transformer.from_crs(4326, crs, always_xy=True).transform(lon, lat))
    return transform(nearest_points(metric, candidate)[0], unproject,
                     interleaved=False)


def camino_geometry():
    source = ROUTE_SOURCES / 'camino-de-costa-rica.zip'
    if not source.is_file():
        raise FileNotFoundError(source)
    with ZipFile(source) as archive:
        candidates = [
            name for name in archive.namelist()
            if 'Caribe to Pacifico' in name and 'Ruta Oficial' in name
            and name.endswith('.gpx')
        ]
        if len(candidates) != 1:
            raise ValueError(f'Expected one official east-to-west GPX, found {candidates}')
        selected = candidates[0]
        document = ET.fromstring(archive.read(selected))
    namespace = {'g': 'http://www.topografix.com/GPX/1/1'}
    points = [(float(point.attrib['lon']), float(point.attrib['lat']))
              for point in document.findall('.//g:trkpt', namespace)]
    if len(points) < 10_000:
        raise ValueError('Official Camino GPX is unexpectedly sparse')
    # The first 953 points are the official Parismina boat transfer. Keep it as
    # its own route part so the map never invents a walkable connector.
    split = 953
    geometry = MultiLineString((points[:split + 1], points[split:]))
    return geometry, selected, source


def route_geometry(slug, spec):
    if slug == 'camino-de-costa-rica':
        geometry, member, source = camino_geometry()
        return geometry, {}, source, member
    source = ROUTE_SOURCES / f'{slug}.osm'
    if not source.is_file():
        raise FileNotFoundError(source)
    geometry, versions = relation_geometries(
        (source,), ((spec['root'], spec['roles']),))[spec['root']]
    return geometry, versions, source, None


def prepare_route(slug, spec):
    geometry, versions, source, archive_member = route_geometry(slug, spec)
    if geometry.is_empty:
        raise ValueError(f'{slug}: empty route geometry')
    zone, crs = metric_crs(geometry)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False).simplify(
        5, preserve_topology=True)
    if metric.length < 25_000:
        raise ValueError(f'{slug}: implausibly short route geometry')
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = transform(metric, unproject, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson',
          feature_collection(spec['label'], display,
                             boatTransferIncluded=(slug == 'camino-de-costa-rica')))
    write(directory / 'coverage.geojson',
          feature_collection('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson',
          {'type': 'FeatureCollection', 'features': []})
    if slug == 'camino-de-costa-rica':
        source_record = {
            'url': OFFICIAL_CAMINO_DOWNLOAD, 'sha256': digest(source),
            'bytes': source.stat().st_size,
            'archiveMember': archive_member,
            'attribution': 'Asociación Mar a Mar, Camino de Costa Rica',
        }
        route_relations = {}
        note = ('The official GPX includes the Parismina boat transfer as a '
                'separate line part. No walking connector is invented.')
    else:
        source_record = {
            'url': (f'https://api.openstreetmap.org/api/0.6/relation/'
                    f'{spec["root"]}/full'),
            'sha256': digest(source), 'bytes': source.stat().st_size,
            'attribution': OSM_ATTRIBUTION,
        }
        route_relations = versions
        note = ('The route overlay expands a pinned OpenStreetMap relation '
                'family. No straight route connectors are invented across gaps.')
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'routeRelations': route_relations, 'routeSources': [source_record],
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope and status'},
        'attribution': source_record['attribution'],
        'bufferMetres': BUFFER_METRES, 'bufferCRS': crs,
        'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': note,
    })
    start = snapped_point(display, *spec['start'][1:], crs)
    finish = snapped_point(display, *spec['finish'][1:], crs)
    middle = route_middle(display)
    destinations = {
        'start': (spec['start'][0], start.x, start.y),
        'middle': (spec['label'], middle.x, middle.y),
        'finish': (spec['finish'][0], finish.x, finish.y),
    }
    base, _default_zone = SOURCE_PROFILES[spec['source']]
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': bundle_name(slug),
        'family': spec['family'], 'zone': zone,
        'bounds': list(corridor.bounds), 'date': SNAPSHOT,
        'sources': [spec['source']], 'base': base,
        'cache': 'global-gap-maps-inputs',
        'terrain_cache': 'global-gap-maps-inputs',
        'language': spec['language'], 'glyphs': spec['glyphs'],
        'coverage': (f'The complete mapped {spec["label"]}, with 10 km of '
                     'offline topographic coverage on each side of every '
                     'formally mapped line.'),
        'destinations': destinations, 'inspection': [], 'ice': True,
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
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': spec['label'],
        'boundaryAttribution': source_record['attribution'],
        'garminUseSourceOutline': True, 'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True, 'requireSummitFeatures': True,
        'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'],
                         'island': [middle.x, middle.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'projectedCRS': crs, 'gridCRS': crs,
        'gridName': (f'WGS 84 / UTM zone {zone}'
                     f'{"S" if crs.startswith("EPSG:327") else "N"}'),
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


def fetch_boundary(slug, relation):
    BOUNDARY_SOURCES.mkdir(parents=True, exist_ok=True)
    path = BOUNDARY_SOURCES / f'{slug}.json'
    url = NOMINATIM + '?' + urlencode({
        'osm_ids': f'R{relation}', 'format': 'jsonv2', 'polygon_geojson': 1})
    if not path.exists():
        request = Request(url, headers={
            'User-Agent': 'OpenBareMap/2.0 (+https://appsbyonzy.dev)'})
        with urlopen(request, timeout=120) as response:
            path.write_bytes(response.read())
        time.sleep(1.05)
    rows = json.loads(path.read_text())
    if (len(rows) != 1 or rows[0].get('osm_type') != 'relation'
            or rows[0].get('osm_id') != relation):
        raise ValueError(f'{slug}: unexpected Nominatim boundary response')
    geometry = make_valid(shape(rows[0]['geojson']))
    if geometry.geom_type not in ('Polygon', 'MultiPolygon'):
        raise ValueError(f'{slug}: boundary is not polygonal')
    return geometry, url, path


def prepare_area(slug, spec):
    anchors = {key: (lon, lat) for key, (_name, lon, lat)
               in spec['destinations'].items()}
    anchor_line = LineString(anchors.values())
    zone, crs = metric_crs(anchor_line)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    if spec['relation']:
        focus, source_url, source_path = fetch_boundary(slug, spec['relation'])
        attribution = OSM_ATTRIBUTION
        source_kind = 'osm-protected-area-relation'
        source_sha = digest(source_path)
        note = 'Protected-area relation geometry retrieved through Nominatim.'
    else:
        focus_metric = transform(anchor_line, project, interleaved=False).buffer(
            5_000, quad_segs=16)
        focus = transform(focus_metric, unproject, interleaved=False)
        source_url = spec['reference']
        source_path = None
        source_sha = None
        attribution = 'OpenBareMap focus area based on named mountain anchors'
        source_kind = 'named-mountain-focus-area'
        note = ('Illustrative central Cordillera Real focus footprint; it is '
                'not represented as a statutory protected-area boundary.')
    focus_metric = transform(focus, project, interleaved=False)
    coverage_metric = focus_metric.buffer(spec['bufferKm'] * 1000, quad_segs=16)
    for lon, lat in anchors.values():
        point = Point(*Transformer.from_crs(4326, crs, always_xy=True).transform(lon, lat))
        if not coverage_metric.covers(point):
            coverage_metric = unary_union([coverage_metric, point.buffer(6000)])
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
        'source': source_url, 'sourceKind': source_kind,
        'relationId': spec['relation'], 'sourceSHA256': source_sha,
        'attribution': attribution, 'reference': spec['reference'],
        'note': note, 'bufferMetres': spec['bufferKm'] * 1000,
        'bufferCRS': crs, 'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'coverageSquareKilometres': round(coverage_metric.area / 1e6, 1),
        'outputs': {name: digest(directory / name) for name in files},
    })
    base, _default_zone = SOURCE_PROFILES[spec['source']]
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': bundle_name(slug),
        'family': spec['family'], 'zone': zone,
        'bounds': list(coverage.bounds), 'date': SNAPSHOT,
        'sources': [spec['source']], 'base': base,
        'cache': 'global-gap-maps-inputs',
        'terrain_cache': 'global-gap-maps-inputs',
        'language': spec['language'], 'glyphs': spec['glyphs'],
        'coverage': spec['coverage'], 'destinations': spec['destinations'],
        'inspection': [], 'ice': True,
        'ice_note': ('Glacier and permanent-snow polygons in the locked '
                     'OpenStreetMap source are included and audit-counted.'),
    })
    path = directory / 'region.json'
    profile = json.loads(path.read_text())
    xmin, ymin, xmax, ymax = coverage_metric.bounds
    centre = coverage.representative_point()
    profile.update({
        'country': spec['country'], 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'coverageBoundary': True,
        'coverageBoundaryLabel': 'Map coverage limit',
        'boundaryAttribution': attribution, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': True,
        'overviewLandAnchors': {'mountain area': [centre.x, centre.y]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'projectedCRS': crs, 'gridCRS': crs,
        'gridName': (f'WGS 84 / UTM zone {zone}'
                     f'{"S" if crs.startswith("EPSG:327") else "N"}'),
        'gridExtent': [floor(xmin / 10_000) * 10_000,
                       ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000,
                       ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': [
            'water_name', 'station', 'railway', 'ferry', 'cycling_route',
            'island_name', 'boundary', 'hiking_route', 'natural_line'],
    })
    write(path, profile)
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
    if tuple(EDITIONS) != GLOBAL_GAP_MAPS:
        raise ValueError('Global gap specifications and registry differ')
    for slug, spec in EDITIONS.items():
        if spec['kind'] == 'route':
            prepare_route(slug, spec)
        else:
            prepare_area(slug, spec)
    prepare_offline_glyphs()
    register()
    print('Prepared eight global gap editions with Garmin families 5276–5283.')


if __name__ == '__main__':
    main()
