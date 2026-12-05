#!/usr/bin/env python3
"""Prepare the complete John Muir Trail route-corridor edition."""

from heapq import heappop, heappush
import json
from math import ceil, floor, hypot

from pyproj import Transformer
from shapely import Point, box, transform
from shapely.geometry import LineString, shape
from shapely.ops import substring

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_iberian_caminos import feature, save_collection
from regions import JOHN_MUIR_TRAIL
from stage_mountain_editions import preview_url


SOURCE_LOCK = ROOT / 'data/regions/john-muir-trail-inputs/sources.lock.json'
ROUTE_CRS = 'EPSG:5070'
SOURCE_DATE = '2026-12-04'
ROUTE_CREDIT = 'National Park Service; Pacific Crest Trail Association, CC BY 4.0'
NPS_OVERVIEW = 'https://www.nps.gov/yose/planyourvisit/jmt.htm'
NPS_TRAILHEADS = 'https://www.nps.gov/yose/planyourvisit/trailheads.htm'
SLUG = JOHN_MUIR_TRAIL[0]
FAMILY = 4987
CONNECTOR_LIMIT_METRES = 200
HAPPY_ISLES = (-119.558193, 37.732611)
MOUNT_WHITNEY = (-118.292276, 36.578518)

STOPS = {
    'happy-isles': ('Happy Isles', -119.5582, 37.7326),
    'tuolumne-meadows': ('Tuolumne Meadows', -119.350, 37.875),
    'reds-meadow': ('Reds Meadow', -119.073, 37.616),
    'muir-trail-ranch': ('Muir Trail Ranch', -118.875, 37.235),
    'muir-pass': ('Muir Pass', -118.670, 37.110),
    'mather-pass': ('Mather Pass', -118.4601, 37.0319),
    'rae-lakes': ('Rae Lakes', -118.402, 36.783),
    'forester-pass': ('Forester Pass', -118.372, 36.694),
    'mount-whitney': ('Mount Whitney', -118.2923, 36.5785),
}


def projected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(4326, crs, always_xy=True).transform
    return transform(geometry, fn, interleaved=False)


def unprojected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(crs, 4326, always_xy=True).transform
    return transform(geometry, fn, interleaved=False)


def trace_connector(start, end, references):
    straight = LineString((start, end)).length
    candidates = []
    for name, line in references:
        start_distance = line.line_locate_point(Point(start))
        end_distance = line.line_locate_point(Point(end))
        start_on_line = line.interpolate(start_distance)
        end_on_line = line.interpolate(end_distance)
        start_offset = Point(start).distance(start_on_line)
        end_offset = Point(end).distance(end_on_line)
        if max(start_offset, end_offset) > 100:
            continue
        section = substring(line, start_distance, end_distance)
        if section.geom_type != 'LineString':
            continue
        coordinates = [start, start_on_line.coords[0], *section.coords, end_on_line.coords[0], end]
        traced = LineString(coordinates)
        if traced.length > max(500, straight * 3):
            continue
        candidates.append((traced.length, name, coordinates, start_offset, end_offset,
                           section.length))
    if not candidates:
        raise ValueError(f'No official reference traces material {straight:.1f} m NPS source gap')
    _, name, coordinates, start_offset, end_offset, section_length = min(candidates)
    return coordinates, {
        'sourceGapMetres': round(straight, 1), 'reference': name,
        'referenceTraceMetres': round(section_length, 1),
        'startOffsetMetres': round(start_offset, 1),
        'endOffsetMetres': round(end_offset, 1),
    }


