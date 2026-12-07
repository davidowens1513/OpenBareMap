#!/usr/bin/env python3
"""Prepare six complete British long-distance routes as eleven map editions."""

from datetime import datetime, timezone
import json
from math import ceil, floor

import osmium
from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, mapping

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_oceania_trails import split_route_axis
from regions import (BRITISH_LONG_ROUTES, OFFAS_DYKE_PATH, PENNINE_WAY,
                     SOUTHERN_UPLAND_WAY)
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-05'
CACHE = 'uk-ireland-national-parks-inputs'
GB = 'https://download.geofabrik.de/europe/united-kingdom/'
BUFFER_METRES = 10_000
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
INPUTS = {
    source: ROOT / 'data/regions' / CACHE / f'{source}-261205.osm.pbf'
    for source in ('england', 'wales', 'scotland')
}


def edition(label, bundle, family, country, sources, route, parent, coverage, reference,
            stops, inspection):
    return {
        'label': label, 'bundle': bundle, 'family': family, 'country': country,
        'sources': sources, 'route': route, 'parent': parent, 'coverage': coverage,
        'reference': reference, 'stops': stops, 'inspection': inspection,
    }


EDITIONS = {
    'hadrians-wall-path': edition(
        'Hadrian’s Wall Path', 'Hadrians-Wall-Path', 5079, 'England', ('england',),
        'Hadrian’s Wall Path', 38791,
        'The complete Hadrian’s Wall Path from Wallsend to Bowness-on-Solway, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/hadrians-wall-path-national-trail',
        (('Wallsend', -1.532, 54.988), ('Once Brewed', -2.390, 55.003),
         ('Carlisle', -2.934, 54.895), ('Bowness-on-Solway', -3.230, 54.953)),
        ('Carlisle', 'Wallsend')),
    'coast-to-coast-path-1-st-bees-shap': edition(
        'Coast to Coast Path 1/3 St Bees–Shap', 'Coast-to-Coast-Path-1-of-3-St-Bees-Shap',
        5080, 'England', ('england',), 'Coast to Coast Path', 12145,
        'The Coast to Coast Path from St Bees to Shap, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/coast-to-coast-path-national-trail',
        (('St Bees', -3.589, 54.491), ('Rosthwaite', -3.149, 54.523),
         ('Patterdale', -2.938, 54.535), ('Shap', -2.677, 54.531)), ('Keswick', 'Shap')),
    'coast-to-coast-path-2-shap-richmond': edition(
        'Coast to Coast Path 2/3 Shap–Richmond', 'Coast-to-Coast-Path-2-of-3-Shap-Richmond',
        5081, 'England', ('england',), 'Coast to Coast Path', 12145,
        'The Coast to Coast Path from Shap to Richmond, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/coast-to-coast-path-national-trail',
        (('Shap', -2.677, 54.531), ('Kirkby Stephen', -2.349, 54.472),
         ('Keld', -2.164, 54.405), ('Richmond', -1.737, 54.404)), ('Kirkby Stephen', 'Richmond')),
    'coast-to-coast-path-3-richmond-robin-hoods-bay': edition(
        'Coast to Coast Path 3/3 Richmond–Robin Hood’s Bay',
        'Coast-to-Coast-Path-3-of-3-Richmond-Robin-Hoods-Bay', 5082, 'England',
        ('england',), 'Coast to Coast Path', 12145,
        'The Coast to Coast Path from Richmond to Robin Hood’s Bay, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/coast-to-coast-path-national-trail',
        (('Richmond', -1.737, 54.404), ('Ingleby Cross', -1.299, 54.405),
         ('Grosmont', -0.724, 54.436), ('Robin Hood’s Bay', -0.534, 54.434)), ('Richmond', 'Whitby')),
    'pennine-way-1-edale-middleton': edition(
        'Pennine Way 1/2 Edale–Middleton-in-Teesdale',
        'Pennine-Way-1-of-2-Edale-Middleton-in-Teesdale', 5083,
        'England & Scotland', ('england', 'scotland'), 'Pennine Way', 4080347,
        'The Pennine Way from Edale to Middleton-in-Teesdale, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/pennine-way-national-trail',
        (('Edale', -1.817, 53.369), ('Hebden Bridge', -2.014, 53.741),
         ('Malham', -2.168, 54.061), ('Middleton-in-Teesdale', -2.078, 54.626)),
        ('Edale', 'Skipton')),
    'pennine-way-2-middleton-kirk-yetholm': edition(
        'Pennine Way 2/2 Middleton-in-Teesdale–Kirk Yetholm',
        'Pennine-Way-2-of-2-Middleton-in-Teesdale-Kirk-Yetholm', 5084,
        'England & Scotland', ('england', 'scotland'), 'Pennine Way', 4080347,
        'The Pennine Way from Middleton-in-Teesdale to Kirk Yetholm, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/pennine-way-national-trail',
        (('Middleton-in-Teesdale', -2.078, 54.626), ('Alston', -2.439, 54.810),
         ('Bellingham', -2.254, 55.145), ('Kirk Yetholm', -2.326, 55.546)),
        ('Alston', 'Kirk Yetholm')),
    'offas-dyke-path-1-chepstow-knighton': edition(
        'Offa’s Dyke Path 1/2 Chepstow–Knighton',
        'Offas-Dyke-Path-1-of-2-Chepstow-Knighton', 5085, 'England & Wales',
        ('england', 'wales'), 'Offa’s Dyke Path', 9649,
        'Offa’s Dyke Path from Chepstow to Knighton, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/offas-dyke-path-national-trail',
        (('Chepstow', -2.675, 51.641), ('Monmouth', -2.715, 51.812),
         ('Hay-on-Wye', -3.127, 52.075), ('Knighton', -3.047, 52.345)),
        ('Chepstow', 'Monmouth')),
    'offas-dyke-path-2-knighton-prestatyn': edition(
        'Offa’s Dyke Path 2/2 Knighton–Prestatyn',
        'Offas-Dyke-Path-2-of-2-Knighton-Prestatyn', 5086, 'England & Wales',
        ('england', 'wales'), 'Offa’s Dyke Path', 9649,
        'Offa’s Dyke Path from Knighton to Prestatyn, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/offas-dyke-path-national-trail',
        (('Knighton', -3.047, 52.345), ('Welshpool', -3.147, 52.660),
         ('Llangollen', -3.171, 52.969), ('Prestatyn', -3.407, 53.337)),
        ('Welshpool', 'Prestatyn')),
    'great-glen-way': edition(
        'Great Glen Way', 'Great-Glen-Way', 5087, 'Scotland', ('scotland',),
        'Great Glen Way', 126572,
        'The complete Great Glen Way from Fort William to Inverness, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.scotlandsgreattrails.com/trail/great-glen-way/',
        (('Fort William', -5.105, 56.817), ('Fort Augustus', -4.682, 57.144),
         ('Drumnadrochit', -4.480, 57.335), ('Inverness', -4.224, 57.477)),
        ('Fort William', 'Inverness')),
    'southern-upland-way-1-portpatrick-melrose': edition(
        'Southern Upland Way 1/2 Portpatrick–Melrose',
        'Southern-Upland-Way-1-of-2-Portpatrick-Melrose', 5088, 'Scotland',
        ('scotland',), 'Southern Upland Way', 4736666,
        'The Southern Upland Way from Portpatrick to Melrose, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.scotlandsgreattrails.com/trail/southern-upland-way/',
        (('Portpatrick', -5.117, 54.846), ('New Luce', -4.851, 55.004),
         ('Sanquhar', -3.922, 55.365), ('Melrose', -2.728, 55.599)),
        ('Portpatrick', 'Sanquhar')),
    'southern-upland-way-2-melrose-cockburnspath': edition(
        'Southern Upland Way 2/2 Melrose–Cockburnspath',
        'Southern-Upland-Way-2-of-2-Melrose-Cockburnspath', 5089, 'Scotland',
        ('scotland',), 'Southern Upland Way', 4736666,
        'The Southern Upland Way from Melrose to Cockburnspath, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.scotlandsgreattrails.com/trail/southern-upland-way/',
        (('Melrose', -2.728, 55.599), ('Lauder', -2.773, 55.719),
         ('Longformacus', -2.492, 55.806), ('Cockburnspath', -2.361, 55.933)),
        ('Melrose', 'Lauder')),
}

