#!/usr/bin/env python3
"""Prepare the North Country, Superior Hiking and original IAT route sets."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, MultiLineString, mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import NORTH_AMERICAN_ROUTE_WAVE
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-20'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/north-american-route-wave'
ROUTE_SOURCES = WORK / 'route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÂÄÆÇÉÈÊËÎÏÔÖŒÙÛÜŸàâäæçéèêëîïôöœùûüÿ’')
US_BASE = 'https://download.geofabrik.de/north-america/us/'
CANADA_BASE = 'https://download.geofabrik.de/north-america/canada/'

NCT_ROOT = 8808051
NCT_RELATIONS = {
    'nd': 13334245, 'mn': 11140514, 'wi': 11140512, 'mi': 11140515,
    'oh': 11140513, 'pa': 11491081, 'ny': 11140000, 'vt': 8417747,
}
SHT_ROOT = 1612587
IAT_NB_ROOT = 6544824
IAT_QC_ROOT = 9318808
IAT_QC_INLAND = (11295376, 11295264, 11267819, 9318733)
IAT_QC_COAST = (9318807, 9337473, 9337782)

NCT_REFERENCE = 'https://northcountrytrail.org/the-trail/hike-resources/'
SHT_REFERENCE = 'https://superiorhiking.org/thru-hiking/'
IAT_REFERENCE = 'https://iat-sia.org/the-trail/'


SOURCE_PROFILES = {
    'north-dakota': {'sources': ('north-dakota',), 'base': US_BASE},
    'minnesota': {'sources': ('minnesota',), 'base': US_BASE},
    'wisconsin': {'sources': ('wisconsin',), 'base': US_BASE},
    'michigan': {'sources': ('michigan',), 'base': US_BASE},
    'ohio': {'sources': ('ohio',), 'base': US_BASE},
    'pennsylvania': {'sources': ('pennsylvania',), 'base': US_BASE},
    'new-york': {'sources': ('new-york',), 'base': US_BASE},
    'vermont': {'sources': ('vermont',), 'base': US_BASE},
    'maine': {'sources': ('maine',), 'base': US_BASE},
    'new-brunswick': {'sources': ('new-brunswick',), 'base': CANADA_BASE},
    'quebec': {'sources': ('quebec',), 'base': CANADA_BASE},
}


def edition(slug, label, route, family, source, country, start, finish,
            reference, geometry, *, relation_ids=(), summits=True):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'sourceProfile': source, 'country': country, 'start': start,
        'finish': finish, 'reference': reference, 'geometry': geometry,
        'relationIds': tuple(relation_ids), 'summits': summits,
    }


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition('north-country-trail-1-north-dakota',
            'North Country Trail 1/13 North Dakota', 'North Country Trail', 5450,
            'north-dakota', 'United States',
            ('Lake Sakakawea', -101.453, 47.520), ('Fargo', -96.716, 46.444),
            NCT_REFERENCE, ('relation', NCT_RELATIONS['nd']),
            relation_ids=(NCT_RELATIONS['nd'],), summits=False),
    edition('north-country-trail-2-minnesota-west',
            'North Country Trail 2/13 Western Minnesota', 'North Country Trail', 5451,
            'minnesota', 'United States',
            ('Fargo', -96.716, 46.444), ('Grand Rapids', -93.508, 47.243),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['mn'], -180, -90, -93.508, 90),
            relation_ids=(NCT_RELATIONS['mn'],), summits=False),
    edition('north-country-trail-3-minnesota-east',
            'North Country Trail 3/13 Eastern Minnesota', 'North Country Trail', 5452,
            'minnesota', 'United States',
            ('Grand Rapids', -93.508, 47.243), ('Jay Cooke', -92.292, 46.608),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['mn'], -93.508, -90, 180, 90),
            relation_ids=(NCT_RELATIONS['mn'],)),
    edition('north-country-trail-4-wisconsin',
            'North Country Trail 4/13 Wisconsin', 'North Country Trail', 5453,
            'wisconsin', 'United States',
            ('Minnesota border', -92.292, 46.608), ('Michigan border', -90.414, 46.557),
            NCT_REFERENCE, ('relation', NCT_RELATIONS['wi']),
            relation_ids=(NCT_RELATIONS['wi'],), summits=False),
    edition('north-country-trail-5-upper-michigan-west',
            'North Country Trail 5/13 Western Upper Michigan', 'North Country Trail', 5454,
            'michigan', 'United States',
            ('Wisconsin border', -90.414, 46.557), ('Marquette', -87.400, 46.550),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['mi'], -180, 45.7, -87.4, 90),
            relation_ids=(NCT_RELATIONS['mi'],)),
    edition('north-country-trail-6-upper-michigan-east',
            'North Country Trail 6/13 Eastern Upper Michigan', 'North Country Trail', 5455,
            'michigan', 'United States',
            ('Marquette', -87.400, 46.550), ('Mackinaw City', -84.732, 45.784),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['mi'], -87.4, 45.7, 180, 90),
            relation_ids=(NCT_RELATIONS['mi'],)),
    edition('north-country-trail-7-lower-michigan',
            'North Country Trail 7/13 Lower Michigan', 'North Country Trail', 5456,
            'michigan', 'United States',
            ('Mackinaw City', -84.732, 45.784), ('Ohio border', -84.428, 41.705),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['mi'], -180, -90, 180, 45.7),
            relation_ids=(NCT_RELATIONS['mi'],)),
    edition('north-country-trail-8-ohio-west',
            'North Country Trail 8/13 Western Ohio', 'North Country Trail', 5457,
            'ohio', 'United States',
            ('Michigan border', -84.428, 41.705), ('Central Ohio', -82.800, 40.400),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['oh'], -180, -90, -82.8, 90),
            relation_ids=(NCT_RELATIONS['oh'],), summits=False),
    edition('north-country-trail-9-ohio-east',
            'North Country Trail 9/13 Eastern Ohio', 'North Country Trail', 5458,
            'ohio', 'United States',
            ('Central Ohio', -82.800, 40.400), ('Pennsylvania border', -80.519, 40.775),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['oh'], -82.8, -90, 180, 90),
            relation_ids=(NCT_RELATIONS['oh'],), summits=False),
    edition('north-country-trail-10-pennsylvania',
            'North Country Trail 10/13 Pennsylvania', 'North Country Trail', 5459,
            'pennsylvania', 'United States',
            ('Ohio border', -80.519, 40.775), ('New York border', -78.898, 41.998),
            NCT_REFERENCE, ('relation', NCT_RELATIONS['pa']),
            relation_ids=(NCT_RELATIONS['pa'],)),
    edition('north-country-trail-11-new-york-west',
            'North Country Trail 11/13 Western New York', 'North Country Trail', 5460,
            'new-york', 'United States',
            ('Pennsylvania border', -78.898, 41.998), ('Rome', -75.450, 43.200),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['ny'], -180, -90, -75.45, 90),
            relation_ids=(NCT_RELATIONS['ny'],)),
    edition('north-country-trail-12-new-york-east',
            'North Country Trail 12/13 Eastern New York', 'North Country Trail', 5461,
            'new-york', 'United States',
            ('Rome', -75.450, 43.200), ('Vermont border', -73.423, 44.033),
            NCT_REFERENCE, ('clip', NCT_RELATIONS['ny'], -75.45, -90, 180, 90),
            relation_ids=(NCT_RELATIONS['ny'],)),
    edition('north-country-trail-13-vermont',
            'North Country Trail 13/13 Vermont', 'North Country Trail', 5462,
            'vermont', 'United States',
            ('New York border', -73.423, 44.033), ('Appalachian Trail', -72.839, 43.675),
            NCT_REFERENCE, ('relation', NCT_RELATIONS['vt']),
            relation_ids=(NCT_RELATIONS['vt'],)),
    edition('superior-hiking-trail-1-southern-terminus-two-harbors',
            'Superior Hiking Trail 1/2 Southern Terminus–Two Harbors',
            'Superior Hiking Trail', 5463, 'minnesota', 'United States',
            ('Southern Terminus', -92.292, 46.608), ('Two Harbors', -91.670, 47.023),
            SHT_REFERENCE, ('clip', SHT_ROOT, -180, -90, -91.67, 90),
            relation_ids=(SHT_ROOT,)),
    edition('superior-hiking-trail-2-two-harbors-270-overlook',
            'Superior Hiking Trail 2/2 Two Harbors–270° Overlook',
            'Superior Hiking Trail', 5464, 'minnesota', 'United States',
            ('Two Harbors', -91.670, 47.023), ('270° Overlook', -89.934, 47.999),
            SHT_REFERENCE, ('clip', SHT_ROOT, -91.67, -90, 180, 90),
            relation_ids=(SHT_ROOT,)),
    edition('international-appalachian-trail-1-maine',
            'International Appalachian Trail 1/4 Maine',
            'International Appalachian Trail', 5465, 'maine', 'United States',
            ('Katahdin Loop Road', -68.760, 45.915), ('Fort Fairfield', -67.789, 46.765),
            'https://www.maineiat.org/the-trail/maps-and-guides/',
            ('clip', IAT_NB_ROOT, -180, -90, 180, 46.7655),
            relation_ids=(IAT_NB_ROOT,)),
    edition('international-appalachian-trail-2-new-brunswick',
            'International Appalachian Trail 2/4 New Brunswick',
            'International Appalachian Trail', 5466, 'new-brunswick', 'Canada',
            ('Fort Fairfield', -67.789, 46.765), ('Flatlands / Matapédia', -66.923, 47.983),
            'https://tourismnewbrunswick.ca/listing/international-appalachian-trail-tide-head-perth-andover',
            ('clip', IAT_NB_ROOT, -180, 46.7645, 180, 90),
            relation_ids=(IAT_NB_ROOT,), summits=False),
    edition('international-appalachian-trail-3-quebec-inland',
            'International Appalachian Trail 3/4 Québec Inland',
            'International Appalachian Trail', 5467, 'quebec', 'Canada',
            ('Matapédia', -66.923, 47.983), ('Mont-Saint-Pierre', -65.800, 49.200),
            'https://www.sia-iat.com/', ('relations', *IAT_QC_INLAND),
            relation_ids=IAT_QC_INLAND),
    edition('international-appalachian-trail-4-quebec-coast',
            'International Appalachian Trail 4/4 Québec Coast',
            'International Appalachian Trail', 5468, 'quebec', 'Canada',
            ('Mont-Saint-Pierre', -65.800, 49.200), ('Cap Gaspé', -64.162, 48.751),
            'https://www.sia-iat.com/', ('relations', *IAT_QC_COAST),
            relation_ids=IAT_QC_COAST),
))


def lineal(geometry):
    if geometry.is_empty:
        return MultiLineString()
    if geometry.geom_type == 'LineString':
        return geometry
    if geometry.geom_type == 'MultiLineString':
        return geometry
    lines = []
    for part in geometry.geoms:
        selected = lineal(part)
        if selected.geom_type == 'LineString':
            lines.append(selected)
        elif selected.geom_type == 'MultiLineString':
            lines.extend(selected.geoms)
    return line_merge(union_all(lines)) if lines else MultiLineString()


def select_geometry(specification, resolved):
    kind, *arguments = specification
    if kind == 'relation':
        return resolved[arguments[0]][0]
    if kind == 'relations':
        return line_merge(union_all([resolved[identifier][0] for identifier in arguments]))
    if kind == 'clip':
        identifier, west, south, east, north = arguments
        return lineal(resolved[identifier][0].intersection(box(west, south, east, north)))
    raise ValueError(f'Unsupported geometry selector: {kind}')


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    return zone, f'EPSG:{32600 + zone}'


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name}, 'geometry': mapping(geometry),
    }]}


def snap(geometry, row, crs):
    name, longitude, latitude = row
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False)
    point = nearest_points(metric, Point(*forward(longitude, latitude)))[0]
    geographic = transform(point, reverse, interleaved=False)
    return name, geographic.x, geographic.y


def prepare(slug, spec, geometry, versions, source_path):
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
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'sectionRelations': list(spec['relationIds']), 'routeRelations': versions,
        'routeSources': [{
            'url': f'https://api.openstreetmap.org/api/0.6/relation/{source_path.stem}/full',
            'path': str(source_path.relative_to(ROOT)), 'sha256': digest(source_path),
            'bytes': source_path.stat().st_size, 'attribution': OSM_ATTRIBUTION,
        }],
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope, status and termini'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('Pinned OpenStreetMap relation geometry was checked against the '
                 'linked route authority. Mapped gaps and formal alternatives are '
                 'preserved; no straight connectors are invented.'),
    })

    start = snap(display, spec['start'], crs)
    finish = snap(display, spec['finish'], crs)
    parts = display.geoms if display.geom_type == 'MultiLineString' else [display]
    longest = max(parts, key=lambda item: item.length)
    middle = line_interpolate_point(longest, 0.5, normalized=True)
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'],
        'bundle': '-'.join(part.capitalize() for part in slug.split('-')),
        'family': spec['family'], 'zone': zone, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(source['sources']), 'base': source['base'],
        'overrides': {}, 'cache': 'north-american-route-wave-inputs',
        'terrain_cache': 'north-american-route-wave-inputs',
        'language': 'en', 'glyphs': GLYPHS,
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic '
                     'coverage on each side of every formally mapped line.'),
        'destinations': {'start': start, 'finish': finish}, 'inspection': [],
        'ice': True,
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
        'requireSummitFeatures': spec['summits'], 'requireIndexContours': True,
        'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'], 'island': [middle.x, middle.y, 8]},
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
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    write(identities_path, identities)

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug, spec in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    write(previews_path, list(previews.values()))

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    north_america = next(group for group in groups if group['label'] == 'North America')
    north_america['regions'] = list(dict.fromkeys(
        (*north_america['regions'], *EDITIONS)))
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != NORTH_AMERICAN_ROUTE_WAVE:
        raise ValueError('North American route specifications and registry differ')
    source_ids = {
        NCT_ROOT: tuple(dict.fromkeys((NCT_ROOT, *NCT_RELATIONS.values()))),
        SHT_ROOT: (SHT_ROOT,),
        IAT_NB_ROOT: (IAT_NB_ROOT,),
        IAT_QC_ROOT: tuple(dict.fromkeys((IAT_QC_ROOT, *IAT_QC_INLAND, *IAT_QC_COAST))),
    }
    resolved = {}
    sources = {}
    for root, identifiers in source_ids.items():
        path = ROUTE_SOURCES / f'{root}.osm'
        sources[root] = path
        resolved[root] = relation_geometries(
            (path,), tuple((identifier, None) for identifier in identifiers))

    for slug, spec in EDITIONS.items():
        if spec['route'] == 'North Country Trail':
            root = NCT_ROOT
        elif spec['route'] == 'Superior Hiking Trail':
            root = SHT_ROOT
        elif spec['sourceProfile'] in {'maine', 'new-brunswick'}:
            root = IAT_NB_ROOT
        else:
            root = IAT_QC_ROOT
        geometry = select_geometry(spec['geometry'], resolved[root])
        versions = {
            key: value for identifier in spec['relationIds']
            for key, value in resolved[root][identifier][1].items()
        }
        prepare(slug, spec, geometry, versions, sources[root])
    register()
    print('Prepared 19 maps in three complete route sets with Garmin families 5450–5468.')


if __name__ == '__main__':
    main()
