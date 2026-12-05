#!/usr/bin/env python3
"""Prepare the complete eight-map Appalachian Trail collection."""

from collections import Counter
import json
from math import ceil, floor
import xml.etree.ElementTree as ET

from pyproj import Geod, Transformer
from shapely import Point, box, line_merge, transform, union_all
from shapely.geometry import LineString
from shapely.ops import substring

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_iberian_caminos import feature, save_collection
from regions import APPALACHIAN_TRAIL
from stage_mountain_editions import preview_url


SUPERROUTE = 156553
RELATIONS = (
    (2007643, 'Georgia'),
    (18319351, 'North Carolina & Tennessee'),
    (18321044, 'Virginia'),
    (19123292, 'West Virginia'),
    (18330829, 'Maryland'),
    (18326382, 'Pennsylvania'),
    (2007688, 'New Jersey & New York'),
    (3352289, 'Connecticut'),
    (2991960, 'Massachusetts'),
    (392991, 'Vermont'),
    (18319298, 'New Hampshire'),
    (2007932, 'Maine'),
)
RELATION_LOCK = ROOT / 'data/regions/appalachian-trail-inputs/osm-relations/relations.lock.json'
ROUTE_CRS = 'EPSG:5070'  # NAD83 / Conus Albers: one low-distortion buffer for the full trail.
SOURCE_DATE = '2026-12-04'
OSM_CREDIT = 'OpenStreetMap contributors, ODbL'
ATC_REFERENCE = 'https://appalachiantrail.org/news-stories/2027-official-mileage/'
ATC_UPDATES = 'https://appalachiantrail.org/trail-updates/'
GEOD = Geod(ellps='WGS84')
GARMIN_NAMES = (
    'OpenBareMap AT 1-8 Springer-Davenport',
    'OpenBareMap AT 2-8 Davenport-Damascus',
    'OpenBareMap AT 3-8 Damascus-Daleville',
    'OpenBareMap AT 4-8 Daleville-Harpers',
    'OpenBareMap AT 5-8 Harpers-Delaware Gap',
    'OpenBareMap AT 6-8 Delaware Gap-North Adams',
    'OpenBareMap AT 7-8 North Adams-Gorham',
    'OpenBareMap AT 8-8 Gorham-Katahdin',
)

SPLITS = (
    ('springer', 'Springer Mountain', -84.19349, 34.62710),
    ('davenport', 'Davenport Gap', -83.11130, 35.77073),
    ('damascus', 'Damascus', -81.97735, 36.63372),
    ('daleville', 'Daleville', -79.91282, 37.41625),
    ('harpers-ferry', 'Harpers Ferry', -77.73102, 39.32538),
    ('delaware-water-gap', 'Delaware Water Gap', -75.14230, 40.98500),
    ('north-adams', 'North Adams', -73.10870, 42.70090),
    ('gorham', 'Gorham', -71.18508, 44.38784),
    ('katahdin', 'Katahdin', -68.92120, 45.90440),
)

