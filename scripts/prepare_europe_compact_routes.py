#!/usr/bin/env python3
"""Prepare the licence-cleared compact European route wave."""

from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, transform, union_all
from shapely.geometry import mapping, shape
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from regions import EUROPE_COMPACT_ROUTES
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-19'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/europe-compact-routes'
ROUTE_SOURCES = WORK / 'route-sources'
SOURCE = ROUTE_SOURCES / 'mullerthal-trail.geojson'
SOURCE_URL = 'https://data.geoportail.lu/mymaps?category=7&format=geojson'
DATASET_URL = (
    'https://data.public.lu/en/datasets/'
    'sentiers-de-randonnee-mullerthal-trail/'
)
REFERENCE = (
    'https://www.mullerthal.lu/discover-the-mullerthal-region/'
    'hiking/mullerthal-trail'
)
ROUTE_NAMES = (
    'Mullerthal_Trail : Route 1',
    'Mullerthal_Trail : Route 2',
    'Mullerthal_Trail : Route 3',
)
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÂÄÆÇÉÈÊËÎÏÔÖŒÙÛÜŸàâäæçéèêëîïôöœùûüÿ'
    'ÁÍÓÚáíóúËë’'
)
ANCHORS = (
    ('Echternach', 6.421, 49.812),
    ('Rosport', 6.505, 49.806),
    ('Berdorf', 6.350, 49.821),
    ('Müllerthal', 6.311, 49.790),
    ('Beaufort', 6.286, 49.834),
    ('Larochette', 6.219, 49.786),
)


def feature_collection(features):
    return {
        'type': 'FeatureCollection',
        'features': [
            {
                'type': 'Feature',
                'properties': {'name': name},
                'geometry': mapping(geometry),
            }
            for name, geometry in features
        ],
    }


def source_routes():
    if not SOURCE.is_file():
        raise FileNotFoundError(
            f'Missing pinned Mullerthal source. Download {SOURCE_URL} to {SOURCE}'
        )
    document = json.loads(SOURCE.read_text())
    by_name = {
        feature.get('properties', {}).get('name'): feature
        for feature in document.get('features', ())
    }
    missing = set(ROUTE_NAMES) - set(by_name)
    if missing:
        raise ValueError(f'Mullerthal source omits official loops: {sorted(missing)}')
    return [(name.rsplit(' ', 2)[-2] + ' ' + name.rsplit(' ', 1)[-1],
             shape(by_name[name]['geometry'])) for name in ROUTE_NAMES], document