def assemble_route(source, references):
    """Find the shortest complete terminus-to-terminus path through NPS line parts."""
    parts = list(projected(source).geoms)
    count = len(parts)
    endpoints = [line.coords[0] for line in parts] + [line.coords[-1] for line in parts]
    graph = {index: [] for index in range(2 * count)}
    for index, line in enumerate(parts):
        graph[index].append((index + count, line.length, 'source', index))
        graph[index + count].append((index, line.length, 'source', index))
    for first in range(2 * count):
        for second in range(first):
            distance = hypot(endpoints[first][0] - endpoints[second][0],
                             endpoints[first][1] - endpoints[second][1])
            if distance <= CONNECTOR_LIMIT_METRES:
                graph[first].append((second, distance, 'connector', None))
                graph[second].append((first, distance, 'connector', None))

    start_target, end_target = projected(Point(HAPPY_ISLES)), projected(Point(MOUNT_WHITNEY))
    start = min(graph, key=lambda node: Point(endpoints[node]).distance(start_target))
    end = min(graph, key=lambda node: Point(endpoints[node]).distance(end_target))
    if Point(endpoints[start]).distance(start_target) > 20:
        raise ValueError('NPS geometry no longer begins at Happy Isles')
    if Point(endpoints[end]).distance(end_target) > 20:
        raise ValueError('NPS geometry no longer ends at Mount Whitney')

    distances = {start: 0.0}
    previous = {}
    queue = [(0.0, start)]
    while queue:
        distance, node = heappop(queue)
        if distance != distances[node]:
            continue
        if node == end:
            break
        for next_node, weight, kind, part in graph[node]:
            candidate = distance + weight
            if candidate < distances.get(next_node, float('inf')):
                distances[next_node] = candidate
                previous[next_node] = (node, weight, kind, part)
                heappush(queue, (candidate, next_node))
    if end not in previous:
        raise ValueError('NPS John Muir Trail parts do not connect within the audited tolerance')

    steps = []
    node = end
    while node != start:
        prior, weight, kind, part = previous[node]
        steps.append((prior, node, weight, kind, part))
        node = prior
    steps.reverse()

    coordinates = [endpoints[start]]
    connectors = []
    material_traces = []
    selected_parts = []
    for prior, node, weight, kind, part in steps:
        if kind == 'connector':
            if weight > .01:
                connectors.append(weight)
            if weight > 10:
                traced, audit = trace_connector(coordinates[-1], endpoints[node], references)
                coordinates.extend(traced[1:])
                material_traces.append(audit)
            else:
                coordinates.append(endpoints[node])
            continue
        selected_parts.append(part)
        line = list(parts[part].coords)
        if prior == part + count:
            line.reverse()
        if coordinates[-1] != line[0]:
            raise ValueError('Internal route-assembly endpoint mismatch')
        coordinates.extend(line[1:])

    route = LineString(coordinates)
    if not 339_000 <= route.length <= 341_000:
        raise ValueError(f'Unexpected assembled John Muir Trail length: {route.length/1000:.1f} km')
    if len(set(selected_parts)) != len(selected_parts):
        raise ValueError('NPS route assembly reused a source part')
    if (not connectors or max(connectors) > CONNECTOR_LIMIT_METRES or
            sum(connectors) > 1_000 or len(material_traces) != 5):
        raise ValueError('NPS route assembly connector audit failed')
    return route, {
        'sourceParts': len(parts), 'selectedSourceParts': len(selected_parts),
        'sourceGapCount': len(connectors),
        'sourceGapStraightTotalMetres': round(sum(connectors), 1),
        'largestSourceGapMetres': round(max(connectors), 1),
        'connectorLimitMetres': CONNECTOR_LIMIT_METRES,
        'materialGapTraces': material_traces,
        'note': 'The shortest Happy Isles-to-Mount Whitney path excludes source branches. '
                'Five source gaps over 10 m are traced with official Yosemite or PCTA geometry; '
                'only sub-10 m source joins remain straight.',
    }


def snapped_stops(route):
    result = {}
    for key, (name, lon, lat) in STOPS.items():
        point = projected(Point(lon, lat))
        if route.distance(point) > 30_000:
            raise ValueError(f'{name} is too far from the John Muir Trail')
        snapped = unprojected(route.interpolate(route.line_locate_point(point)))
        result[key] = (name, *snapped.coords[0])
    return result


