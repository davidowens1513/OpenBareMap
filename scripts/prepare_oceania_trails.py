#!/usr/bin/env python3
"""Prepare numbered Australian and New Zealand long-route editions."""

from datetime import datetime, timezone
from bisect import bisect_right
import json
from math import ceil, floor
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import osmium
from pyproj import Geod, Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, MultiLineString, MultiPoint
from shapely.ops import substring

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare
from prepare_iberian_caminos import feature, save_collection
from regions import (AUSTRALIAN_ALPS_WALKING_TRACK, BIBBULMUN_TRACK,
                     OCEANIA_TRAILS, TE_ARAROA)
from stage_mountain_editions import preview_url


SOURCE_DATE = '2026-12-06'
INPUTS = ROOT / 'data/regions/oceania-trails-inputs'
GEOD = Geod(ellps='WGS84')
OSM_CREDIT = 'Route alignment: OpenStreetMap contributors, ODbL.'
TA_CREDIT = 'Route alignment: Te Araroa Trust, official 2026–27 GPS data.'
MAORI_GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzĀĒĪŌŪāēīōū'

AUSTRALIA_BASE = 'https://download.geofabrik.de/australia-oceania/australia/'
NEW_ZEALAND_BASE = 'https://download.geofabrik.de/australia-oceania/new-zealand/'
SOURCE_PATHS = {
    'western-australia': INPUTS / 'western-australia-261206.osm.pbf',
    'victoria': INPUTS / 'victoria-261206.osm.pbf',
    'new-south-wales': INPUTS / 'new-south-wales-261206.osm.pbf',
    'new-zealand': INPUTS / 'new-zealand-261206.osm.pbf',
}


BIB_SPLITS = (
    ('Kalamunda', 116.1022069, -32.0038075),
    ('Dwellingup', 116.0680276, -32.7116497),
    ('Donnelly River Village', 115.9772850, -34.1017418),
    ('Walpole', 116.7310063, -34.9776796),
    ('Albany', 117.8836080, -35.0247822),
)
AAWT_SPLITS = (
    ('Walhalla', 146.4703459, -37.9383730),
    ('Mount Hotham', 147.1280943, -36.9752998),
    ('Dead Horse Gap', 148.2602271, -36.5243914),
    ('Tharwa', 149.0696159, -35.5097122),
)
TA_REGIONS = (
    ('Northland', 463), ('Auckland', 253), ('Waikato', 423),
    ('Whanganui', 370), ('Manawatū', 135), ('Wellington', 192),
    ('Marlborough', 292), ('Tasman', 113), ('Canterbury', 444),
    ('Otago', 231), ('Southland', 283),
)


def common(label, bundle, family, zone, country, sources, coverage, *, glyphs=None):
    overrides = {}
    if 'western-australia' in sources:
        overrides['western-australia'] = AUSTRALIA_BASE + 'western-australia/'
    if 'victoria' in sources:
        overrides['victoria'] = AUSTRALIA_BASE + 'victoria/'
    if 'new-south-wales' in sources:
        overrides['new-south-wales'] = AUSTRALIA_BASE + 'new-south-wales/'
    return {
        'label': label, 'bundle': bundle, 'family': family, 'zone': zone,
        'country': country, 'sources': sources,
        'base': NEW_ZEALAND_BASE if sources == ['new-zealand'] else AUSTRALIA_BASE,
        'overrides': overrides, 'cache': 'oceania-trails-inputs',
        'terrain_cache': 'oceania-trails-inputs', 'language': 'en',
        'glyphs': glyphs or 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
        'coverage': coverage, 'inspection': [], 'ice': country == 'New Zealand',
    }


EDITIONS = {}
for index, slug in enumerate(BIBBULMUN_TRACK):
    start, finish = BIB_SPLITS[index], BIB_SPLITS[index + 1]
    EDITIONS[slug] = {
        **common(
            f'Bibbulmun Track {index + 1}/4 {start[0]}–{finish[0]}',
            f'Bibbulmun-Track-{index + 1}-of-4', 5055 + index, 50, 'Australia',
            ['western-australia'],
            f'The Bibbulmun Track from {start[0]} to {finish[0]}, with 10 km of offline topographic coverage on each side of the mapped route.'),
        'routeName': 'Bibbulmun Track', 'official': 'https://exploreparks.dbca.wa.gov.au/trail/bibbulmun-track',
        'start': start, 'finish': finish,
    }