LEGACY_COAST_SECTIONS = (
    'coast-to-coast-path-1-st-bees-shap',
    'coast-to-coast-path-2-shap-richmond',
    'coast-to-coast-path-3-richmond-robin-hoods-bay',
)
EDITIONS = {
    'hadrians-wall-path': EDITIONS['hadrians-wall-path'],
    'coast-to-coast-path': edition(
        'Coast to Coast Path', 'Coast-to-Coast-Path', 5080, 'England', ('england',),
        'Coast to Coast Path', 12145,
        'The complete Coast to Coast Path from St Bees to Robin Hood’s Bay, with 10 km of offline topographic coverage on each side of the mapped route.',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/coast-to-coast-path-national-trail',
        (('St Bees', -3.589, 54.491), ('Rosthwaite', -3.149, 54.523),
         ('Shap', -2.677, 54.531), ('Kirkby Stephen', -2.349, 54.472),
         ('Richmond', -1.737, 54.404), ('Grosmont', -0.724, 54.436),
         ('Robin Hood’s Bay', -0.534, 54.434)), ('Kirkby Stephen', 'Richmond')),
    **{slug: spec for slug, spec in EDITIONS.items()
       if slug != 'hadrians-wall-path' and slug not in LEGACY_COAST_SECTIONS},
}

