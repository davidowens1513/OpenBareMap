#!/usr/bin/env python3
"""Prepare five complete UK and Irish long-distance trail editions."""

from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path

from pyproj import Transformer
from shapely import Point, box, line_merge, transform, union_all
from shapely.geometry import mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_trekking_corridors import relation_geometry
from regions import UK_IRELAND_TRAILS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-05'
CACHE = 'uk-ireland-national-parks-inputs'
GB = 'https://download.geofabrik.de/europe/united-kingdom/'
IE = 'https://download.geofabrik.de/europe/ireland-and-northern-ireland/'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
BUFFER_METRES = 10_000


def trail(label, bundle, family, source, relation, coverage, reference, inspection, stops):
    country = 'Ireland' if source == 'ireland-and-northern-ireland' else {
        'england': 'England', 'scotland': 'Scotland',
    }[source]
    return {
        'label': label, 'bundle': bundle, 'family': family, 'source': source,
        'relation': relation, 'country': country, 'coverage': coverage,
        'reference': reference, 'inspection': inspection, 'stops': stops,
        'base': IE if country == 'Ireland' else GB + source + '/',
    }


EDITIONS = {
    'south-west-coast-path': trail(
        'South West Coast Path', 'South-West-Coast-Path', 5038, 'england', 2376086,
        'The complete South West Coast Path from Minehead to South Haven Point, including its mapped alternatives, in a 10 km route corridor.',
        'https://www.southwestcoastpath.org.uk/walk-coast-path/south-west-coast-path-national-trail/',
        ['Plymouth', 'St Ives'],
        {'minehead': ('Minehead', -3.475, 51.205), 'st-ives': ('St Ives', -5.480, 50.211),
         'plymouth': ('Plymouth', -4.142, 50.371), 'weymouth': ('Weymouth', -2.454, 50.610),
         'south-haven': ('South Haven Point', -1.948, 50.674)}),
    'west-highland-way': trail(
        'West Highland Way', 'West-Highland-Way', 5039, 'scotland', 16287,
        'The complete West Highland Way from Milngavie to Fort William via Loch Lomond, Rannoch Moor and Glen Coe, in a 10 km route corridor.',
        'https://www.westhighlandway.org/the-route/', ['Fort William', 'Milngavie'],
        {'milngavie': ('Milngavie', -4.316, 55.941), 'balmaha': ('Balmaha', -4.540, 56.085),
         'tindrum': ('Tyndrum', -4.713, 56.434), 'kinlochleven': ('Kinlochleven', -4.962, 56.714),
         'fort-william': ('Fort William', -5.105, 56.817)}),
    'kerry-way': trail(
        'Kerry Way', 'Kerry-Way', 5040, 'ireland-and-northern-ireland', 183744,
        'The complete Kerry Way circuit from Killarney through Glenbeigh, Cahersiveen, Waterville and Kenmare, in a 10 km route corridor.',
        'https://kerryway.ie/', ['Killarney', 'Kenmare'],
        {'killarney': ('Killarney', -9.507, 52.059), 'glenbeigh': ('Glenbeigh', -9.939, 52.057),
         'waterville': ('Waterville', -10.173, 51.828), 'kenmare': ('Kenmare', -9.584, 51.881)}),
    'dingle-way': trail(
        'Dingle Way', 'Dingle-Way', 5041, 'ireland-and-northern-ireland', 21664,
        'The complete Dingle Way circuit from Tralee around Corca Dhuibhne via Dingle, Dunquin and Castlegregory, in a 10 km route corridor.',
        'https://www.sportireland.ie/outdoors/walking/trails/dingle-way', ['Tralee', 'Dingle'],
        {'tralee': ('Tralee', -9.704, 52.267), 'dingle': ('Dingle', -10.270, 52.140),
         'dunquin': ('Dunquin', -10.456, 52.132), 'castlegregory': ('Castlegregory', -10.020, 52.257)}),
    'wicklow-way': trail(
        'Wicklow Way', 'Wicklow-Way', 5042, 'ireland-and-northern-ireland', 2740,
        'The complete Wicklow Way from Marlay Park to Clonegal through the Dublin and Wicklow Mountains, in a 10 km route corridor.',
        'https://www.sportireland.ie/outdoors/walking/trails/wicklow-way', ['Glendalough'],
        {'marlay': ('Marlay Park', -6.268, 53.278), 'glendalough': ('Glendalough', -6.327, 53.011),
         'glenmalure': ('Glenmalure', -6.400, 52.955), 'clonegal': ('Clonegal', -6.645, 52.691)}),
}

GROUPS = {'ireland-british-isles': ('Ireland & British Isles', tuple(EDITIONS))}
COUNTRIES = {slug: spec['country'] for slug, spec in EDITIONS.items()}


def fc(name, geometry):
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {'name': name}, 'geometry': mapping(geometry)},
    ]}


