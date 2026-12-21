#!/usr/bin/env python3
"""Prepare the five new maps that complete the first six regional priorities."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
import shutil

from pyproj import Transformer
from shapely import Point, box, transform, union_all
from shapely.geometry import mapping, shape

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from regions import REGIONAL_MAPS_FIRST_SIX_NEW
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-20'
WORK = ROOT / 'work/regional-maps-first-six'
BOUNDARY_SOURCES = WORK / 'boundary-sources'
SOURCE_CACHE = 'regional-maps-first-six-inputs'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÃÄÅÆÇÈÉÊËÍÎÏÑÓÔÕÖØÚÛÜÝàáâãäåæçèéêëíîïñóôõöøúûüýÿ’–')
YUSHAN_GLYPHS = GLYPHS + '玉山國家公園塔塔加排雲山莊主峰八通關東埔'


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    ('los-nevados-cocora', {
        'label': 'Los Nevados & Cocora', 'family': 5488,
        'country': 'Colombia', 'group': 'South America',
        'sourceProfile': 'colombia', 'relation': 911601, 'bufferKm': 8,
        'reference': ('https://www.parquesnacionales.gov.co/nuestros-parques/'
                      'parque-nacional-natural-los-nevados/'),
        'coverage': ('Los Nevados National Natural Park and the Cocora '
                     'approaches, including Ruiz, Santa Isabel, Tolima, '
                     'Laguna del Otún, Salento and Valle de Cocora. The park '
                     'uses reservations, sector-specific hours and scheduled '
                     'ecological closures; current park notices control access.'),
        'destinations': {
            'salento': ('Salento', -75.570, 4.637),
            'cocora': ('Valle de Cocora', -75.617, 4.638),
            'ruiz': ('Nevado del Ruiz', -75.324, 4.895),
            'santa-isabel': ('Nevado Santa Isabel', -75.370, 4.801),
            'otun': ('Laguna del Otún', -75.417, 4.772),
            'tolima': ('Nevado del Tolima', -75.330, 4.658),
        },
        'requiredIce': ['glacier'],
    }),
    ('nahuel-huapi-bariloche', {
        'label': 'Nahuel Huapi & Bariloche', 'family': 5489,
        'country': 'Argentina', 'group': 'South America',
        'sourceProfile': 'argentina-patagonia', 'relation': 11273411,
        'bufferKm': 8,
        'reference': ('https://www.argentina.gob.ar/parquesnacionales/'
                      'regionpatagonia/parque-nacional-nahuel-huapi/actividades'),
        'coverage': ('Nahuel Huapi National Park and Reserve around Bariloche, '
                     'Villa La Angostura, Villa Traful, Cerro Catedral, '
                     'Tronador and the principal lake and refuge approaches. '
                     'Trekking registration is mandatory; check authorised '
                     'trail conditions and park notices before setting out.'),
        'destinations': {
            'bariloche': ('Bariloche', -71.310, -41.133),
            'villa-la-angostura': ('Villa La Angostura', -71.646, -40.762),
            'villa-traful': ('Villa Traful', -71.406, -40.650),
            'puerto-blest': ('Puerto Blest', -71.812, -41.026),
            'cerro-catedral': ('Cerro Catedral', -71.449, -41.166),
            'tronador': ('Tronador', -71.885, -41.158),
        },
        'requiredIce': ['glacier'],
    }),
    ('langtang-gosainkunda-helambu', {
        'label': 'Langtang, Gosainkunda & Helambu', 'family': 5490,
        'country': 'Nepal', 'group': 'Asia & Africa',
        'sourceProfile': 'nepal', 'relation': 1268964, 'bufferKm': 8,
        'coverageMode': 'convex-destinations',
        'reference': 'https://ntb.gov.np/en/langtang',
        'coverage': ('The Langtang, Gosainkunda and Helambu mountain region, '
                     'from Syabrubesi and Kyanjin through Gosainkunda and '
                     'Tharepati to the southern Helambu approaches. Park '
                     'entry, TIMS and licensed-guide requirements apply to '
                     'relevant itineraries; check current Nepal Tourism Board rules.'),
        'destinations': {
            'syabrubesi': ('Syabrubesi', 85.147, 28.164),
            'kyanjin': ('Kyanjin Gompa', 85.559, 28.211),
            'gosainkunda': ('Gosainkunda', 85.415, 28.083),
            'tharepati': ('Tharepati', 85.545, 28.002),
            'helambu': ('Melamchi Ghyang', 85.548, 27.962),
            'sundarijal': ('Sundarijal', 85.421, 27.759),
        },
        'requiredIce': ['glacier', 'permanent_snow'],
    }),
    ('yushan-national-park', {
        'label': 'Yushan National Park', 'family': 5491,
        'country': 'Taiwan', 'group': 'Asia & Africa',
        'sourceProfile': 'taiwan', 'relation': 4091639, 'bufferKm': 6,
        'reference': 'https://www.ysnp.gov.tw/en',
        'coverage': ('Yushan National Park, including Tataka, Paiyun Lodge, '
                     'Yushan Main Peak, Batongguan and Dongpu. Protected and '
                     'restricted mountain routes require advance applications; '
                     'check the park trail-control service for live status.'),
        'destinations': {
            'tataka': ('Tataka', 120.888, 23.487),
            'paiyun': ('Paiyun Lodge', 120.944, 23.469),
            'main-peak': ('Yushan Main Peak', 120.957, 23.470),
            'batongguan': ('Batongguan', 121.025, 23.520),
            'dongpu': ('Dongpu', 120.891, 23.561),
        },
        'glyphs': YUSHAN_GLYPHS,
    }),
    ('mount-rinjani-lombok', {
        'label': 'Mount Rinjani, Lombok', 'family': 5492,
        'country': 'Indonesia', 'group': 'Asia & Africa',
        'sourceProfile': 'indonesia-nusa-tenggara', 'relation': 7734242,
        'bufferKm': 7,
        'reference': 'https://www.rinjaninationalpark.id/',
        'coverage': ('Mount Rinjani National Park on Lombok, including the '
                     'Sembalun, Senaru, Torean, Tetebatu and Aik Berik '
                     'approaches, Segara Anak and the summit ridge. Routes '
                     'have annual and incident-driven closures; use eRinjani '
                     'and current park notices before travel.'),
        'destinations': {
            'senaru': ('Senaru', 116.401, -8.299),
            'torean': ('Torean', 116.410, -8.321),
            'sembalun': ('Sembalun', 116.532, -8.363),
            'segara-anak': ('Segara Anak', 116.420, -8.405),
            'summit': ('Mount Rinjani', 116.457, -8.411),
            'tetebatu': ('Tetebatu', 116.419, -8.556),
            'aik-berik': ('Aik Berik', 116.309, -8.553),
        },
    }),
))


SOURCE_PROFILES = {
    'colombia': {
        'sources': ('colombia',),
        'base': 'https://download.geofabrik.de/south-america/',
        'overrides': {}, 'language': 'es'},
    'argentina-patagonia': {
        'sources': ('argentina',),
        'base': 'https://download.geofabrik.de/south-america/argentina/',
        'overrides': {},
        'language': 'es'},
    'nepal': {
        'sources': ('nepal',),
        'base': 'https://download.geofabrik.de/asia/',
        'overrides': {}, 'language': 'en'},
    'taiwan': {
        'sources': ('taiwan',),
        'base': 'https://download.geofabrik.de/asia/',
        'overrides': {}, 'language': 'zh'},
    'indonesia-nusa-tenggara': {
        'sources': ('nusa-tenggara',),
        'base': 'https://download.geofabrik.de/asia/indonesia/',
        'overrides': {},
        'language': 'id'},
}


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    south = geometry.centroid.y < 0
    return zone, f'EPSG:{32700 + zone if south else 32600 + zone}'


def boundary_geometry(slug, spec):
    source_path = BOUNDARY_SOURCES / f'{slug}.json'
    rows = json.loads(source_path.read_text())
    objects = spec.get('osmObjects') or [('relation', spec['relation'])]
    expected = {(kind, identifier) for kind, identifier in objects}
    actual = {(row.get('osm_type'), row.get('osm_id')) for row in rows}
    if len(rows) != len(objects) or actual != expected:
        raise ValueError(f'{slug}: unexpected boundary response')
    geometries = [shape(row['geojson']) for row in rows]
    if any(geometry.geom_type not in {'Polygon', 'MultiPolygon'}
           for geometry in geometries):
        raise ValueError(f'{slug}: boundary is not polygonal')
    geometry = union_all(geometries)
    if geometry.geom_type not in {'Polygon', 'MultiPolygon'}:
        raise ValueError(f'{slug}: boundary is not polygonal')
    return geometry, source_path


def prepare_area(slug, spec):
    focus, source_path = boundary_geometry(slug, spec)
    zone, crs = metric_crs(focus)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    focus_metric = transform(focus, project, interleaved=False)
    destination_points = [Point(*project(lon, lat))
                          for _name, lon, lat in spec['destinations'].values()]
    if spec.get('coverageMode') == 'convex-destinations':
        coverage_metric = union_all(
            [focus_metric, *destination_points]).convex_hull.buffer(
                spec['bufferKm'] * 1000, quad_segs=16)
    else:
        coverage_metric = focus_metric.buffer(
            spec['bufferKm'] * 1000, quad_segs=16)
        for point in destination_points:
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
    objects = spec.get('osmObjects') or [('relation', spec['relation'])]
    osm_ids = ','.join(('R' if kind == 'relation' else 'W') + str(identifier)
                       for kind, identifier in objects)
    write(directory / 'boundary-source.json', {
        'source': ('https://nominatim.openstreetmap.org/lookup?osm_ids='
                   f'{osm_ids}&format=jsonv2&polygon_geojson=1'),
        'sourceKind': 'osm-protected-area-object',
        'osmObjects': [{'type': kind, 'id': identifier}
                       for kind, identifier in objects],
        'sourceSHA256': digest(source_path),
        'attribution': OSM_ATTRIBUTION, 'reference': spec['reference'],
        'note': ('Protected-area relation geometry retrieved through Nominatim. '
                 'The coverage is a regional footprint, not a route overlay.'),
        'coverageMode': spec.get('coverageMode', 'boundary-buffer'),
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
        'cache': SOURCE_CACHE,
        'terrain_cache': SOURCE_CACHE,
        'language': source['language'], 'glyphs': spec.get('glyphs', GLYPHS),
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


def prepare_cjk_fonts():
    source = ROOT / 'regions/northern-japan-alps/fonts'
    target = ROOT / 'regions/yushan-national-park/fonts'
    if not (source / 'japanese-glyphs.lock.json').is_file():
        raise ValueError('Pinned full CJK glyph source is missing')
    shutil.copytree(source, target, dirs_exist_ok=True)


def main():
    if tuple(EDITIONS) != REGIONAL_MAPS_FIRST_SIX_NEW:
        raise ValueError('Regional map specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare_area(slug, spec)
    prepare_cjk_fonts()
    register()
    print('Prepared five regional maps with Garmin families 5488–5492.')


if __name__ == '__main__':
    main()