COUNTRIES = {slug: spec['country'] for slug, spec in EDITIONS.items()}
GROUPS = {'ireland-british-isles': ('Ireland & British Isles', tuple(EDITIONS))}


def relation_geometries(paths, roots):
    """Expand several nested relations with one relation/way/node pass per PBF."""
    relations = {}
    versions = {}
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        for relation in osmium.FileProcessor(str(path), osmium.osm.RELATION):
            if relation.id not in relations or relation.version > versions[relation.id]:
                relations[relation.id] = tuple((member.type, member.ref) for member in relation.members)
                versions[relation.id] = relation.version

    members = {}
    for root in roots:
        remaining, visited, ways = [root], set(), set()
        while remaining:
            identifier = remaining.pop()
            if identifier in visited:
                continue
            visited.add(identifier)
            if identifier not in relations:
                raise ValueError(f'Route relation {root} refers to missing relation {identifier}')
            for kind, reference in relations[identifier]:
                if kind == 'r':
                    remaining.append(reference)
                elif kind == 'w':
                    ways.add(reference)
        members[root] = (ways, visited)

    required_ways = set().union(*(row[0] for row in members.values()))
    ways = {}
    for path in paths:
        for way in osmium.FileProcessor(str(path), osmium.osm.WAY):
            if way.id in required_ways:
                ways[way.id] = tuple(node.ref for node in way.nodes)
    if missing := required_ways - set(ways):
        raise ValueError(f'Route relation graph is missing {len(missing)} ways')
    required_nodes = {node for refs in ways.values() for node in refs}
    nodes = {}
    for path in paths:
        for node in osmium.FileProcessor(str(path), osmium.osm.NODE):
            if node.id in required_nodes:
                nodes[node.id] = (node.location.lon, node.location.lat)
    if missing := required_nodes - set(nodes):
        raise ValueError(f'Route relation graph is missing {len(missing)} node coordinates')
    lines = {identifier: LineString(nodes[node] for node in refs)
             for identifier, refs in ways.items() if len(refs) > 1}
    return {
        root: (line_merge(union_all([lines[identifier] for identifier in way_ids])),
               {str(identifier): versions[identifier] for identifier in sorted(nested)})
        for root, (way_ids, nested) in members.items()
    }


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {'name': name}, 'geometry': mapping(geometry)},
    ]}