EDITIONS = (
    {
        'slug': APPALACHIAN_TRAIL[0], 'family': 4969, 'zone': 17,
        'sources': ('georgia', 'north-carolina', 'tennessee'),
        'stops': {
            'springer': ('Springer Mountain', -84.19349, 34.62710),
            'amicalola': ('Amicalola Falls', -84.24393, 34.56234),
            'neel-gap': ('Neel Gap', -83.91770, 34.73508),
            'fontana': ('Fontana Dam', -83.80490, 35.45218),
            'kuwohi': ('Kuwohi', -83.49850, 35.56290),
            'davenport': ('Davenport Gap', -83.11130, 35.77073),
        },
        'inspection': ('Springer Mountain', 'Kuwohi'),
    },
    {
        'slug': APPALACHIAN_TRAIL[1], 'family': 4970, 'zone': 17,
        'sources': ('north-carolina', 'tennessee', 'virginia'),
        'stops': {
            'davenport': ('Davenport Gap', -83.11130, 35.77073),
            'hot-springs': ('Hot Springs', -82.82820, 35.89290),
            'nolichucky': ('Nolichucky River', -82.42010, 36.10500),
            'erwin': ('Erwin', -82.41630, 36.14510),
            'roan': ('Roan Mountain', -82.11000, 36.10600),
            'damascus': ('Damascus', -81.97735, 36.63372),
        },
        'inspection': ('Hot Springs', 'Erwin'),
    },
    {
        'slug': APPALACHIAN_TRAIL[2], 'family': 4971, 'zone': 17,
        'sources': ('virginia',),
        'stops': {
            'damascus': ('Damascus', -81.97735, 36.63372),
            'mount-rogers': ('Mount Rogers', -81.54480, 36.65980),
            'pearisburg': ('Pearisburg', -80.73600, 37.32650),
            'mcafee-knob': ('McAfee Knob', -80.08900, 37.38040),
            'daleville': ('Daleville', -79.91282, 37.41625),
        },
        'inspection': ('Damascus', 'Pearisburg'),
    },
    {
        'slug': APPALACHIAN_TRAIL[3], 'family': 4972, 'zone': 17,
        'sources': ('virginia', 'west-virginia', 'maryland'),
        'stops': {
            'daleville': ('Daleville', -79.91282, 37.41625),
            'waynesboro': ('Waynesboro / Rockfish Gap', -78.85750, 38.03280),
            'big-meadows': ('Big Meadows', -78.43800, 38.51600),
            'front-royal': ('Front Royal', -78.19400, 38.91800),
            'harpers-ferry': ('Harpers Ferry', -77.73102, 39.32538),
        },
        'inspection': ('Daleville', 'Harpers Ferry'),
    },
    {
        'slug': APPALACHIAN_TRAIL[4], 'family': 4973, 'zone': 18,
        'sources': ('maryland', 'pennsylvania', 'new-jersey'),
        'stops': {
            'harpers-ferry': ('Harpers Ferry', -77.73102, 39.32538),
            'boiling-springs': ('Boiling Springs', -77.12830, 40.14980),
            'duncannon': ('Duncannon', -77.02330, 40.38890),
            'port-clinton': ('Port Clinton', -76.02580, 40.58180),
            'delaware-water-gap': ('Delaware Water Gap', -75.14230, 40.98500),
        },
        'inspection': ('Harpers Ferry', 'Delaware Water Gap'),
    },
    {
        'slug': APPALACHIAN_TRAIL[5], 'family': 4974, 'zone': 18,
        'sources': ('pennsylvania', 'new-jersey', 'new-york', 'connecticut', 'massachusetts'),
        'stops': {
            'delaware-water-gap': ('Delaware Water Gap', -75.14230, 40.98500),
            'high-point': ('High Point', -74.66180, 41.32090),
            'bear-mountain': ('Bear Mountain', -73.98860, 41.31270),
            'kent': ('Kent', -73.47700, 41.72400),
            'great-barrington': ('Great Barrington', -73.36200, 42.19590),
            'north-adams': ('North Adams', -73.10870, 42.70090),
        },
        'inspection': ('Bear Mountain', 'Great Barrington'),
    },
    {
        'slug': APPALACHIAN_TRAIL[6], 'family': 4975, 'zone': 18,
        'sources': ('massachusetts', 'vermont', 'new-hampshire', 'maine'),
        'stops': {
            'north-adams': ('North Adams', -73.10870, 42.70090),
            'killington': ('Killington', -72.81000, 43.62600),
            'hanover': ('Hanover', -72.28960, 43.70230),
            'franconia': ('Franconia Notch', -71.68150, 44.17150),
            'mount-washington': ('Mount Washington', -71.30350, 44.27060),
            'gorham': ('Gorham', -71.18508, 44.38784),
        },
        'inspection': ('Hanover', 'Mount Washington'),
    },
    {
        'slug': APPALACHIAN_TRAIL[7], 'family': 4976, 'zone': 19,
        'sources': ('new-hampshire', 'maine'),
        'stops': {
            'gorham': ('Gorham', -71.18508, 44.38784),
            'grafton-notch': ('Grafton Notch', -70.94700, 44.59050),
            'rangeley': ('Rangeley / ME 4', -70.69735, 44.84469),
            'monson': ('Monson trailhead', -69.45160, 45.33210),
            'hundred-mile': ('Hundred-Mile Wilderness', -69.12500, 45.67600),
            'katahdin': ('Katahdin', -68.92120, 45.90440),
        },
        'inspection': ('Rangeley', 'Baxter Peak'),
    },
)