def prepare_mullerthal():
    routes, document = source_routes()
    crs = 'EPSG:32632'
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric_routes = [
        (name, transform(route, project, interleaved=False).simplify(
            5, preserve_topology=True))
        for name, route in routes
    ]
    lengths = {name: route.length / 1000 for name, route in metric_routes}
    if any(not 30 < length < 45 for length in lengths.values()):
        raise ValueError(f'Unexpected Mullerthal loop lengths: {lengths}')
    metric_union = union_all([route for _name, route in metric_routes])
    total = sum(route.length for _name, route in metric_routes) / 1000
    if not 110 < total < 116:
        raise ValueError(f'Unexpected Mullerthal total length: {total:.2f} km')
    corridor_metric = metric_union.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = [
        (name, transform(route, unproject, interleaved=False))
        for name, route in metric_routes
    ]
    directory = ROOT / 'regions/mullerthal-trail'
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection(display))
    write(directory / 'coverage.geojson', feature_collection((
        ('10 km map coverage limit', corridor),
    )))
    write(directory / 'coverage-mask.geojson', feature_collection((
        ('Outside map coverage', box(-180, -85, 180, 85).difference(corridor)),
    )))
    write(directory / 'park-boundary.geojson', {
        'type': 'FeatureCollection', 'features': [],
    })

    all_names = sorted(
        feature.get('properties', {}).get('name')
        for feature in document.get('features', ())
        if feature.get('properties', {}).get('name')
    )
    excluded = sorted(set(all_names) - set(ROUTE_NAMES))
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'routeRelations': {},
        'routeSources': [{
            'url': SOURCE_URL,
            'dataset': DATASET_URL,
            'path': str(SOURCE.relative_to(ROOT)),
            'sha256': digest(SOURCE),
            'bytes': SOURCE.stat().st_size,
            'attribution': 'Luxembourg Ministry of the Economy – Directorate-General for Tourism',
            'licence': 'CC0 1.0',
            'licenceURL': 'https://creativecommons.org/publicdomain/zero/1.0/',
            'updated': '2025-10-22',
        }],
        'reference': {
            'url': REFERENCE,
            'purpose': 'Official route scope, loop descriptions and status',
        },
        'attribution': (
            'Luxembourg Ministry of the Economy – Directorate-General for Tourism, CC0 1.0'
        ),
        'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs,
        'routeLengthKilometres': round(total, 2),
        'routeLengthsKilometres': {
            name: round(length, 2) for name, length in lengths.items()
        },
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'includedSourceFeatures': list(ROUTE_NAMES),
        'excludedSourceFeatures': excluded,
        'note': (
            'The canonical overlay retains the three official Mullerthal Trail loops as '
            'three separate features. Extra Tours are deliberately excluded. No straight '
            'connectors are invented between the loops.'
        ),
    })

    snapped = {}
    for index, (name, lon, lat) in enumerate(ANCHORS, 1):
        candidate = Point(*Transformer.from_crs(
            4326, crs, always_xy=True).transform(lon, lat))
        point = nearest_points(metric_union, candidate)[0]
        if point.distance(candidate) > 10_000:
            raise ValueError(f'Mullerthal route misses {name}')
        geographic = transform(point, unproject, interleaved=False)
        snapped[f'route-{index}'] = (name, geographic.x, geographic.y)
    longest = max((part for _name, part in metric_routes), key=lambda part: part.length)
    centre = transform(
        line_interpolate_point(longest, 0.5, normalized=True),
        unproject, interleaved=False,
    )

    prepare_profile('mullerthal-trail', {
        'label': 'Mullerthal Trail',
        'bundle': 'Mullerthal-Trail',
        'family': 5384,
        'zone': 32,
        'bounds': list(corridor.bounds),
        'date': SNAPSHOT,
        'sources': ['luxembourg'],
        'base': 'https://download.geofabrik.de/europe/',
        'cache': 'europe-compact-routes-inputs',
        'terrain_cache': 'europe-compact-routes-inputs',
        'language': 'lb',
        'glyphs': GLYPHS,
        'coverage': (
            'The complete 113 km Mullerthal Trail as three official loops around '
            'Echternach, Berdorf, Müllerthal, Beaufort and Larochette, with 10 km '
            'of offline topographic coverage on each side.'
        ),
        'destinations': snapped,
        'inspection': [],
        'ice': True,
        'ice_note': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap source '
            'are enabled and audit-counted; explicit zero results are retained.'
        ),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    profile.update({
        'country': 'Luxembourg',
        'projectedCRS': crs,
        'gridCRS': crs,
        'gridName': 'WGS 84 / UTM zone 32N',
        'gridSource': 'utm-grid',
        'gridExtent': [
            floor(xmin / 10_000) * 10_000,
            ceil(xmax / 10_000) * 10_000,
            floor(ymin / 10_000) * 10_000,
            ceil(ymax / 10_000) * 10_000,
        ],
        'clipSource': True,
        'clipBasemap': True,
        'ignoreSourceHeaderBounds': True,
        'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES,
        'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route',
        'routeOverlayLabel': 'Mullerthal Trail',
        'boundaryAttribution': (
            'Luxembourg Ministry of the Economy – Directorate-General for Tourism, CC0 1.0'
        ),
        'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True,
        'requireSummitFeatures': True,
        'overviewLandAnchors': {'route centre': [centre.x, centre.y]},
        'destinations': {**profile['destinations'], 'island': [centre.x, centre.y, 8]},
        'garminName': 'OpenBareMap Mullerthal Trail',
        'optionalBasemapLayers': [
            'water_name', 'station', 'railway', 'ferry', 'cycling_route',
            'island_name', 'boundary', 'hiking_route', 'natural_line',
        ],
    })
    write(profile_path, profile)
    print(
        'Mullerthal Trail: '
        + ', '.join(f'{name} {length:.1f} km' for name, length in lengths.items())
        + f'; {total:.1f} km total',
        flush=True,
    )


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    identity = {
        'familyId': 5384,
        'productId': 1,
        'tileStartId': 53_840_001,
        'tileEndId': 53_849_999,
    }
    if identities.get('mullerthal-trail', identity) != identity or any(
            slug != 'mullerthal-trail' and row['familyId'] == 5384
            for slug, row in identities.items()):
        raise ValueError('Garmin family ID 5384 is in use')
    identities['mullerthal-trail'] = identity
    write(identities_path, identities)

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    previews['mullerthal-trail'] = {
        'id': 'mullerthal-trail',
        'label': 'Mullerthal Trail',
        'url': preview_url('mullerthal-trail'),
    }
    write(previews_path, list(previews.values()))
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    target = next(row['regions'] for row in groups if row['label'] == 'Western Europe')
    if 'mullerthal-trail' not in target:
        target.append('mullerthal-trail')
    write(groups_path, groups)


def main():
    if EUROPE_COMPACT_ROUTES != ('mullerthal-trail',):
        raise ValueError('Compact European route registry differs')
    prepare_mullerthal()
    register()
    print('Prepared Mullerthal Trail with Garmin family 5384.')


if __name__ == '__main__':
    main()
