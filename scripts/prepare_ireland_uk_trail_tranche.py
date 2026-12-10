#!/usr/bin/env python3
"""Prepare nine priority long-distance trail editions in Ireland and Britain."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
from urllib.parse import urlencode

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import GeometryCollection, mapping, shape
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import IRELAND_UK_TRAIL_TRANCHE
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-09'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/ireland-uk-trail-tranche'
ROUTE_SOURCES = WORK / 'route-sources'
SPORT_IRELAND_LAYER = (
    'https://services-eu1.arcgis.com/CltcWyRoZmdwaB7T/ArcGIS/rest/services/'
    'GetIrelandActiveTrailRoutes/FeatureServer/0'
)
SPORT_IRELAND_DATASET = 'https://data.gov.ie/dataset/getirelandactive_trailroutes'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
LATIN_GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÉÍÓÚÜàáéíóúüÇçÆæØøÅå’')
WELSH_GLYPHS = LATIN_GLYPHS + 'ÂâÊêÎîÔôÛûŴŵŶŷ'


def edition(label, family, source, country, reference, anchors, *, roots=(),
            trail_id=None, glyphs=LATIN_GLYPHS, summit_required=True,
            status_note=None):
    return {
        'label': label, 'family': family, 'source': source, 'country': country,
        'reference': reference, 'anchors': anchors, 'roots': roots,
        'trailId': trail_id, 'glyphs': glyphs,
        'summitRequired': summit_required, 'statusNote': status_note,
    }


EDITIONS = OrderedDict((item[0], item[1]) for item in (
    ('north-downs-way', edition(
        'North Downs Way', 5284, 'england', 'England',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/north-downs-way-national-trail',
        (('Farnham', -0.800, 51.214), ('Guildford', -0.571, 51.236),
         ('Dover', 1.313, 51.126)), roots=(1957110, 8127, 4078375))),
    ('speyside-way', edition(
        'Speyside Way', 5285, 'scotland', 'Scotland',
        'https://www.scotlandsgreattrails.com/trail/speyside-way/',
        (('Buckie', -2.963, 57.676), ('Aviemore', -3.828, 57.195),
         ('Newtonmore', -4.119, 57.065)), roots=(1026251,))),
    ('burren-way', edition(
        'Burren Way', 5286, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/burren-way',
        (('Lahinch', -9.346, 52.932), ('Doolin', -9.378, 53.016),
         ('Ballyvaughan', -9.150, 53.116), ('Corofin', -9.064, 52.945)),
        trail_id=7, status_note=(
            'Sport Ireland currently records temporary closures around the '
            'Cliffs of Moher. The map preserves the published route geometry; '
            'walkers must consult current official notices.'))),
    ('sheeps-head-way', edition(
        'Sheep’s Head Way', 5287, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/sheeps-head-way',
        (('Bantry', -9.452, 51.680), ('Kilcrohane', -9.706, 51.578),
         ('Drimoleague', -9.262, 51.660)), trail_id=29,
        status_note=(
            'Sport Ireland currently records a temporary forestry reroute. '
            'The map preserves the published route geometry; walkers must '
            'consult current official notices.'))),
    ('glyndwrs-way', edition(
        'Glyndŵr’s Way', 5288, 'wales', 'Wales',
        'https://www.nationaltrails.uk/en_GB/glyndwrs-way/',
        (('Knighton', -3.047, 52.345), ('Machynlleth', -3.850, 52.590),
         ('Welshpool', -3.147, 52.660)), roots=(77256,), glyphs=WELSH_GLYPHS)),
    ('peddars-way-norfolk-coast-path', edition(
        'Peddars Way & Norfolk Coast Path', 5289, 'england', 'England',
        'https://www.gov.uk/government/publications/visit-a-national-trail-in-england/peddars-way-and-norfolk-coast-path-national-trail',
        (('Knettishall Heath', 0.884, 52.380), ('Holme-next-the-Sea', 0.535, 52.962),
         ('Cromer', 1.301, 52.931)), roots=(77958, 77959),
        summit_required=False)),
    ('western-way-galway', edition(
        'Western Way 1/2 Galway', 5290, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/western-way-galway',
        (('Oughterard', -9.319, 53.429), ('Maam', -9.544, 53.522),
         ('Leenaun', -9.694, 53.596)), roots=(1828432,),
        status_note=(
            'Sport Ireland currently records a closed boardwalk section near '
            'Lackavrea. The map preserves the formally mapped route; walkers '
            'must consult current official notices.'))),
    ('western-way-mayo', edition(
        'Western Way 2/2 Mayo', 5291, 'ireland-and-northern-ireland', 'Ireland',
        'https://www.sportireland.ie/outdoors/walking/trails/western-way-mayo',
        (('Leenaun', -9.694, 53.596), ('Westport', -9.520, 53.800),
         ('Newport', -9.546, 53.886), ('Ballycastle', -9.372, 54.280)),
        trail_id=38)),
    ('causeway-coast-way', edition(
        'Causeway Coast Way', 5292, 'ireland-and-northern-ireland',
        'Northern Ireland',
        'https://causewaycoastandglens.gov.uk/see-do/sports-activities/walking',
        (('Portstewart', -6.715, 55.181), ('Giant’s Causeway', -6.512, 55.240),
         ('Ballycastle', -6.238, 55.204)), roots=(1085994,),
        summit_required=False)),
))

SOURCE_PROFILES = {
    'england': 'https://download.geofabrik.de/europe/united-kingdom/england/',
    'wales': 'https://download.geofabrik.de/europe/united-kingdom/wales/',
    'scotland': 'https://download.geofabrik.de/europe/united-kingdom/scotland/',
    'ireland-and-northern-ireland': (
        'https://download.geofabrik.de/europe/ireland-and-northern-ireland/'),
}


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


def linear(geometry):
    if geometry.geom_type in {'LineString', 'MultiLineString'}:
        return geometry
    if isinstance(geometry, GeometryCollection):
        parts = [part for part in geometry.geoms
                 if part.geom_type in {'LineString', 'MultiLineString'}]
        if parts:
            return line_merge(union_all(parts))
    raise ValueError(f'Route source is not linear: {geometry.geom_type}')


def route_geometry(slug, spec):
    if spec['trailId'] is not None:
        path = ROUTE_SOURCES / f'{slug}.geojson'
        source = json.loads(path.read_text())
        if len(source.get('features', ())) != 1:
            raise ValueError(f'{slug}: expected one Sport Ireland feature')
        geometry = linear(shape(source['features'][0]['geometry']))
        query = SPORT_IRELAND_LAYER + '/query?' + urlencode({
            'where': f'TrailID={spec["trailId"]}', 'outFields': '*',
            'returnGeometry': 'true', 'outSR': 4326, 'f': 'geojson',
        })
        record = {
            'url': query, 'dataset': SPORT_IRELAND_DATASET,
            'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
            'bytes': path.stat().st_size, 'trailId': spec['trailId'],
            'attribution': 'Sport Ireland', 'licence': 'CC BY 4.0',
            'licenceURL': 'https://creativecommons.org/licenses/by/4.0/',
        }
        return geometry, {}, [record], 'Sport Ireland, CC BY 4.0'

    paths = [ROUTE_SOURCES / f'{root}.osm' for root in spec['roots']]
    geometries = relation_geometries(paths, ((root, None) for root in spec['roots']))
    geometry = line_merge(union_all([
        geometries[root][0] for root in spec['roots']]))
    versions = {
        relation: version for root in spec['roots']
        for relation, version in geometries[root][1].items()
    }
    records = [{
        'url': f'https://api.openstreetmap.org/api/0.6/relation/{root}/full',
        'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
        'bytes': path.stat().st_size, 'rootRelation': root,
        'attribution': OSM_ATTRIBUTION,
    } for root, path in zip(spec['roots'], paths, strict=True)]
    return geometry, versions, records, OSM_ATTRIBUTION


def metric_crs(spec):
    if spec['country'] == 'Ireland':
        return 'EPSG:2157', 'Irish Transverse Mercator', 'irish-grid'
    return 'EPSG:27700', 'British National Grid', 'british-grid'


def prepare(slug, spec):
    route, versions, source_records, attribution = route_geometry(slug, spec)
    crs, grid_name, grid_source = metric_crs(spec)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(route, project, interleaved=False)
    if metric.length < 25_000:
        raise ValueError(f'{slug}: route is implausibly short')
    display_metric = metric.simplify(5, preserve_topology=True)
    corridor_metric = display_metric.buffer(BUFFER_METRES, quad_segs=16)
    display = transform(display_metric, unproject, interleaved=False)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection(spec['label'], display))
    write(directory / 'coverage.geojson', feature_collection(
        '10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson',
          {'type': 'FeatureCollection', 'features': []})

    snapped = {}
    for index, (name, lon, lat) in enumerate(spec['anchors']):
        candidate = Point(*Transformer.from_crs(
            4326, crs, always_xy=True).transform(lon, lat))
        point = nearest_points(display_metric, candidate)[0]
        distance = point.distance(candidate)
        if distance > 20_000:
            raise ValueError(f'{slug}: route misses {name} by {distance / 1000:.1f} km')
        geographic = transform(point, unproject, interleaved=False)
        snapped[f'route-{index + 1}'] = (name, geographic.x, geographic.y)
    parts = display.geoms if display.geom_type == 'MultiLineString' else [display]
    longest = max(parts, key=lambda item: item.length)
    centre = line_interpolate_point(longest, 0.5, normalized=True)

    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'routeRelations': versions, 'routeSources': source_records,
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope, status and termini'},
        'attribution': attribution, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'statusNote': spec['statusNote'],
        'note': ('The route overlay preserves every formally mapped line part. '
                 'No straight route connectors are invented across gaps.'),
    })

    west, south, east, north = corridor.bounds
    zone = 29 if west < -6 else 30
    bundle = '-'.join(part.capitalize() for part in slug.split('-'))
    sources = list(spec.get('sources', (spec['source'],)))
    base = spec.get('base', SOURCE_PROFILES[spec['source']])
    edition_profile = {
        'label': spec['label'], 'bundle': bundle, 'family': spec['family'],
        'zone': zone, 'bounds': [west, south, east, north], 'date': SNAPSHOT,
        'sources': sources, 'base': base,
        'cache': spec.get('cache', 'ireland-uk-trail-tranche-inputs'),
        'terrain_cache': spec.get('terrain_cache', 'ireland-uk-trail-tranche-inputs'),
        'language': 'en', 'glyphs': spec['glyphs'],
        'coverage': spec.get('coverage', (
            f'The complete mapped {spec["label"]}, with 10 km of offline '
            'topographic coverage on each side of every formally mapped line.')),
        'destinations': snapped, 'inspection': [], 'ice': True,
        'ice_note': ('Glacier and permanent-snow polygons in the locked '
                     'OpenStreetMap source are enabled and audit-counted; '
                     'explicit zero results are retained.'),
    }
    if overrides := spec.get('overrides'):
        edition_profile['overrides'] = overrides
    prepare_profile(slug, edition_profile)
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    profile.update({
        'country': spec['country'], 'projectedCRS': crs, 'gridCRS': crs,
        'gridName': grid_name, 'gridSource': grid_source,
        'gridExtent': [floor(xmin / 10_000) * 10_000,
                       ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000,
                       ceil(ymax / 10_000) * 10_000],
        'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES, 'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': spec['label'],
        'boundaryAttribution': attribution, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': spec['summitRequired'],
        'overviewLandAnchors': {'route centre': [centre.x, centre.y]},
        'destinations': {**profile['destinations'],
                         'island': [centre.x, centre.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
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
    write(previews_path, list(previews.values()))
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    target = next(row['regions'] for row in groups
                  if row['label'] == 'Ireland & British Isles')
    for slug in EDITIONS:
        if slug not in target:
            target.append(slug)
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != IRELAND_UK_TRAIL_TRANCHE:
        raise ValueError('Trail tranche specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    register()
    print('Prepared nine Ireland and UK trail editions with Garmin families 5284–5292.')


if __name__ == '__main__':
    main()