for index, slug in enumerate(AUSTRALIAN_ALPS_WALKING_TRACK):
    start, finish = AAWT_SPLITS[index], AAWT_SPLITS[index + 1]
    EDITIONS[slug] = {
        **common(
            f'Australian Alps Walking Track {index + 1}/3 {start[0]}–{finish[0]}',
            f'Australian-Alps-Walking-Track-{index + 1}-of-3', 5059 + index, 55,
            'Australia', ['victoria', 'new-south-wales'],
            f'The Australian Alps Walking Track from {start[0]} to {finish[0]}, with 10 km of offline topographic coverage on each side of the mapped route.'),
        'routeName': 'Australian Alps Walking Track',
        'official': 'https://theaustralianalpsnationalparks.org/experience/aawt/',
        'start': start, 'finish': finish,
    }

for index, (slug, (region_name, published_km)) in enumerate(zip(TE_ARAROA, TA_REGIONS)):
    EDITIONS[slug] = {
        **common(
            f'Te Araroa {index + 1}/11 {region_name}',
            f'Te-Araroa-{index + 1}-of-11-{region_name.replace("ū", "u")}',
            5062 + index, 60 if index < 6 else 59, 'New Zealand', ['new-zealand'],
            f'The official 2026–27 Te Araroa alignment through {region_name}, with 10 km of offline topographic coverage on each side of the route.',
            glyphs=MAORI_GLYPHS),
        'routeName': 'Te Araroa', 'official': 'https://www.teararoa.org.nz/notes-and-maps/',
        'publishedKm': published_km, 'taIndex': index,
    }

SINGLES = {
    'great-ocean-walk': common(
        'Great Ocean Walk', 'Great-Ocean-Walk', 5073, 54, 'Australia', ['victoria'],
        'The complete Great Ocean Walk from Apollo Bay to the Twelve Apostles, with 10 km of offline topographic coverage on each side of the route.'),
    'cape-to-cape-track': common(
        'Cape to Cape Track', 'Cape-to-Cape-Track', 5074, 50, 'Australia', ['western-australia'],
        'The complete Cape to Cape Track from Cape Naturaliste to Cape Leeuwin, with 10 km of offline topographic coverage on each side of the route.'),
    'paparoa-track': common(
        'Paparoa Track', 'Paparoa-Track', 5075, 59, 'New Zealand', ['new-zealand'],
        'The complete Paparoa Great Walk between Blackball and Punakaiki, with 10 km of offline topographic coverage on each side of the route.', glyphs=MAORI_GLYPHS),
    'lake-waikaremoana-track': common(
        'Lake Waikaremoana Track', 'Lake-Waikaremoana-Track', 5076, 60, 'New Zealand', ['new-zealand'],
        'The complete Lake Waikaremoana Great Walk in Te Urewera, with 10 km of offline topographic coverage on each side of the route.', glyphs=MAORI_GLYPHS),
    'rakiura-stewart-island': common(
        'Rakiura / Stewart Island', 'Rakiura-Stewart-Island', 5077, 59, 'New Zealand', ['new-zealand'],
        'Stewart Island / Rakiura as a broad walking area, with the complete Rakiura Great Walk outlined.', glyphs=MAORI_GLYPHS),
    'queen-charlotte-track': common(
        'Queen Charlotte Track', 'Queen-Charlotte-Track', 5078, 59, 'New Zealand', ['new-zealand'],
        'The complete Queen Charlotte Track from Ship Cove to Anakiwa, with 10 km of offline topographic coverage on each side of the route.', glyphs=MAORI_GLYPHS),
}
SINGLES['great-ocean-walk'].update(routeName='Great Ocean Walk', publishedKm=104,
    official='https://www.parks.vic.gov.au/places-to-see/parks/great-otway-national-park/things-to-do/great-ocean-walk')
SINGLES['cape-to-cape-track'].update(routeName='Cape to Cape Track', publishedKm=130,
    official='https://exploreparks.dbca.wa.gov.au/trail/cape-cape-track')
SINGLES['paparoa-track'].update(routeName='Paparoa Track', publishedKm=55,
    official='https://www.doc.govt.nz/paparoatrack')