def prepare(slug, spec, route, versions, source_path):
    crs = 'EPSG:2157' if spec['country'] == 'Ireland' else 'EPSG:27700'
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(route, project, interleaved=False)
    if metric.length < 100_000:
        raise ValueError(f'{slug}: route is implausibly short')
    for key, (name, lon, lat) in spec['stops'].items():
        distance = metric.distance(Point(project(lon, lat)))
        if distance > 5_000:
            raise ValueError(f'{slug}: route misses {name} by {distance / 1000:.1f} km')

    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = transform(metric.simplify(5, preserve_topology=True), unproject, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'camino-route.geojson', fc(spec['label'], display))
    write(directory / 'coverage.geojson', fc('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', fc('Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    part_lengths = sorted((part.length / 1000 for part in (
        [metric] if metric.geom_type == 'LineString' else metric.geoms
    )), reverse=True)
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'source': {
            'url': spec['base'] + source_path.name,
            'path': str(source_path.relative_to(ROOT)),
            'sha256': digest(source_path),
            'snapshotDate': SNAPSHOT,
        },
        'routeRelations': [spec['relation']], 'relationVersions': versions,
        'reference': {'url': spec['reference'], 'purpose': 'Published route scope and principal destinations'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES, 'bufferCRS': crs,
        'routeLengthKilometres': round(metric.length / 1000, 2),
        'routeComponentLengthsKilometres': [round(length, 2) for length in part_lengths],
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'camino-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': 'The route overlay expands the complete pinned OpenStreetMap relation, including mapped alternatives. No straight connectors are invented.',
    })

    bounds = list(corridor.bounds)
    west, south, east, north = bounds
    zone = 29 if west < -6 else 30
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'], 'family': spec['family'],
        'zone': zone, 'bounds': bounds, 'date': SNAPSHOT, 'sources': [spec['source']],
        'base': spec['base'], 'cache': CACHE, 'terrain_cache': CACHE, 'language': 'en',
        'coverage': spec['coverage'], 'destinations': spec['stops'], 'inspection': spec['inspection'],
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    centre = nearest_points(route, route.centroid)[0]
    profile.update({
        'projectedCRS': crs, 'gridCRS': crs,
        'gridName': 'Irish Transverse Mercator' if crs == 'EPSG:2157' else 'British National Grid',
        'gridSource': 'irish-grid' if crs == 'EPSG:2157' else 'british-grid',
        'gridExtent': [floor(xmin / 10000) * 10000, ceil(xmax / 10000) * 10000,
                       floor(ymin / 10000) * 10000, ceil(ymax / 10000) * 10000],
        'clipSource': True, 'clipBasemap': True, 'ignoreSourceHeaderBounds': True,
        'routeCorridor': True, 'routeBufferMetres': BUFFER_METRES,
        'coverageBoundary': True, 'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayLabel': spec['label'], 'boundaryAttribution': OSM_ATTRIBUTION,
        'garminUseSourceOutline': True, 'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True,
        'optionalBasemapLayers': ['station', 'railway', 'ferry', 'cycling_route', 'island_name',
                                  'boundary', 'hiking_route', 'natural_line'],
        'sourceCacheRegion': CACHE, 'terrainCacheRegion': CACHE,
        'destinations': {**profile['destinations'], 'island': [centre.x, centre.y, 7 if slug == 'south-west-coast-path' else 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
    })
    write(profile_path, profile)
    print(f'{spec["label"]}: {metric.length / 1000:,.1f} km displayed; {len(part_lengths)} connected component(s)', flush=True)


def main():
    if tuple(EDITIONS) != UK_IRELAND_TRAILS:
        raise ValueError('Trail specifications and registered order differ')
    by_source = {}
    for slug, spec in EDITIONS.items():
        by_source.setdefault(spec['source'], []).append((slug, spec))
    stamp = SNAPSHOT.replace('-', '')[2:]
    for source, rows in by_source.items():
        source_path = ROOT / 'data/regions' / CACHE / f'{source}-{stamp}.osm.pbf'
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        geometries = relation_geometry(source_path, [spec['relation'] for _, spec in rows])
        for slug, spec in rows:
            route, versions = geometries[spec['relation']]
            prepare(slug, spec, route, versions, source_path)

    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10000 + 9999, 'tileStartId': family * 10000 + 1}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin identity already assigned')
        identities[slug] = identity
    identities_path.write_text(json.dumps(identities, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    target = next(row for row in groups if row['label'] == 'Ireland & British Isles')
    target['regions'].extend(slug for slug in EDITIONS if slug not in target['regions'])
    groups_path.write_text(json.dumps(groups, ensure_ascii=False, indent=2) + '\n')
    catalogue_path = ROOT / 'config/preview-regions.json'
    catalogue = {row['id']: row for row in json.loads(catalogue_path.read_text())}
    for slug, spec in EDITIONS.items():
        catalogue[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    catalogue_path.write_text(json.dumps(list(catalogue.values()), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