def prepare(slug, spec, route, versions):
    project = Transformer.from_crs(4326, 27700, always_xy=True).transform
    unproject = Transformer.from_crs(27700, 4326, always_xy=True).transform
    metric = transform(route, project, interleaved=False)
    if metric.length < 25_000:
        raise ValueError(f'{slug}: route is implausibly short')
    for name, lon, lat in spec['stops']:
        distance = metric.distance(Point(project(lon, lat)))
        if distance > 7_500:
            raise ValueError(f'{slug}: route misses {name} by {distance / 1000:.1f} km')
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = transform(metric.simplify(5, preserve_topology=True), unproject, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'camino-route.geojson', feature_collection(spec['route'], display))
    write(directory / 'coverage.geojson', feature_collection('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    source_rows = []
    for source in spec['sources']:
        path = INPUTS[source]
        source_rows.append({'url': f'{GB}{source}/{path.name}', 'path': str(path.relative_to(ROOT)),
                            'sha256': digest(path), 'snapshotDate': SNAPSHOT})
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(), 'sources': source_rows,
        'routeRelations': [spec['parent']], 'relationVersions': versions,
        'reference': {'url': spec['reference'], 'purpose': 'Official route scope and termini'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': 'EPSG:27700', 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'camino-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': 'The route overlay expands pinned OpenStreetMap route relations. No straight connectors are invented.',
    })

    stops = {name.lower().replace('’', '').replace("'", '').replace(' ', '-'): (name, lon, lat)
             for name, lon, lat in spec['stops']}
    bounds = list(corridor.bounds)
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'], 'family': spec['family'],
        'zone': 30, 'bounds': bounds, 'date': SNAPSHOT, 'sources': list(spec['sources']),
        'base': GB, 'cache': CACHE, 'terrain_cache': CACHE, 'language': 'en',
        'coverage': spec['coverage'], 'destinations': stops, 'inspection': list(spec['inspection']),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    longest = max(metric.geoms, key=lambda item: item.length) if metric.geom_type == 'MultiLineString' else metric
    centre_metric = line_interpolate_point(longest, 0.5, normalized=True)
    centre = transform(centre_metric, unproject, interleaved=False)
    profile.update({
        'projectedCRS': 'EPSG:27700', 'gridCRS': 'EPSG:27700',
        'gridName': 'British National Grid', 'gridSource': 'british-grid',
        'gridExtent': [floor(xmin / 10000) * 10000, ceil(xmax / 10000) * 10000,
                       floor(ymin / 10000) * 10000, ceil(ymax / 10000) * 10000],
        'clipSource': True, 'clipBasemap': True, 'ignoreSourceHeaderBounds': True,
        'routeCorridor': True, 'routeBufferMetres': BUFFER_METRES,
        'coverageBoundary': True, 'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayLabel': spec['route'], 'boundaryAttribution': OSM_ATTRIBUTION,
        'garminUseSourceOutline': True, 'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True, 'sourceCacheRegion': CACHE,
        'terrainCacheRegion': CACHE, 'overviewLandAnchors': {'route midpoint': [centre.x, centre.y]},
        'destinations': {**profile['destinations'], 'island': [centre.x, centre.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry', 'cycling_route',
                                  'island_name', 'boundary', 'hiking_route', 'natural_line'],
    })
    write(profile_path, profile)
    print(f'{spec["label"]}: {metric.length / 1000:,.1f} km', flush=True)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug in LEGACY_COAST_SECTIONS:
        identities.pop(slug, None)
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10000 + 9999, 'tileStartId': family * 10000 + 1}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    write(identities_path, identities)

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    target = next(row for row in groups if row['label'] == 'Ireland & British Isles')
    target['regions'] = [slug for slug in target['regions']
                         if slug not in LEGACY_COAST_SECTIONS and slug not in EDITIONS]
    target['regions'].extend(EDITIONS)
    write(groups_path, groups)
    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug in LEGACY_COAST_SECTIONS:
        previews.pop(slug, None)
    for slug, spec in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    write(previews_path, list(previews.values()))


def main():
    if tuple(EDITIONS) != BRITISH_LONG_ROUTES:
        raise ValueError('British long-route specifications and registered order differ')
    roots = {38791, 12145, 4080347, 9649, 126572, 4736666,
             50325, 4737027, 4736962}
    resolved = relation_geometries(INPUTS.values(), roots)
    routes = {
        'hadrians-wall-path': resolved[38791][0],
        'coast-to-coast-path': resolved[12145][0],
        'great-glen-way': resolved[126572][0],
        SOUTHERN_UPLAND_WAY[0]: resolved[50325][0],
        SOUTHERN_UPLAND_WAY[1]: line_merge(union_all((resolved[4737027][0], resolved[4736962][0]))),
    }
    routes.update(zip(PENNINE_WAY, split_route_axis(
        resolved[4080347][0], (('Edale', -1.817, 53.369),
                               ('Middleton-in-Teesdale', -2.078, 54.626),
                               ('Kirk Yetholm', -2.326, 55.546)), 'EPSG:27700')))
    routes.update(zip(OFFAS_DYKE_PATH, split_route_axis(
        resolved[9649][0], (('Chepstow', -2.675, 51.641), ('Knighton', -3.047, 52.345),
                            ('Prestatyn', -3.407, 53.337)), 'EPSG:27700')))
    for slug, spec in EDITIONS.items():
        prepare(slug, spec, routes[slug], resolved[spec['parent']][1])
    register()
    print('Prepared 11 British long-route editions with Garmin families 5079–5089.')


if __name__ == '__main__':
    main()