SINGLES['lake-waikaremoana-track'].update(routeName='GW - 01 Lake Waikaremoana',
    overlayLabel='Lake Waikaremoana Track', publishedKm=46, official='https://www.doc.govt.nz/waikaremoana')
SINGLES['rakiura-stewart-island'].update(routeName='GW - 09 Rakiura Track',
    overlayLabel='Rakiura Track', publishedKm=32, official='https://www.doc.govt.nz/rakiuratrack',
    areaBounds=[166.85, -47.35, 168.35, -46.45])
SINGLES['queen-charlotte-track'].update(routeName='Queen Charlotte Track', publishedKm=73.5,
    official='https://www.doc.govt.nz/queen-charlotte-track')
EDITIONS.update(SINGLES)


def route_from_relation(paths, name):
    relations = {}
    root_id = None
    root_version = None
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        for relation in osmium.FileProcessor(str(path), osmium.osm.RELATION):
            tags = dict(relation.tags)
            if tags.get('route') in {'hiking', 'foot', 'walking'} or tags.get('type') == 'superroute':
                previous = relations.get(relation.id)
                record = (relation.version, tuple((member.type, member.ref) for member in relation.members), tags)
                if previous is None or relation.version > previous[0]:
                    relations[relation.id] = record
                if tags.get('name') == name and tags.get('route') in {'hiking', 'foot', 'walking'}:
                    root_id, root_version = relation.id, relation.version
    if root_id is None:
        raise ValueError(f'No OSM walking relation named {name!r}')
    remaining = [root_id]
    nested, way_ids = set(), set()
    while remaining:
        identifier = remaining.pop()
        if identifier in nested:
            continue
        nested.add(identifier)
        try:
            _version, members, _tags = relations[identifier]
        except KeyError as error:
            raise ValueError(f'Route relation {root_id} refers to missing relation {identifier}') from error
        for kind, reference in members:
            if kind == 'r':
                remaining.append(reference)
            elif kind == 'w':
                way_ids.add(reference)
    ways = {}
    for path in paths:
        for way in osmium.FileProcessor(str(path), osmium.osm.WAY):
            if way.id in way_ids:
                ways[way.id] = tuple(node.ref for node in way.nodes)
    missing = way_ids - set(ways)
    if missing:
        raise ValueError(f'OSM relation {root_id} is missing {len(missing)} route ways')
    node_ids = {node for refs in ways.values() for node in refs}
    nodes = {}
    for path in paths:
        for node in osmium.FileProcessor(str(path), osmium.osm.NODE):
            if node.id in node_ids:
                nodes[node.id] = (node.location.lon, node.location.lat)
    if node_ids - set(nodes):
        raise ValueError(f'OSM relation {root_id} is missing route node coordinates')
    lines = [LineString(nodes[node] for node in ways[identifier])
             for identifier in sorted(way_ids) if len(ways[identifier]) > 1]
    route = line_merge(union_all(lines))
    if route.is_empty or route.geom_type not in {'LineString', 'MultiLineString'}:
        raise ValueError(f'OSM relation {root_id} has no usable route line')
    return route, {
        'url': f'https://www.openstreetmap.org/relation/{root_id}',
        'relation': root_id, 'version': root_version,
        'attribution': 'OpenStreetMap contributors, ODbL',
        'sourceFiles': [str(path.relative_to(ROOT)) for path in paths],
    }


def routes_from_relation_ids(path, roots):
    """Resolve several nested OSM route relations with one set of PBF scans."""
    relations = {}
    for relation in osmium.FileProcessor(str(path), osmium.osm.RELATION):
        relations[relation.id] = tuple((member.type, member.ref) for member in relation.members)

    def way_members(root):
        remaining, visited, ways = [root], set(), set()
        while remaining:
            identifier = remaining.pop()
            if identifier in visited:
                continue
            visited.add(identifier)
            if identifier not in relations:
                raise ValueError(f'Te Araroa classifier relation {identifier} is missing')
            for kind, reference in relations[identifier]:
                if kind == 'r':
                    remaining.append(reference)
                elif kind == 'w':
                    ways.add(reference)
        return ways

    members = {root: way_members(root) for root in roots}
    required_ways = set.union(*members.values())
    ways = {way.id: tuple(node.ref for node in way.nodes)
            for way in osmium.FileProcessor(str(path), osmium.osm.WAY)
            if way.id in required_ways}
    required_nodes = {node for refs in ways.values() for node in refs}
    nodes = {node.id: (node.location.lon, node.location.lat)
             for node in osmium.FileProcessor(str(path), osmium.osm.NODE)
             if node.id in required_nodes}
    if required_ways - set(ways) or required_nodes - set(nodes):
        raise ValueError('Te Araroa classifier relation graph is incomplete')
    lines = {identifier: LineString(nodes[node] for node in refs)
             for identifier, refs in ways.items() if len(refs) > 1}
    return {root: line_merge(union_all([lines[identifier] for identifier in way_ids]))
            for root, way_ids in members.items()}