def registry_updates():
    identity_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identity_path.read_text())
    identity = {'familyId': FAMILY, 'productId': 1,
                'tileEndId': FAMILY * 10_000 + 9_999,
                'tileStartId': FAMILY * 10_000 + 1}
    if identities.get(SLUG, identity) != identity or any(
            other != SLUG and row['familyId'] == FAMILY for other, row in identities.items()):
        raise ValueError(f'{SLUG}: Garmin identity already assigned')
    identities[SLUG] = identity
    identity_path.write_text(json.dumps(identities, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    north_america = next(group for group in groups if group['label'] == 'North America')
    if SLUG not in north_america['regions']:
        north_america['regions'].append(SLUG)
    groups_path.write_text('[\n' + ',\n'.join(
        '  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {entry['id']: entry for entry in json.loads(previews_path.read_text())}
    previews[SLUG] = {'id': SLUG, 'label': 'John Muir Trail', 'url': preview_url(SLUG)}
    previews_path.write_text(json.dumps(list(previews.values()), indent=2) + '\n')


def main():
    if not SOURCE_LOCK.exists():
        raise FileNotFoundError('Run scripts/acquire_john_muir_trail.py first')
    lock = json.loads(SOURCE_LOCK.read_text())
    supplements = lock['supplements']
    verify([lock['route'], lock['layerMetadata'], lock['itemMetadata'],
            supplements['yosemite']['route'], supplements['yosemite']['layerMetadata'],
            supplements['yosemite']['itemMetadata'], supplements['pcta']['route'],
            supplements['pcta']['layerMetadata']])
    collection = json.loads((ROOT / lock['route']['path']).read_text())
    source = shape(collection['features'][0]['geometry'])
    if source.geom_type != 'MultiLineString':
        raise ValueError('Pinned NPS John Muir Trail is not a MultiLineString')
    yosemite = json.loads((ROOT / supplements['yosemite']['route']['path']).read_text())
    references = []
    for candidate in yosemite['features']:
        if candidate['properties'].get('Name') not in ('JMT', 'JMT_PCT'):
            continue
        geometry = shape(candidate['geometry'])
        lines = geometry.geoms if geometry.geom_type == 'MultiLineString' else (geometry,)
        references.extend(('Yosemite National Park JMT/PCT', projected(line)) for line in lines)
    pcta = json.loads((ROOT / supplements['pcta']['route']['path']).read_text())
    references.append(('Pacific Crest Trail Association centerline',
                       projected(shape(pcta['features'][0]['geometry']))))
    route, connector_audit = assemble_route(source, references)
    display_route = route.simplify(10, preserve_topology=True)
    corridor = display_route.buffer(10_000, quad_segs=16)
    coverage = unprojected(corridor)
    if not coverage.is_valid or not 4_800 <= corridor.area / 1e6 <= 5_200:
        raise ValueError(f'Unexpected John Muir Trail corridor: {corridor.area/1e6:,.1f} km²')
    stops = snapped_stops(route)

    out = ROOT / 'regions' / SLUG
    out.mkdir(parents=True, exist_ok=True)
    route_path, coverage_path = out / 'camino-route.geojson', out / 'coverage.geojson'
    save_collection(route_path, [feature('John Muir Trail', unprojected(display_route))])
    save_collection(coverage_path, [feature('10 km John Muir Trail route corridor', coverage)])
    save_collection(out / 'coverage-mask.geojson',
                    [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
    save_collection(out / 'park-boundary.geojson', [])
    write(out / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'attribution': ROUTE_CREDIT,
        'sources': [
            {'attribution': 'National Park Service',
             'role': 'Primary modern John Muir Trail geometry'},
            {'attribution': 'Pacific Crest Trail Association, CC BY 4.0',
             'license': 'https://creativecommons.org/licenses/by/4.0/',
             'role': 'Short gap traces on shared JMT/PCT alignment'},
        ],
        'authoritativeRoute': lock['route'],
        'routeLayerMetadata': lock['layerMetadata'],
        'routeItemMetadata': lock['itemMetadata'],
        'supplementaryGapReferences': supplements,
        'assemblyAudit': connector_audit,
        'references': [
            {'url': NPS_OVERVIEW, 'purpose': 'NPS route overview, official mileage and alerts'},
            {'url': NPS_TRAILHEADS, 'purpose': 'NPS trailhead and permit-planning context'},
        ],
        'routeSnapshot': 'Pinned NPS modern John Muir Trail acquired 5 December 2026',
        'officialNPSMileage': {'miles': 210.4, 'kilometres': 338.6},
        'whitneyPortalExcluded': True,
        'bufferMetres': 10_000, 'bufferCRS': ROUTE_CRS,
        'displaySimplificationMetres': 10,
        'routeLengthKilometres': round(route.length / 1000, 2),
        'coverageSquareKilometres': round(corridor.area / 1e6, 1),
        'coverageSHA256': digest(coverage_path), 'routeSHA256': digest(route_path),
        'note': 'The map ends at the summit of Mount Whitney; the Whitney Portal exit is not part '
                'of the John Muir Trail. Temporary closures and operational detours are not baked '
                'into the permanent alignment. Consult current NPS and US Forest Service alerts.',
    })

    west, south, east, north = coverage.bounds
    terrain = [floor(west), floor(south), ceil(east), ceil(north)]
    grid_crs = 'EPSG:32611'
    grid = projected(coverage, grid_crs)
    xmin, ymin, xmax, ymax = grid.bounds
    midpoint = unprojected(route.interpolate(route.length / 2)).coords[0]
    template = json.loads((ROOT / 'regions/camino-sanabres/region.json').read_text())
    profile = dict(template)
    profile.update(
        id=SLUG, label='John Muir Trail', name='OpenBareMap John Muir Trail',
        appBundleName='John-Muir-Trail',
        coverage='The complete John Muir Trail from Happy Isles to the summit of Mount Whitney, '
                 'with a 10 km corridor.',
        bounds=list(coverage.bounds), terrainBounds=terrain,
        coastContextBounds=[terrain[0] - 1, terrain[1] - 1, terrain[2] + 1, terrain[3] + 1],
        garminContextBounds=list(coverage.bounds), projectedCRS=grid_crs, gridCRS=grid_crs,
        gridName='WGS 84 / UTM zone 11N',
        gridExtent=[floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                    floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        sourceDate=SOURCE_DATE, sourceSlugs=['california'],
        sourceBaseURL='https://download.geofabrik.de/north-america/us/',
        sourceBaseOverrides={'california':
                             'https://download.geofabrik.de/north-america/us/california/'},
        sourceCacheRegion='pacific-crest-trail-inputs',
        terrainCacheRegion='pacific-crest-trail-inputs',
        terrainNotice=template['terrainNotice'].replace('Camino Sanabrés', 'John Muir Trail'),
        garminFamilyId=FAMILY, garminTileStartId=FAMILY * 10_000 + 1,
        garminFilename='OpenBareMap-John-Muir-Trail.img',
        garminName='OpenBareMap John Muir Trail',
        styleRevision='2.0.0-john-muir-trail-r1', routeOverlayLabel='John Muir Trail',
        boundaryAttribution=ROUTE_CREDIT, nativeLanguage='en',
        labelGlyphs='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
        inspectionNames=['Yosemite Valley', 'Mount Whitney'], permanentIce=False,
        destinations={
            'island': [*midpoint, 8],
            **{key: [lon, lat, 12] for key, (_, lon, lat) in stops.items()},
        },
        destinationLabels={'island': 'John Muir Trail',
                           **{key: name for key, (name, _, _) in stops.items()}},
        overviewLandAnchors={'happy-isles': list(unprojected(route.boundary.geoms[0]).coords[0]),
                             'mount-whitney': list(unprojected(route.boundary.geoms[1]).coords[0])},
        validationAnchors={key: [lon, lat] for key, (_, lon, lat) in stops.items()},
    )
    profile.pop('sourceOutputStem', None)
    write(out / 'region.json', profile)
    registry_updates()
    print(f'John Muir Trail: {route.length/1000:,.1f} km, {corridor.area/1e6:,.1f} km²')
    print(f'NPS assembly: {connector_audit["selectedSourceParts"]} parts, '
          f'{len(connector_audit["materialGapTraces"])} material gaps traced from official '
          'supplementary geometry.')


if __name__ == '__main__':
    main()
