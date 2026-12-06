#!/usr/bin/env python3
"""Build the national trail and Way overlay used by the Ireland map."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pyproj import Geod, Transformer
from shapely import force_2d, line_merge, transform, union_all
from shapely.geometry import mapping, shape

from openbaremap import ROOT, digest, write
from prepare_trekking_corridors import relation_geometry


SPORT_IRELAND_LAYER = (
    'https://services-eu1.arcgis.com/CltcWyRoZmdwaB7T/ArcGIS/rest/services/'
    'GetIrelandActiveTrailRoutes/FeatureServer/0'
)
SPORT_IRELAND_DATASET = 'https://data.gov.ie/dataset/getirelandactive_trailroutes'
SPORT_IRELAND_LICENCE = 'Creative Commons Attribution 4.0'
SPORT_IRELAND_LICENCE_URL = 'https://creativecommons.org/licenses/by/4.0/'
SPORT_IRELAND_WHERE = (
    "Registered='Yes' AND TrailType='Long Distance Waymarked Way'"
)
NORTHERN_IRELAND_ROUTES = {
    'Antrim Hills Way': (1120847,),
    'Causeway Coast Way': (1085994,),
    'Cuilcagh Way': (1017126,),
    'Lecale Way': (919106, 18269162),
    'Mourne Way': (917588,),
    'Moyle Way': (1120852,),
    'Newcastle Way': (1142625,),
    'Newry Canal Way': (1015887,),
    'Ring of Gullion Way': (1015851,),
    'Sliabh Beagh Way': (1017125,),
}
EXPECTED_SPORT_IRELAND_ROUTES = 45
EXPECTED_NI_WAYMARKED_WAYS = 10
SIMPLIFY_METRES = 5


def fetch_json(url):
    request = Request(url, headers={'User-Agent': 'OpenBareMap Ireland map builder'})
    with urlopen(request, timeout=90) as response:
        return response.read()


def metric_simplify(geometry):
    project = Transformer.from_crs(4326, 2157, always_xy=True).transform
    unproject = Transformer.from_crs(2157, 4326, always_xy=True).transform
    planar = transform(force_2d(geometry), project, interleaved=False)
    simplified = planar.simplify(SIMPLIFY_METRES, preserve_topology=True)
    return transform(simplified, unproject, interleaved=False)


def linear(geometry):
    if geometry.geom_type in {'LineString', 'MultiLineString'}:
        return geometry
    parts = [part for part in geometry.geoms
             if part.geom_type in {'LineString', 'MultiLineString'}]
    if not parts:
        raise ValueError('Route geometry contains no linework')
    return line_merge(union_all(parts))


def feature(name, kind, geometry, **properties):
    return {
        'type': 'Feature',
        'properties': {'name': name, 'kind': kind, **properties},
        'geometry': mapping(metric_simplify(linear(geometry))),
    }


def sport_ireland_routes():
    parameters = urlencode({
        'where': SPORT_IRELAND_WHERE,
        'outFields': ('Name,TrailID,LengthKm,Website,DataOwner,Registered,'
                      'TrailType,ManagementOrganisation'),
        'returnGeometry': 'true',
        'outSR': 4326,
        'resultRecordCount': 2000,
        'orderByFields': 'Name',
        'f': 'geojson',
    })
    url = SPORT_IRELAND_LAYER + '/query?' + parameters
    raw = fetch_json(url)
    source = json.loads(raw)
    routes = source.get('features', [])
    if len(routes) != EXPECTED_SPORT_IRELAND_ROUTES:
        raise ValueError(
            f'Expected {EXPECTED_SPORT_IRELAND_ROUTES} registered long-distance ways; '
            f'the official feed returned {len(routes)}'
        )
    names = [item['properties']['Name'] for item in routes]
    if len(names) != len(set(names)):
        raise ValueError('The Sport Ireland route names are not unique')
    return [
        feature(
            item['properties']['Name'],
            'Sport Ireland Long Distance Waymarked Way',
            shape(item['geometry']),
            jurisdiction='Ireland',
            trail_id=item['properties']['TrailID'],
            published_length_km=item['properties']['LengthKm'],
            website=item['properties']['Website'],
            management=item['properties']['ManagementOrganisation'],
        )
        for item in routes
    ], {
        'dataset_url': SPORT_IRELAND_DATASET,
        'licence': SPORT_IRELAND_LICENCE,
        'licence_url': SPORT_IRELAND_LICENCE_URL,
        'attribution': 'Sport Ireland',
        'url': url,
        'sha256': hashlib.sha256(raw).hexdigest(),
        'bytes': len(raw),
    }


def northern_ireland_routes():
    source_record = json.loads((ROOT / 'sources.lock.json').read_text())['osm']
    source = ROOT / source_record['path']
    if digest(source) != source_record['sha256']:
        raise ValueError('The pinned all-island OSM source changed')
    roots = [relation for relations in NORTHERN_IRELAND_ROUTES.values()
             for relation in relations]
    geometries = relation_geometry(source, roots)
    routes, versions = [], {}
    for name, relations in NORTHERN_IRELAND_ROUTES.items():
        route_parts = [geometries[relation][0] for relation in relations]
        route = line_merge(union_all(route_parts))
        nested_versions = {
            relation: version
            for root in relations
            for relation, version in geometries[root][1].items()
        }
        versions[name] = nested_versions
        routes.append(feature(
            name,
            'Northern Ireland Waymarked Way',
            route,
            jurisdiction='Northern Ireland',
            osm_relations=list(relations),
        ))
    waymarked = len(routes)
    if waymarked != EXPECTED_NI_WAYMARKED_WAYS:
        raise ValueError(f'Expected {EXPECTED_NI_WAYMARKED_WAYS} NI Waymarked Ways')
    return routes, {
        'path': source_record['path'],
        'url': source_record['url'],
        'snapshot_date': source_record['snapshot_date'],
        'sha256': source_record['sha256'],
        'relation_versions': versions,
    }


def prepare(output):
    output.mkdir(parents=True, exist_ok=True)
    sport_routes, sport_source = sport_ireland_routes()
    ni_routes, osm_source = northern_ireland_routes()
    features = sport_routes + ni_routes
    collection = {'type': 'FeatureCollection', 'features': features}
    route_path = output / 'national-trails.geojson'
    write(route_path, collection)
    geod = Geod(ellps='WGS84')
    kinds = {}
    length = 0
    for item in features:
        kind = item['properties']['kind']
        kinds[kind] = kinds.get(kind, 0) + 1
        length += geod.geometry_length(shape(item['geometry'])) / 1000
    metadata_raw = fetch_json(SPORT_IRELAND_LAYER + '?f=json')
    metadata = json.loads(metadata_raw)
    edited = metadata.get('editingInfo', {}).get('lastEditDate')
    write(output / 'national-trails-sources.json', {
        'format': 'openbaremap-ireland-national-trails-sources-v1',
        'created_at': datetime.now(timezone.utc).isoformat(),
        'output': {
            'path': route_path.name,
            'sha256': digest(route_path),
            'bytes': route_path.stat().st_size,
        },
        'sport_ireland': {
            **sport_source,
            'layer_metadata_url': SPORT_IRELAND_LAYER,
            'layer_metadata_sha256': hashlib.sha256(metadata_raw).hexdigest(),
            'layer_last_edit': datetime.fromtimestamp(edited / 1000, timezone.utc).isoformat()
            if edited else None,
            'licence_note': (
                'The ArcGIS layer metadata leaves copyright blank; the data.gov.ie dataset '
                'record explicitly publishes this FeatureServer under CC BY 4.0.'
            ),
        },
        'openstreetmap': osm_source,
    })
    write(output / 'national-trails-summary.json', {
        'format': 'openbaremap-ireland-national-trails-v1',
        'feature_count': len(features),
        'counts_by_kind': kinds,
        'route_names_by_kind': {
            kind: sorted(item['properties']['name'] for item in features
                         if item['properties']['kind'] == kind)
            for kind in sorted(kinds)
        },
        'simplification_metres': SIMPLIFY_METRES,
        'display_geometry_length_km': round(length, 1),
        'scope_note': (
            'The composite Ulster Way is excluded because its OSM relation includes '
            'unwaymarked link sections; its ten named Northern Ireland Waymarked Ways '
            'are included individually.'
        ),
        'publication_ready': True,
    })
    print(json.dumps(json.loads((output / 'national-trails-summary.json').read_text()), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT)
    prepare(parser.parse_args().output)
