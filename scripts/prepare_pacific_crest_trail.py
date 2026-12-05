#!/usr/bin/env python3
"""Prepare the complete ten-map Pacific Crest Trail collection."""

from collections import Counter
import json
from math import ceil, floor
import xml.etree.ElementTree as ET

from pyproj import Geod, Transformer
from shapely import Point, box, line_merge, transform, union_all
from shapely.geometry import LineString, shape
from shapely.ops import substring

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_iberian_caminos import feature, save_collection
from regions import PACIFIC_CREST_TRAIL
from stage_mountain_editions import preview_url


SOURCE_LOCK = ROOT / 'data/regions/pacific-crest-trail-inputs/sources.lock.json'
ROUTE_CRS = 'EPSG:5070'
SOURCE_DATE = '2026-12-04'
PCTA_CREDIT = 'Pacific Crest Trail Association, CC BY 4.0'
OSM_CREDIT = 'OpenStreetMap contributors, ODbL'
PCTA_DATA = 'https://www.pcta.org/discover-the-trail/maps/pct-data/'
PCTA_CLOSURES = 'https://closures.pcta.org/'
GEOD = Geod(ellps='WGS84')

SPLITS = (
    ('campo', 'Campo', -116.466980645, 32.589741150),
    ('cajon-pass', 'Cajon Pass', -117.466172, 34.306010),
    ('walker-pass', 'Walker Pass', -118.026941, 35.662950),
    ('tuolumne-meadows', 'Tuolumne Meadows', -119.353116, 37.877029),
    ('donner-summit', 'Donner Summit', -120.326201, 39.316745),
    ('burney-falls', 'Burney Falls', -121.653108, 41.010768),
    ('ashland', 'Ashland', -122.602874, 42.066384),
    ('willamette-pass', 'Willamette Pass', -122.033710, 43.597173),
    ('cascade-locks', 'Cascade Locks', -121.897590, 45.661742),
    ('snoqualmie-pass', 'Snoqualmie Pass', -121.415303, 47.427129),
    ('canada-border', 'Canada Border', -120.8021052, 49.0003017),
)

GARMIN_NAMES = (
    'OpenBareMap PCT 1-10 Campo-Cajon',
    'OpenBareMap PCT 2-10 Cajon-Walker',
    'OpenBareMap PCT 3-10 Walker-Tuolumne',
    'OpenBareMap PCT 4-10 Tuolumne-Donner',
    'OpenBareMap PCT 5-10 Donner-Burney',
    'OpenBareMap PCT 6-10 Burney-Ashland',
    'OpenBareMap PCT 7-10 Ashland-Willamette',
    'OpenBareMap PCT 8-10 Willamette-Cascade',
    'OpenBareMap PCT 9-10 Cascade-Snoqualmie',
    'OpenBareMap PCT 10-10 Snoqualmie-Canada',
)