def as_line(route, name):
    if route.geom_type == 'LineString':
        return route
    parts = sorted(route.geoms, key=lambda item: item.length, reverse=True)
    longest = parts[0]
    total = sum(part.length for part in parts)
    if longest.length < total * 0.9:
        raise ValueError(f'{name} relation is unexpectedly disconnected')
    return longest


def orient(route, start):
    coordinates = list(route.coords)
    start_point = Point(start[1], start[2])
    if Point(coordinates[-1]).distance(start_point) < Point(coordinates[0]).distance(start_point):
        coordinates.reverse()
    return LineString(coordinates)


def split_route(route, points, crs):
    metric = transform(route, Transformer.from_crs(4326, crs, always_xy=True).transform,
                       interleaved=False)
    transformer = Transformer.from_crs(4326, crs, always_xy=True)
    distances = [metric.project(Point(*transformer.transform(lon, lat))) for _name, lon, lat in points]
    if distances != sorted(distances):
        raise ValueError('Route split points are not in route order')
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    return [transform(substring(metric, distances[index], distances[index + 1]), reverse,
                      interleaved=False) for index in range(len(points) - 1)]


def split_route_axis(route, points, crs):
    """Split a mapped route network along the ordered terminus-to-terminus axis."""
    forward = Transformer.from_crs(4326, crs, always_xy=True)
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    projected = transform(route, forward.transform, interleaved=False)
    projected_points = [Point(*forward.transform(lon, lat)) for _name, lon, lat in points]
    start, finish = projected_points[0], projected_points[-1]
    dx, dy = finish.x - start.x, finish.y - start.y
    magnitude = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / magnitude, dy / magnitude

    def scalar(point):
        return (point.x - start.x) * ux + (point.y - start.y) * uy

    thresholds = [scalar(point) for point in projected_points]
    if thresholds != sorted(thresholds):
        raise ValueError('Route split points are not ordered on the route axis')
    groups = [[] for _ in range(len(points) - 1)]
    parts = projected.geoms if projected.geom_type == 'MultiLineString' else [projected]
    for part in parts:
        coordinates = list(part.coords)
        for first, second in zip(coordinates, coordinates[1:]):
            midpoint = Point((first[0] + second[0]) / 2, (first[1] + second[1]) / 2)
            index = max(0, min(len(groups) - 1, bisect_right(thresholds, scalar(midpoint)) - 1))
            groups[index].append(LineString((first, second)))
    return [transform(line_merge(union_all(lines)), reverse, interleaved=False)
            for lines in groups]


def te_araroa_routes():
    archive = INPUTS / 'te-araroa-2026-27.zip'
    if not archive.is_file():
        raise FileNotFoundError(archive)
    with ZipFile(archive) as source:
        name, = [item for item in source.namelist() if item.lower().endswith('.gpx')]
        root = ET.fromstring(source.read(name))
    grouped = [[] for _ in TE_ARAROA]
    classifier_ids = (9581690, 9591890, 9623302, 9631596, 9551588,
                      19440380, 10992547, 10992548, 10992549, 10992550)
    classifier_routes = routes_from_relation_ids(SOURCE_PATHS['new-zealand'], classifier_ids)
    project = Transformer.from_crs(4326, 2193, always_xy=True).transform
    classifiers = [transform(classifier_routes[identifier], project, interleaved=False)
                   for identifier in classifier_ids]
    for track in root.findall('.//{*}trk'):
        track_name = track.findtext('{*}name') or 'Te Araroa'
        for segment in track.findall('{*}trkseg'):
            coordinates = [(float(point.attrib['lon']), float(point.attrib['lat']))
                           for point in segment.findall('{*}trkpt')]
            if len(coordinates) < 2:
                continue
            line = LineString(coordinates)
            midpoint = line_interpolate_point(line, 0.5, normalized=True)
            metric_midpoint = transform(midpoint, project, interleaved=False)
            old_index = min(range(len(classifiers)),
                            key=lambda candidate: classifiers[candidate].distance(metric_midpoint))
            if old_index < 3:
                index = old_index
            elif old_index == 3:
                index = 3 if midpoint.y > -40.18 else 4
            else:
                index = old_index + 1
            grouped[index].append((track_name, line))
    if any(not lines for lines in grouped):
        raise ValueError('Official Te Araroa GPX did not populate every region')
    source = {
        'url': 'https://www.teararoa.org.nz/wp-content/uploads/2026/06/TeAraroaTrail_2026_27.zip',
        'path': str(archive.relative_to(ROOT)), 'bytes': archive.stat().st_size,
        'sha256': digest(archive), 'attribution': TA_CREDIT,
        'season': '2026–27', 'version': 45,
    }
    return grouped, source