def parse_relation(record):
    path = ROOT / record['path']
    root = ET.parse(path).getroot()
    nodes = {int(node.attrib['id']): (float(node.attrib['lon']), float(node.attrib['lat']))
             for node in root.findall('node')}
    ways = {int(way.attrib['id']): tuple(int(node.attrib['ref']) for node in way.findall('nd'))
            for way in root.findall('way')}
    relation = next(row for row in root.findall('relation')
                    if int(row.attrib['id']) == record['id'])
    members = [(int(member.attrib['ref']), member.attrib.get('role', ''))
               for member in relation.findall('member') if member.attrib['type'] == 'way']
    missing_ways = {identifier for identifier, _ in members} - set(ways)
    required_nodes = {node for identifier, _ in members for node in ways.get(identifier, ())}
    if missing_ways or required_nodes - set(nodes):
        raise ValueError(f'Relation {record["id"]} full graph is incomplete')

    def merged(selected):
        lines = [LineString([nodes[node] for node in ways[identifier]])
                 for identifier, role in members if role in selected]
        return line_merge(union_all(lines)) if lines else None

    main_members = [(identifier, role) for identifier, role in members
                    if role not in {'approach', 'alternative'}]
    endpoint_degree = Counter()
    adjoining = {}
    for identifier, _ in main_members:
        for node in (ways[identifier][0], ways[identifier][-1]):
            endpoint_degree[node] += 1
            adjoining.setdefault(node, []).append(identifier)
    ends = [node for node, degree in endpoint_degree.items() if degree == 1]
    branches = [node for node, degree in endpoint_degree.items() if degree > 2]
    if len(ends) != 2 or branches:
        raise ValueError(f'Relation {record["id"]} is no longer one unbranched line')
    current = ends[0]
    used = set()
    coordinates = []
    while True:
        options = [identifier for identifier in adjoining[current] if identifier not in used]
        if not options:
            break
        if len(options) != 1:
            raise ValueError(f'Relation {record["id"]} has an ambiguous way order')
        identifier = options[0]
        refs = ways[identifier]
        if refs[-1] == current:
            refs = tuple(reversed(refs))
        if refs[0] != current:
            raise ValueError(f'Relation {record["id"]} has a non-endpoint way join')
        coordinates.extend(nodes[node] for node in (refs if not coordinates else refs[1:]))
        used.add(identifier)
        current = refs[-1]
    if len(used) != len(main_members) or current != ends[1]:
        raise ValueError(f'Relation {record["id"]} is disconnected')
    main = LineString(coordinates)
    approaches = merged({'approach'})
    alternatives = merged({'alternative'})
    return main, approaches, alternatives, {
        'mainWays': len(main_members), 'approachWays': sum(role == 'approach' for _, role in members),
        'alternativeWays': sum(role == 'alternative' for _, role in members),
    }


def metres(a, b):
    return GEOD.inv(a[0], a[1], b[0], b[1])[2]


def orient_and_join(lines):
    complete = []
    previous = None
    for index, line in enumerate(lines):
        coordinates = list(line.coords)
        if index == 0:
            start = SPLITS[0][2:]
            if metres(coordinates[-1], start) < metres(coordinates[0], start):
                coordinates.reverse()
        else:
            if metres(coordinates[-1], previous) < metres(coordinates[0], previous):
                coordinates.reverse()
            gap = metres(previous, coordinates[0])
            if gap > 2:
                raise ValueError(f'Adjacent Appalachian Trail relations leave a {gap:.1f} m gap')
        complete.extend(coordinates if not complete else coordinates[1:])
        previous = coordinates[-1]
    return LineString(complete)


def projected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(4326, crs, always_xy=True).transform
    return transform(geometry, fn, interleaved=False)


def unprojected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(crs, 4326, always_xy=True).transform
    return transform(geometry, fn, interleaved=False)