EDITIONS = (
    {
        'slug': PACIFIC_CREST_TRAIL[0], 'family': 4977, 'zone': 11,
        'sources': ('california',), 'bundle': 'Campo-Cajon-Pass',
        'stops': {
            'campo': ('Campo / Mexican border', -116.46698, 32.58974),
            'mount-laguna': ('Mount Laguna', -116.420, 32.870),
            'warner-springs': ('Warner Springs', -116.638, 33.282),
            'san-gorgonio': ('San Gorgonio Pass', -116.680, 33.925),
            'big-bear': ('Big Bear', -116.890, 34.240),
            'cajon-pass': ('Cajon Pass', -117.46617, 34.30601),
        },
        'inspection': ('Campo', 'Big Bear Lake'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[1], 'family': 4978, 'zone': 11,
        'sources': ('california',), 'bundle': 'Cajon-Pass-Walker-Pass',
        'stops': {
            'cajon-pass': ('Cajon Pass', -117.46617, 34.30601),
            'wrightwood': ('Wrightwood', -117.633, 34.360),
            'agua-dulce': ('Agua Dulce', -118.326, 34.497),
            'tehachapi': ('Tehachapi Pass', -118.570, 35.100),
            'walker-pass': ('Walker Pass', -118.02694, 35.66295),
        },
        'inspection': ('Wrightwood', 'Tehachapi'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[2], 'family': 4979, 'zone': 11,
        'sources': ('california',), 'bundle': 'Walker-Pass-Tuolumne-Meadows',
        'stops': {
            'walker-pass': ('Walker Pass', -118.02694, 35.66295),
            'kennedy-meadows': ('Kennedy Meadows', -118.130, 36.020),
            'forester-pass': ('Forester Pass', -118.372, 36.694),
            'muir-pass': ('Muir Pass', -118.670, 37.110),
            'reds-meadow': ('Reds Meadow', -119.070, 37.620),
            'tuolumne-meadows': ('Tuolumne Meadows', -119.35312, 37.87703),
        },
        'inspection': ('Kennedy Meadows', 'Tuolumne Meadows'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[3], 'family': 4980, 'zone': 11,
        'sources': ('california',), 'bundle': 'Tuolumne-Meadows-Donner-Summit',
        'stops': {
            'tuolumne-meadows': ('Tuolumne Meadows', -119.35312, 37.87703),
            'sonora-pass': ('Sonora Pass', -119.637, 38.326),
            'echo-lake': ('Echo Lake', -120.042, 38.833),
            'donner-summit': ('Donner Summit / I-80', -120.32620, 39.31675),
        },
        'inspection': ('Sonora Pass', 'Echo Lake'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[4], 'family': 4981, 'zone': 10,
        'sources': ('california',), 'bundle': 'Donner-Summit-Burney-Falls',
        'stops': {
            'donner-summit': ('Donner Summit / I-80', -120.32620, 39.31675),
            'sierra-city': ('Sierra City', -120.640, 39.570),
            'belden': ('Belden', -121.290, 40.000),
            'lassen': ('Lassen region', -121.460, 40.490),
            'burney-falls': ('Burney Falls', -121.65311, 41.01077),
        },
        'inspection': ('Sierra City', 'Chester'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[5], 'family': 4982, 'zone': 10,
        'sources': ('california', 'oregon'), 'bundle': 'Burney-Falls-Ashland',
        'stops': {
            'burney-falls': ('Burney Falls', -121.65311, 41.01077),
            'castle-crags': ('Castle Crags', -122.310, 41.150),
            'etna-summit': ('Etna Summit', -122.900, 41.460),
            'seiad-valley': ('Seiad Valley', -123.210, 41.840),
            'ashland': ('Ashland / I-5', -122.60287, 42.06638),
        },
        'inspection': ('Etna', 'Seiad Valley'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[6], 'family': 4983, 'zone': 10,
        'sources': ('oregon',), 'bundle': 'Ashland-Willamette-Pass',
        'stops': {
            'ashland': ('Ashland / I-5', -122.60287, 42.06638),
            'fish-lake': ('Fish Lake', -122.370, 42.390),
            'crater-lake': ('Crater Lake region', -122.170, 42.900),
            'mount-thielsen': ('Mount Thielsen', -122.120, 43.150),
            'willamette-pass': ('Willamette Pass', -122.03371, 43.59717),
        },
        'inspection': ('Fish Lake', 'Mount Thielsen'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[7], 'family': 4984, 'zone': 10,
        'sources': ('oregon', 'washington'), 'bundle': 'Willamette-Pass-Cascade-Locks',
        'stops': {
            'willamette-pass': ('Willamette Pass', -122.03371, 43.59717),
            'mckenzie-pass': ('McKenzie Pass', -121.810, 44.260),
            'three-sisters': ('Three Sisters', -121.780, 44.100),
            'mount-jefferson': ('Mount Jefferson', -121.800, 44.680),
            'mount-hood': ('Mount Hood', -121.700, 45.370),
            'cascade-locks': ('Cascade Locks', -121.89759, 45.66174),
        },
        'inspection': ('Mount Jefferson', 'Mount Hood'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[8], 'family': 4985, 'zone': 10,
        'sources': ('oregon', 'washington'), 'bundle': 'Cascade-Locks-Snoqualmie-Pass',
        'stops': {
            'cascade-locks': ('Cascade Locks', -121.89759, 45.66174),
            'goat-rocks': ('Goat Rocks', -121.400, 46.500),
            'white-pass': ('White Pass', -121.390, 46.640),
            'chinook-pass': ('Chinook Pass', -121.530, 46.870),
            'snoqualmie-pass': ('Snoqualmie Pass', -121.41530, 47.42713),
        },
        'inspection': ('White Pass', 'Snoqualmie Pass'),
    },
    {
        'slug': PACIFIC_CREST_TRAIL[9], 'family': 4986, 'zone': 10,
        'sources': ('washington',), 'bundle': 'Snoqualmie-Pass-Canada-Border',
        'stops': {
            'snoqualmie-pass': ('Snoqualmie Pass', -121.41530, 47.42713),
            'stevens-pass': ('Stevens Pass', -121.090, 47.750),
            'glacier-peak': ('Glacier Peak Wilderness', -121.100, 48.100),
            'rainy-pass': ('Rainy Pass', -120.740, 48.520),
            'harts-pass': ("Hart's Pass", -120.720, 48.740),
            'canada-border': ('Canada Border / Monument 78', -120.80211, 49.00030),
        },
        'inspection': ('Stevens Pass', 'Rainy Pass'),
    },
)


def projected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(4326, crs, always_xy=True).transform
    return transform(geometry, fn, interleaved=False)


def unprojected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(crs, 4326, always_xy=True).transform
    return transform(geometry, fn, interleaved=False)


def audit_relation(record):
    root = ET.parse(ROOT / record['path']).getroot()
    relation = next(row for row in root.findall('relation')
                    if int(row.attrib['id']) == record['id'])
    nodes = {int(node.attrib['id']): (float(node.attrib['lon']), float(node.attrib['lat']))
             for node in root.findall('node')}
    ways = {int(way.attrib['id']): tuple(int(node.attrib['ref']) for node in way.findall('nd'))
            for way in root.findall('way')}
    members = [(int(member.attrib['ref']), member.attrib.get('role', ''))
               for member in relation.findall('member') if member.attrib['type'] == 'way']
    lines = [LineString(nodes[node] for node in ways[identifier]) for identifier, _ in members]
    merged = line_merge(union_all(lines))
    if merged.geom_type != 'LineString':
        raise ValueError(f'OSM relation {record["id"]} is no longer one connected line')
    gaps = []
    for (first, _), (second, _) in zip(members, members[1:]):
        a, b = ways[first], ways[second]
        gaps.append(min(GEOD.inv(*nodes[x], *nodes[y])[2]
                        for x in (a[0], a[-1]) for y in (b[0], b[-1])))
    tags = {tag.attrib['k']: tag.attrib['v'] for tag in relation.findall('tag')}
    return {
        'id': record['id'], 'name': tags.get('name'), 'from': tags.get('from'),
        'to': tags.get('to'), 'version': record['version'],
        'timestamp': record['timestamp'], 'url': record['url'],
        'ways': len(members), 'roles': dict(Counter(role for _, role in members)),
        'largestListedOrderGapMetres': round(max(gaps, default=0), 1),
    }


def split_distances(route):
    result = [0.0]
    for _, name, lon, lat in SPLITS[1:-1]:
        point = projected(Point(lon, lat))
        distance = route.line_locate_point(point)
        offset = route.distance(point)
        if offset > 2_000:
            raise ValueError(f'{name} is {offset/1000:.1f} km from the PCTA centerline')
        result.append(distance)
    result.append(route.length)
    if result != sorted(result) or len(set(round(value, 3) for value in result)) != len(result):
        raise ValueError('Pacific Crest Trail split points are not in route order')
    return result


def snapped_stops(segment, stops):
    result = {}
    for key, (name, lon, lat) in stops.items():
        point = projected(Point(lon, lat))
        if segment.distance(point) > 30_000:
            raise ValueError(f'{name} is too far from its Pacific Crest Trail section')
        snapped = unprojected(segment.interpolate(segment.line_locate_point(point)))
        result[key] = (name, *snapped.coords[0])
    return result


def registry_updates():
    identity_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identity_path.read_text())
    for edition in EDITIONS:
        slug, family = edition['slug'], edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10_000 + 9_999,
                    'tileStartId': family * 10_000 + 1}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin identity already assigned')
        identities[slug] = identity
    identity_path.write_text(json.dumps(identities, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    north_america = next(group for group in groups if group['label'] == 'North America')
    for slug in PACIFIC_CREST_TRAIL:
        if slug not in north_america['regions']:
            north_america['regions'].append(slug)
    groups_path.write_text('[\n' + ',\n'.join(
        '  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {entry['id']: entry for entry in json.loads(previews_path.read_text())}
    for index, edition in enumerate(EDITIONS):
        start, end = SPLITS[index][1], SPLITS[index + 1][1]
        label = f'Pacific Crest Trail {index + 1}/10 {start}–{end}'
        previews[edition['slug']] = {'id': edition['slug'], 'label': label,
                                     'url': preview_url(edition['slug'])}
    previews_path.write_text(json.dumps(list(previews.values()), indent=2) + '\n')


def main():
    if not SOURCE_LOCK.exists():
        raise FileNotFoundError('Run scripts/acquire_pacific_crest_trail.py first')
    lock = json.loads(SOURCE_LOCK.read_text())
    verify([lock['centerline'], lock['metadata'], lock['osm']['superroute'],
            *lock['osm']['relations']])
    collection = json.loads((ROOT / lock['centerline']['path']).read_text())
    complete = shape(collection['features'][0]['geometry'])
    if complete.geom_type != 'LineString':
        raise ValueError('Pinned PCTA centerline is not a LineString')
    route = projected(complete)
    if not 4_250_000 <= route.length <= 4_300_000:
        raise ValueError(f'Unexpected Pacific Crest Trail length: {route.length/1000:.1f} km')
    split_at = split_distances(route)
    audits = [audit_relation(record) for record in lock['osm']['relations']]
    if max(row['largestListedOrderGapMetres'] for row in audits) < 10_000:
        raise ValueError('Expected OSM California Section G member-order anomaly was not found')

    template = json.loads((ROOT / 'regions/camino-sanabres/region.json').read_text())
    results = []
    for index, edition in enumerate(EDITIONS):
        number = index + 1
        start, end = SPLITS[index], SPLITS[index + 1]
        label = f'Pacific Crest Trail {number}/10 {start[1]}–{end[1]}'
        slug = edition['slug']
        segment = substring(route, split_at[index], split_at[index + 1])
        display_segment = segment.simplify(10, preserve_topology=True)
        corridor = display_segment.buffer(10_000, quad_segs=16)
        coverage = unprojected(corridor)
        if not coverage.is_valid:
            raise ValueError(f'{slug}: invalid 10 km route corridor')
        if not 4_000 <= corridor.area / 1e6 <= 8_000:
            raise ValueError(f'{slug}: unexpected corridor area {corridor.area/1e6:,.1f} km²')
        stops = snapped_stops(segment, edition['stops'])

        out = ROOT / 'regions' / slug
        out.mkdir(parents=True, exist_ok=True)
        route_path, coverage_path = out / 'camino-route.geojson', out / 'coverage.geojson'
        save_collection(route_path, [feature(label, unprojected(display_segment))])
        save_collection(coverage_path, [feature('10 km Pacific Crest Trail route corridor', coverage)])
        save_collection(out / 'coverage-mask.geojson',
                        [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
        save_collection(out / 'park-boundary.geojson', [])
        write(out / 'boundary-source.json', {
            'format': 'openbaremap-route-corridor-v1',
            'attribution': PCTA_CREDIT,
            'authoritativeCenterline': lock['centerline'],
            'centerlineMetadata': lock['metadata'],
            'supplementaryOSM': {
                'attribution': OSM_CREDIT, 'superroute': lock['osm']['superroute'],
                'relationAudit': audits,
                'note': 'Used to audit route topology only; not used as the displayed alignment.',
            },
            'references': [
                {'url': PCTA_DATA, 'purpose': 'Authoritative annually updated centerline and license'},
                {'url': PCTA_CLOSURES, 'purpose': 'Current closures, alerts and temporary reroutes'},
            ],
            'routeSnapshot': 'Pinned PCTA centerline acquired 5 December 2026',
            'canadianConnectorExcluded': True,
            'splitStart': start[1], 'splitEnd': end[1],
            'bufferMetres': 10_000, 'bufferCRS': ROUTE_CRS,
            'displaySimplificationMetres': 10,
            'routeLengthKilometres': round(segment.length / 1000, 2),
            'coverageSquareKilometres': round(corridor.area / 1e6, 1),
            'coverageSHA256': digest(coverage_path), 'routeSHA256': digest(route_path),
            'note': 'Temporary closures and operational reroutes are not substituted for the permanent '
                    'PCTA centerline. Consult the linked PCTA closure service before travel.',
        })

        west, south, east, north = coverage.bounds
        terrain = [floor(west), floor(south), ceil(east), ceil(north)]
        zone = edition['zone']
        grid_crs = f'EPSG:{32600 + zone}'
        grid = projected(coverage, grid_crs)
        xmin, ymin, xmax, ymax = grid.bounds
        sources = list(edition['sources'])
        source_overrides = {state: f'https://download.geofabrik.de/north-america/us/{state}/'
                            for state in sources}
        midpoint = unprojected(segment.interpolate(segment.length / 2)).coords[0]
        profile = dict(template)
        profile.update(
            id=slug, label=label, name='OpenBareMap ' + label,
            appBundleName=f'Pacific-Crest-Trail-{number}-of-10-{edition["bundle"]}',
            coverage=f'The Pacific Crest Trail from {start[1]} to {end[1]}, with a 10 km corridor.',
            bounds=list(coverage.bounds), terrainBounds=terrain,
            coastContextBounds=[terrain[0] - 1, terrain[1] - 1, terrain[2] + 1, terrain[3] + 1],
            garminContextBounds=list(coverage.bounds), projectedCRS=grid_crs, gridCRS=grid_crs,
            gridName=f'WGS 84 / UTM zone {zone}N',
            gridExtent=[floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                        floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
            sourceDate=SOURCE_DATE, sourceSlugs=sources,
            sourceBaseURL='https://download.geofabrik.de/north-america/us/',
            sourceBaseOverrides=source_overrides, sourceCacheRegion='pacific-crest-trail-inputs',
            terrainCacheRegion='pacific-crest-trail-inputs',
            terrainNotice=template['terrainNotice'].replace('Camino Sanabrés', label),
            garminFamilyId=edition['family'], garminTileStartId=edition['family'] * 10_000 + 1,
            garminFilename=f'OpenBareMap-Pacific-Crest-Trail-{number}-of-10.img',
            garminName=GARMIN_NAMES[index],
            styleRevision=f'2.0.0-pacific-crest-trail-{number}-r1', routeOverlayLabel=label,
            boundaryAttribution=PCTA_CREDIT, nativeLanguage='en',
            labelGlyphs='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
            inspectionNames=list(edition['inspection']), permanentIce=False,
            destinations={
                'island': [*midpoint, 8],
                **{key: [lon, lat, 12] for key, (_, lon, lat) in stops.items()},
            },
            destinationLabels={'island': label,
                               **{key: name for key, (name, _, _) in stops.items()}},
            overviewLandAnchors={start[0]: list(unprojected(segment.boundary.geoms[0]).coords[0]),
                                 end[0]: list(unprojected(segment.boundary.geoms[1]).coords[0])},
            validationAnchors={key: [lon, lat] for key, (_, lon, lat) in stops.items()},
        )
        if len(sources) > 1:
            profile['sourceOutputStem'] = slug
        else:
            profile.pop('sourceOutputStem', None)
        write(out / 'region.json', profile)
        results.append((label, segment.length / 1000, corridor.area / 1e6))

    registry_updates()
    for label, distance, area in results:
        print(f'{label}: {distance:,.1f} km, {area:,.1f} km²')
    print(f'Validated one continuous {route.length/1000:,.1f} km PCTA centerline across ten maps.')


if __name__ == '__main__':
    main()