def route_point(route, fraction):
    point = line_interpolate_point(route, fraction, normalized=True)
    return point.x, point.y


def write_route_edition(slug, edition, named_lines, source, *, area=False):
    lines = [line for _name, line in named_lines]
    route = union_all(lines)
    crs = f'EPSG:{32700 + edition["zone"]}'
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    projected_lines = [transform(line, forward, interleaved=False) for line in lines]
    length_km = sum(line.length for line in projected_lines) / 1000
    # Te Araroa's published regional totals include transfers and section
    # accounting that do not always appear as drawn GPX lines. The official
    # GPX itself is authoritative for map geometry; distance checks below are
    # reserved for the single, continuously measured routes.
    if (edition.get('publishedKm') and 'taIndex' not in edition
            and not edition['publishedKm'] * 0.70 <= length_km <= edition['publishedKm'] * 1.35):
        raise ValueError(f'{slug}: {length_km:.1f} km differs from published {edition["publishedKm"]} km')

    if area:
        bounds = edition['areaBounds']
        coverage = box(*bounds)
        coverage_metric = transform(coverage, forward, interleaved=False)
    else:
        simplified = [line.simplify(100, preserve_topology=False) for line in projected_lines]
        coverage_metric = union_all(simplified).buffer(10_000, quad_segs=16)
        coverage = transform(coverage_metric, reverse, interleaved=False)
        bounds = list(coverage.bounds)
        samples = MultiPoint([
            line_interpolate_point(line, index / max(2, ceil(line.length / 1000)), normalized=True)
            for line in projected_lines
            for index in range(max(2, ceil(line.length / 1000)) + 1)
        ])
        if not coverage_metric.covers(samples):
            raise ValueError(f'{slug}: route buffer excludes route samples')

    out = ROOT / 'regions' / slug
    out.mkdir(parents=True, exist_ok=True)
    overlay_id = 'oceania-trail-route'
    overlay_features = [feature(edition.get('overlayLabel', edition['routeName']), line)
                        for _name, line in named_lines]
    save_collection(out / f'{overlay_id}.geojson', overlay_features)
    if not area:
        save_collection(out / 'coverage.geojson', [feature('10 km route corridor', coverage)])
        save_collection(out / 'coverage-mask.geojson',
                        [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
        save_collection(out / 'park-boundary.geojson', [])
    record = {
        'format': 'openbaremap-route-area-v1' if area else 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(), 'sources': [source],
        'reference': {'url': edition['official'], 'purpose': 'Current official route description and status'},
        'attribution': TA_CREDIT if slug.startswith('te-araroa-') else OSM_CREDIT,
        'routeLengthKilometres': round(length_km, 2),
        'routeSHA256': digest(out / f'{overlay_id}.geojson'),
        'note': ('The map covers the wider island walking area and separately outlines the Great Walk.'
                 if area else 'The published map footprint is a 10 km buffer around the route alignment.'),
    }
    if not area:
        record.update(bufferMetres=10_000, bufferCRS=crs,
                      coverageSquareKilometres=round(coverage_metric.area / 1e6, 1),
                      coverageSHA256=digest(out / 'coverage.geojson'))
    write(out / 'boundary-source.json', record)

    combined = line_merge(route)
    display = (combined if combined.geom_type == 'LineString'
               else max(combined.geoms, key=lambda item: item.length))
    start = route_point(display, 0)
    middle = route_point(display, 0.5)
    finish = route_point(display, 1)
    config = {
        **edition, 'bounds': bounds, 'date': SOURCE_DATE,
        'destinations': {
            'start': ('Route start', *start), 'middle': ('Route midpoint', *middle),
            'finish': ('Route finish', *finish),
        },
    }
    prepare(slug, config)
    profile_path = out / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = coverage_metric.bounds
    profile.update(
        country=edition['country'],
        projectedCRS=crs, gridCRS=crs,
        gridName=f'WGS 84 / UTM zone {edition["zone"]}S',
        gridExtent=[floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                    floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        routeOverlayId=overlay_id, routeOverlayLabel=edition.get('overlayLabel', edition['routeName']),
        boundaryAttribution=record['attribution'],
        destinations={**profile['destinations'], 'island': [*middle, 8]},
        # Route termini are often on beaches, ferry wharves or other coastal
        # pixels that disappear from the low-zoom land mask. Validate the
        # overview background at the route midpoint instead.
        overviewLandAnchors={'route midpoint': [*middle]},
        garminName=('OpenBareMap ' + edition['label'])[:50],
        optionalBasemapLayers=[
            'water_name', 'cycling_route', 'ferry', 'island_name', 'railway',
            'station', 'hiking_route', 'boundary', 'natural_line',
        ],
    )
    if area:
        profile.update(routeOverlay=True)
    else:
        profile.update(routeCorridor=True, routeBufferMetres=10_000,
                       routeContinuityMaxMetres=250, coverageBoundary=True,
                       coverageBoundaryLabel='10 km map coverage limit')
    write(profile_path, profile)
    print(f'{edition["label"]}: {length_km:.1f} km route', flush=True)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, edition in EDITIONS.items():
        family = edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10_000 + 9_999,
                    'tileStartId': family * 10_000 + 1}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    identities_path.write_text(json.dumps(identities, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    oceania = next(group for group in groups if group['label'] == 'Oceania')
    oceania['regions'].extend(slug for slug in EDITIONS if slug not in oceania['regions'])
    groups_path.write_text('[\n' + ',\n'.join(
        '  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {item['id']: item for item in json.loads(previews_path.read_text())}
    for slug, edition in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': edition['label'], 'url': preview_url(slug)}
    previews_path.write_text(json.dumps(list(previews.values()), ensure_ascii=True, indent=2) + '\n')


def main():
    if tuple(EDITIONS) != OCEANIA_TRAILS:
        raise ValueError('Oceania trail edition order differs from the registry')

    bib, bib_source = route_from_relation([SOURCE_PATHS['western-australia']], 'Bibbulmun Track')
    for slug, route in zip(BIBBULMUN_TRACK,
                           split_route_axis(bib, BIB_SPLITS, 'EPSG:32750')):
        write_route_edition(slug, EDITIONS[slug], [('Bibbulmun Track', route)], bib_source)

    aawt, aawt_source = route_from_relation(
        [SOURCE_PATHS['victoria'], SOURCE_PATHS['new-south-wales']],
        'Australian Alps Walking Track')
    for slug, route in zip(AUSTRALIAN_ALPS_WALKING_TRACK,
                           split_route_axis(aawt, AAWT_SPLITS, 'EPSG:32755')):
        write_route_edition(slug, EDITIONS[slug], [('Australian Alps Walking Track', route)], aawt_source)

    ta_routes, ta_source = te_araroa_routes()
    for slug, lines in zip(TE_ARAROA, ta_routes):
        write_route_edition(slug, EDITIONS[slug], lines, ta_source)

    for slug in SINGLES:
        edition = EDITIONS[slug]
        route, source = route_from_relation([SOURCE_PATHS[item] for item in edition['sources']],
                                             edition['routeName'])
        named = [(edition.get('overlayLabel', edition['routeName']), part)
                 for part in (route.geoms if route.geom_type == 'MultiLineString' else [route])]
        write_route_edition(slug, edition, named, source,
                            area=slug == 'rakiura-stewart-island')

    register()
    print('Prepared 24 Oceania trail editions with Garmin families 5055–5078.')


if __name__ == '__main__':
    main()