def split_distances(route):
    result = [0.0]
    for key, name, lon, lat in SPLITS[1:-1]:
        point = projected(Point(lon, lat))
        distance = route.line_locate_point(point)
        offset = route.distance(point)
        if offset > 15_000:
            raise ValueError(f'{name} is {offset/1000:.1f} km from the route')
        result.append(distance)
    result.append(route.length)
    if result != sorted(result) or len(set(round(value, 3) for value in result)) != len(result):
        raise ValueError('Appalachian Trail split points are not in route order')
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
    for slug in APPALACHIAN_TRAIL:
        if slug not in north_america['regions']:
            north_america['regions'].append(slug)
    groups_path.write_text('[\n' + ',\n'.join(
        '  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {entry['id']: entry for entry in json.loads(previews_path.read_text())}
    for index, edition in enumerate(EDITIONS):
        start, end = SPLITS[index][1], SPLITS[index + 1][1]
        label = f'Appalachian Trail {index + 1}/8 {start}–{end}'
        previews[edition['slug']] = {'id': edition['slug'], 'label': label,
                                     'url': preview_url(edition['slug'])}
    previews_path.write_text(json.dumps(list(previews.values()), indent=2) + '\n')


def main():
    if not RELATION_LOCK.exists():
        raise FileNotFoundError('Run scripts/acquire_appalachian_trail.py first')
    lock = json.loads(RELATION_LOCK.read_text())
    records = lock['relations']
    if tuple(row['id'] for row in records) != tuple(identifier for identifier, _ in RELATIONS):
        raise ValueError('Pinned Appalachian Trail relation order changed')
    verify([lock['superroute'], *records])

    relation_lines, approach, alternative, audits = [], None, None, []
    for record, (identifier, state) in zip(records, RELATIONS):
        main_line, relation_approach, relation_alternative, audit = parse_relation(record)
        relation_lines.append(main_line)
        approach = relation_approach if relation_approach is not None else approach
        alternative = relation_alternative if relation_alternative is not None else alternative
        audits.append({
            'id': identifier, 'name': state, 'version': record['version'],
            'timestamp': record['timestamp'], 'url': record['url'], **audit,
        })

    complete = orient_and_join(relation_lines)
    route = projected(complete)
    if not 3_300_000 <= route.length <= 3_500_000:
        raise ValueError(f'Unexpected Appalachian Trail OSM line length: {route.length/1000:.1f} km')
    split_at = split_distances(route)
    if approach is None:
        raise ValueError('Georgia relation no longer contains the Appalachian Approach Trail')
    projected_approach = projected(approach)

    template = json.loads((ROOT / 'regions/camino-sanabres/region.json').read_text())
    relation_sources = [{**record, 'attribution': OSM_CREDIT} for record in records]
    results = []
    for index, edition in enumerate(EDITIONS):
        number = index + 1
        start, end = SPLITS[index], SPLITS[index + 1]
        label = f'Appalachian Trail {number}/8 {start[1]}–{end[1]}'
        slug = edition['slug']
        segment = substring(route, split_at[index], split_at[index + 1])
        coverage_linework = [segment]
        overlays = [feature(label, unprojected(segment.simplify(5, preserve_topology=True)))]
        if index == 0:
            coverage_linework.append(projected_approach)
            overlays.append(feature('Appalachian Approach Trail',
                                    unprojected(projected_approach.simplify(5, preserve_topology=True))))
        combined = union_all(coverage_linework)
        corridor = combined.buffer(10_000, quad_segs=16)
        coverage = unprojected(corridor)
        if not coverage.is_valid:
            raise ValueError(f'{slug}: invalid 10 km route corridor')
        if not 4_000 <= corridor.area / 1e6 <= 12_500:
            raise ValueError(f'{slug}: unexpected corridor area {corridor.area/1e6:,.1f} km²')
        for key, (_, lon, lat) in edition['stops'].items():
            if not coverage.covers(Point(lon, lat)):
                raise ValueError(f'{slug}: coverage misses {key}')

        out = ROOT / 'regions' / slug
        out.mkdir(parents=True, exist_ok=True)
        route_path, coverage_path = out / 'camino-route.geojson', out / 'coverage.geojson'
        save_collection(route_path, overlays)
        save_collection(coverage_path, [feature('10 km Appalachian Trail route corridor', coverage)])
        save_collection(out / 'coverage-mask.geojson',
                        [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
        save_collection(out / 'park-boundary.geojson', [])
        write(out / 'boundary-source.json', {
            'format': 'openbaremap-route-corridor-v1',
            'attribution': OSM_CREDIT,
            'superroute': {**lock['superroute'], 'attribution': OSM_CREDIT},
            'routeRelations': relation_sources,
            'relationAudit': audits,
            'excludedRelationRoles': ['alternative'],
            'includedAccessRoutes': ['Appalachian Approach Trail'] if index == 0 else [],
            'references': [
                {'url': ATC_REFERENCE, 'purpose': 'Official 2027 trail length and current major detours'},
                {'url': ATC_UPDATES, 'purpose': 'Current closures, relocations and temporary detours'},
            ],
            'routeSnapshot': 'Pinned OpenStreetMap relation graphs acquired 5 December 2026',
            'official2027Miles': 2198.6,
            'splitStart': start[1], 'splitEnd': end[1],
            'bufferMetres': 10_000, 'bufferCRS': ROUTE_CRS,
            'routeLengthKilometres': round(segment.length / 1000, 2),
            'coverageSquareKilometres': round(corridor.area / 1e6, 1),
            'coverageSHA256': digest(coverage_path), 'routeSHA256': digest(route_path),
            'note': 'Temporary operational detours are not substituted for the permanent official A.T. line. '
                    'Consult the linked ATC updates before travel.',
        })

        west, south, east, north = coverage.bounds
        terrain = [floor(west), floor(south), ceil(east), ceil(north)]
        zone = edition['zone']
        grid_crs = f'EPSG:{32600 + zone}'
        grid = projected(coverage, grid_crs)
        xmin, ymin, xmax, ymax = grid.bounds
        stops = edition['stops']
        sources = list(edition['sources'])
        source_overrides = {state: f'https://download.geofabrik.de/north-america/us/{state}/'
                            for state in sources}
        profile = dict(template)
        profile.update(
            id=slug, label=label, name='OpenBareMap ' + label,
            appBundleName=f'Appalachian-Trail-{number}-of-8-{start[0].title()}-{end[0].title()}',
            coverage=f'The Appalachian Trail from {start[1]} to {end[1]}, with a 10 km corridor.',
            bounds=list(coverage.bounds), terrainBounds=terrain,
            coastContextBounds=[terrain[0] - 1, terrain[1] - 1, terrain[2] + 1, terrain[3] + 1],
            garminContextBounds=list(coverage.bounds), projectedCRS=grid_crs, gridCRS=grid_crs,
            gridName=f'WGS 84 / UTM zone {zone}N',
            gridExtent=[floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                        floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
            sourceDate=SOURCE_DATE, sourceSlugs=sources,
            sourceBaseURL='https://download.geofabrik.de/north-america/us/',
            sourceBaseOverrides=source_overrides, sourceCacheRegion='appalachian-trail-inputs',
            terrainCacheRegion='appalachian-trail-inputs',
            terrainNotice=template['terrainNotice'].replace('Camino Sanabrés', label),
            garminFamilyId=edition['family'], garminTileStartId=edition['family'] * 10_000 + 1,
            garminFilename=f'OpenBareMap-Appalachian-Trail-{number}-of-8.img',
            garminName=GARMIN_NAMES[index],
            styleRevision=f'2.0.0-appalachian-trail-{number}-r1', routeOverlayLabel=label,
            boundaryAttribution=OSM_CREDIT, nativeLanguage='en',
            labelGlyphs='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
            inspectionNames=list(edition['inspection']), permanentIce=False,
            destinations={
                'island': [*unprojected(segment.interpolate(segment.length / 2)).coords[0], 8],
                **{key: [lon, lat, 12] for key, (_, lon, lat) in stops.items()},
            },
            destinationLabels={'island': label,
                               **{key: name for key, (name, _, _) in stops.items()}},
            overviewLandAnchors={start[0]: [start[2], start[3]], end[0]: [end[2], end[3]]},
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
    print(f'Validated one continuous {route.length/1000:,.1f} km OSM mainline across eight maps.')


if __name__ == '__main__':
    main()
