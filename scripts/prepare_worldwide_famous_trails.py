#!/usr/bin/env python3
"""Prepare eight famous worldwide trails as twenty adjoining map editions."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from regions import WORLDWIDE_FAMOUS_TRAILS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-09'
BUFFER_METRES = 10_000
WORK = ROOT / 'work/worldwide-famous-trails'
ROUTE_SOURCES = WORK / 'route-sources'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÁÂÄÅÆÇÈÉÊËÍÎÏÓÔÖØÚÛÜÝàáâäåæçèéêëíîïóôöøúûüýÿ'
    'ČĐŠŽčđšžðþÐÞ’')

NA_US = 'https://download.geofabrik.de/north-america/us/'
NA_CA = 'https://download.geofabrik.de/north-america/canada/'
EUROPE = 'https://download.geofabrik.de/europe/'
ASIA = 'https://download.geofabrik.de/asia/'


SOURCE_PROFILES = {
    'colorado': {'sources': ('colorado',), 'base': NA_US, 'language': 'en'},
    'canada-west': {
        'sources': ('alberta', 'british-columbia'), 'base': NA_CA,
        'language': 'en'},
    'ontario': {'sources': ('ontario',), 'base': NA_CA, 'language': 'en'},
    'newfoundland': {
        'sources': ('newfoundland-and-labrador',), 'base': NA_CA,
        'language': 'en'},
    'alps-west': {
        'sources': ('rhone-alpes', 'switzerland'), 'base': EUROPE,
        'overrides': {'rhone-alpes': EUROPE + 'france/'}, 'language': 'en'},
    'nordic': {
        'sources': ('norway', 'sweden', 'finland'), 'base': EUROPE,
        'language': 'en'},
    'alpe-adria': {
        'sources': ('austria', 'slovenia', 'nord-est'), 'base': EUROPE,
        'overrides': {'nord-est': EUROPE + 'italy/'}, 'language': 'en'},
    'bhutan': {'sources': ('bhutan',), 'base': ASIA, 'language': 'en'},
}


def edition(slug, label, route, family, root, relations, source, country,
            group, start, finish, reference):
    return slug, {
        'slug': slug, 'label': label, 'route': route, 'family': family,
        'root': root, 'relations': tuple(relations), 'sourceProfile': source,
        'country': country, 'group': group, 'start': start, 'finish': finish,
        'reference': reference,
    }


COLORADO = 'https://coloradotrail.org/trail/'
GDT = 'https://greatdividetrail.com/'
BRUCE = 'https://brucetrail.org/explore-the-trail/'
ECT = 'https://eastcoasttrail.com/'
WHR = 'https://www.valais.ch/en/shop/multi-day-experiences/walkers-haute-route'
NORD = 'https://www.lansstyrelsen.se/norrbotten/besoksmal/friluftsliv-och-allemansratt/leder-och-stugor.html'
AAT = 'https://www.alpe-adria-trail.com/en/stages/'
TBT = 'https://www.transbhutantrail.bt/the-trans-bhutan-trail'


EDITIONS = OrderedDict((row[0], row[1]) for row in (
    edition('colorado-trail-1-waterton-canyon-twin-lakes',
            'Colorado Trail 1/3 Waterton Canyon–Twin Lakes', 'Colorado Trail',
            5301, 3445384, (19469031,), 'colorado', 'United States',
            'North America', ('Waterton Canyon', -105.094, 39.488),
            ('Twin Lakes', -106.376, 39.080), COLORADO),
    edition('colorado-trail-2-collegiate-routes',
            'Colorado Trail 2/3 Collegiate routes', 'Colorado Trail', 5302,
            3445384, (3823497, 19467582), 'colorado', 'United States',
            'North America', ('Twin Lakes', -106.376, 39.080),
            ('Monarch Pass', -106.326, 38.497), COLORADO),
    edition('colorado-trail-3-monarch-pass-durango',
            'Colorado Trail 3/3 Monarch Pass–Durango', 'Colorado Trail', 5303,
            3445384, (19469030,), 'colorado', 'United States',
            'North America', ('Monarch Pass', -106.326, 38.497),
            ('Durango', -107.880, 37.333), COLORADO),
    edition('great-divide-trail-1-sections-a-b',
            'Great Divide Trail 1/4 Sections A–B', 'Great Divide Trail', 5304,
            8139599, (8118381, 8152757), 'canada-west', 'Canada',
            'North America', ('Waterton Lakes', -113.906, 49.050),
            ('Kananaskis', -115.113, 50.617), GDT),
    edition('great-divide-trail-2-sections-c-d',
            'Great Divide Trail 2/4 Sections C–D', 'Great Divide Trail', 5305,
            8139599, (8161720, 8164967), 'canada-west', 'Canada',
            'North America', ('Kananaskis', -115.113, 50.617),
            ('North Saskatchewan', -116.666, 51.972), GDT),
    edition('great-divide-trail-3-sections-e-f',
            'Great Divide Trail 3/4 Sections E–F', 'Great Divide Trail', 5306,
            8139599, (8177628, 8173402), 'canada-west', 'Canada',
            'North America', ('North Saskatchewan', -116.666, 51.972),
            ('Jasper region', -119.119, 53.220), GDT),
    edition('great-divide-trail-4-sections-g',
            'Great Divide Trail 4/4 Section G', 'Great Divide Trail', 5307,
            8139599, (8169669,), 'canada-west', 'Canada', 'North America',
            ('Jasper region', -119.119, 53.220),
            ('Kakwa Lake', -120.420, 53.998), GDT),
    edition('bruce-trail-1-niagara-toronto',
            'Bruce Trail 1/3 Niagara–Toronto', 'Bruce Trail', 5308, 5583286,
            (2551527, 3375262, 3444701), 'ontario', 'Canada', 'North America',
            ('Queenston', -79.052, 43.090), ('Caledon', -79.938, 43.768), BRUCE),
    edition('bruce-trail-2-caledon-beaver-valley',
            'Bruce Trail 2/3 Caledon–Beaver Valley', 'Bruce Trail', 5309,
            5583286, (3444722, 3445414, 3445408, 3460438), 'ontario',
            'Canada', 'North America', ('Caledon', -79.938, 43.768),
            ('Beaver Valley', -80.633, 44.529), BRUCE),
    edition('bruce-trail-3-sydenham-peninsula',
            'Bruce Trail 3/3 Sydenham–Peninsula', 'Bruce Trail', 5310,
            5583286, (3445424, 3444639), 'ontario', 'Canada', 'North America',
            ('Owen Sound', -80.933, 44.570), ('Tobermory', -81.663, 45.258), BRUCE),
    edition('east-coast-trail-newfoundland', 'East Coast Trail',
            'East Coast Trail', 5311, 2199386, (2199386,), 'newfoundland',
            'Canada', 'North America', ('Cape St Francis', -52.783, 47.809),
            ('Cappahayden', -52.940, 46.861), ECT),
    edition('walkers-haute-route', 'Walker’s Haute Route',
            'Walker’s Haute Route', 5312, 3020521, (3020521,), 'alps-west',
            'France & Switzerland', 'European Alps',
            ('Chamonix', 6.869, 45.923), ('Zermatt', 7.747, 46.011), WHR),
    edition('nordkalottleden-1-buletjavri-rostahytta',
            'Nordkalottleden 1/3 Buletjávri–Rostahytta', 'Nordkalottleden', 5313,
            2437984, (9517537, 9517566, 9517599, 9517653, 9517991, 9518105,
                      9518224, 9518223, 9518222, 9518221, 9518275, 19059065,
                      19059029, 6301107), 'nordic', 'Norway, Sweden & Finland',
            'Western Europe', ('Buletjávri', 23.000, 69.072),
            ('Rostahytta', 20.028, 68.911), NORD),
    edition('nordkalottleden-2-daertahytta-sitashytta',
            'Nordkalottleden 2/3 Dærtahytta–Sitashytta', 'Nordkalottleden', 5314,
            2437984, (9519176, 9519473, 9519548, 9519552, 9519564, 9520134,
                      9520133, 9520132, 6289365, 8928539, 10861495, 10861494,
                      6289351, 6287084, 6287083, 6287085), 'nordic',
            'Norway, Sweden & Finland', 'Western Europe',
            ('Dærtahytta', 20.024, 68.819), ('Sitashytta', 17.235, 68.059), NORD),
    edition('nordkalottleden-3-pauro-sulitjelma-kvikkjokk',
            'Nordkalottleden 3/3 Pauro–Sulitjelma / Kvikkjokk', 'Nordkalottleden',
            5315, 2437984, (6287091, 6287109, 19018687, 6287503, 6261466,
                            6261465, 6261464, 6261463, 6261462, 6261389,
                            6261388, 6261387, 6261386, 19059695, 19059703,
                            19059897, 19059738), 'nordic',
            'Norway, Sweden & Finland', 'Western Europe',
            ('Pauro', 17.032, 68.023), ('Sulitjelma / Kvikkjokk', 16.054, 67.134), NORD),
    edition('alpe-adria-trail-1-grossglockner-noreia',
            'Alpe-Adria Trail 1/3 Grossglockner–Noreia', 'Alpe-Adria Trail',
            5316, 3176522, (13864036, 13871910, 13871911, 13871912, 13871874,
                            13871869, 13871862, 13871857, 13871850, 13871845,
                            13871840, 13871718, 13871702, 13871697),
            'alpe-adria', 'Austria, Slovenia & Italy', 'European Alps',
            ('Grossglockner', 12.746, 47.075), ('Noreia', 13.646, 46.773), AAT),
    edition('alpe-adria-trail-2-noreia-bovec',
            'Alpe-Adria Trail 2/3 Noreia–Bovec', 'Alpe-Adria Trail', 5317,
            3176522, (13871688, 13871666, 13871661, 13871630, 13871589,
                      13871501, 13871475, 13864525, 13864512, 13852727,
                      12684904, 13840720, 12696036, 13870927, 13871430),
            'alpe-adria', 'Austria, Slovenia & Italy', 'European Alps',
            ('Noreia', 13.646, 46.773), ('Bovec', 13.727, 46.381), AAT),
    edition('alpe-adria-trail-3-bovec-muggia',
            'Alpe-Adria Trail 3/3 Bovec–Muggia', 'Alpe-Adria Trail', 5318,
            3176522, (13871286, 13871093, 13871074, 13863823, 13854295,
                      13855082, 13864167, 13855262, 13855621, 13855671,
                      13855736, 13857097, 13857102, 13805729),
            'alpe-adria', 'Austria, Slovenia & Italy', 'European Alps',
            ('Bovec', 13.727, 46.381), ('Muggia', 13.767, 45.560), AAT),
    edition('trans-bhutan-trail-1-haa-yotong-la',
            'Trans Bhutan Trail 1/2 Haa–Yotong La', 'Trans Bhutan Trail', 5319,
            13359866, (13387245, 13383243, 13383245, 13381291, 13388288,
                       13359864, 13359865, 13359863, 13380631),
            'bhutan', 'Bhutan', 'Asia & Africa', ('Haa', 89.282, 27.391),
            ('Yotong La', 90.586, 27.517), TBT),
    edition('trans-bhutan-trail-2-yotong-la-trashigang',
            'Trans Bhutan Trail 2/2 Yotong La–Trashigang', 'Trans Bhutan Trail',
            5320, 13359866, (13379458, 13378725, 13387599, 13387598,
                            13387601, 13387600, 13383244, 13379459),
            'bhutan', 'Bhutan', 'Asia & Africa',
            ('Yotong La', 90.586, 27.517), ('Trashigang', 91.552, 27.352), TBT),
))


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


def metric_crs(geometry):
    zone = max(1, min(60, int((geometry.centroid.x + 180) // 6) + 1))
    return zone, f'EPSG:{32600 + zone}'


def combine(source_path, root, relation_ids):
    requested = tuple(dict.fromkeys((root, *relation_ids)))
    resolved = relation_geometries(
        (source_path,), tuple((identifier, None) for identifier in requested))
    geometry = line_merge(union_all([
        resolved[identifier][0] for identifier in relation_ids]))
    versions = {}
    for identifier in requested:
        versions.update(resolved[identifier][1])
    return geometry, versions


def snap(geometry, row, crs):
    name, lon, lat = row
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False)
    point = nearest_points(metric, Point(*forward(lon, lat)))[0]
    geographic = transform(point, reverse, interleaved=False)
    return name, geographic.x, geographic.y


def prepare(slug, spec):
    source_path = ROUTE_SOURCES / f'{spec["root"]}.osm'
    geometry, versions = combine(source_path, spec['root'], spec['relations'])
    zone, crs = metric_crs(geometry)
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, forward, interleaved=False).simplify(
        5, preserve_topology=True)
    if metric.length < 25_000:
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
    write(directory / 'park-boundary.geojson',
          {'type': 'FeatureCollection', 'features': []})
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'rootRelation': spec['root'], 'sectionRelations': list(spec['relations']),
        'routeRelations': versions, 'routeSources': [{
            'url': f'https://api.openstreetmap.org/api/0.6/relation/{spec["root"]}/full',
            'path': str(source_path.relative_to(ROOT)), 'sha256': digest(source_path),
            'bytes': source_path.stat().st_size, 'attribution': OSM_ATTRIBUTION,
        }],
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope, distance and termini'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('Pinned relation members preserve formal alternatives and mapped '
                 'gaps. No straight route connectors are invented.'),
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
        'date': SNAPSHOT, 'sources': list(source['sources']),
        'base': source['base'], 'overrides': source.get('overrides', {}),
        'cache': 'worldwide-famous-trails-inputs',
        'terrain_cache': 'worldwide-famous-trails-inputs',
        'language': source['language'], 'glyphs': GLYPHS,
        'coverage': (f'{spec["label"]}, with 10 km of offline topographic '
                     'coverage on each side of every formally mapped line.'),
        'destinations': {'start': start, 'finish': finish},
        'inspection': [], 'ice': True,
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
        'requireSummitFeatures': True, 'requireIndexContours': True,
        'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'],
                         'island': [middle.x, middle.y, 8]},
        'garminName': (
            'OpenBareMap Nordkalottleden 2/3'
            if slug == 'nordkalottleden-2-daertahytta-sitashytta'
            else ('OpenBareMap ' + spec['label'])[:50]),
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
    if tuple(EDITIONS) != WORLDWIDE_FAMOUS_TRAILS:
        raise ValueError('Worldwide famous-trail specifications and registry differ')
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    register()
    print('Prepared 20 worldwide famous-trail editions with Garmin families 5301–5320.')


if __name__ == '__main__':
    main()
