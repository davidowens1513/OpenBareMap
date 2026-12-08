#!/usr/bin/env python3
"""Prepare unpublished polyline-trail projects for the post-iOS-2.0.2 queue.

This command deliberately stops at local preparation.  It creates route geometry,
coverage corridors and regional profiles, plus an explicit publication-hold
record.  It does not stage a website, alter a live catalogue, upload, deploy,
commit or push anything.
"""

from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import re
import unicodedata
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import osmium
from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, MultiLineString, shape
from shapely.ops import substring

from openbaremap import ROOT, digest, write
from prepare_british_long_routes import relation_geometries
from prepare_eight_map_release import prepare as prepare_profile
from prepare_iberian_caminos import feature, save_collection


SOURCE_DATE = '2026-12-06'
INPUTS = ROOT / 'data/regions/pending-polyline-trails-inputs'
WORK = ROOT / 'work/pending-polyline-trails'
BUFFER_METRES = 10_000
OSM_CREDIT = 'Route alignment: OpenStreetMap contributors, ODbL.'


def bundle_name(label):
    label = label.translate(str.maketrans({'Ø': 'O', 'ø': 'o', '–': '-'}))
    ascii_label = unicodedata.normalize('NFKD', label).encode('ascii', 'ignore').decode()
    ascii_label = ascii_label.replace('/', '-of-').replace('&', 'and')
    return re.sub(r'[^A-Za-z0-9]+', '-', ascii_label).strip('-')

ROUTE_INPUTS = {
    'gr20': ROOT / 'data/regions/corsica/corse-261117.osm.pbf',
    'alps': ROOT / 'data/regions/alps/alps-261116.osm.pbf',
    'new-mexico': ROOT / 'data/regions/us-park-walking-inputs/new-mexico-261129.osm.pbf',
    'new-zealand': ROOT / 'data/regions/oceania-trails-inputs/new-zealand-261206.osm.pbf',
    'iceland': ROOT / 'data/regions/iceland-southern-highlands/iceland-261121.osm.pbf',
    'south-australia': INPUTS / 'geofabrik/south-australia-261207.osm.pbf',
    'south-korea': INPUTS / 'geofabrik/south-korea-261207.osm.pbf',
    'norway': ROOT / 'data/regions/norway/norway-261113.osm.pbf',
    'sweden': ROOT / 'data/regions/northern-kungsleden/sweden-261129.osm.pbf',
    **{
        state: ROOT / f'data/regions/us-national-parks/{state}-261120.osm.pbf'
        for state in ('arizona', 'colorado', 'idaho', 'montana', 'washington', 'wyoming')
    },
}

OFFICIAL = {
    'continental-divide-trail': 'https://continentaldividetrail.org/maps-and-data/',
    'gr20': 'https://www.pnr.corsica/GR20-Le-GR20_a95.html',
    'via-alpina-red-trail': 'https://www.via-alpina.org/via-alpina/',
    'wales-coast-path': 'https://www.walescoastpath.gov.uk/',
    'arizona-trail': 'https://aztrail.org/explore/maps/',
    'pacific-northwest-trail': 'https://www.pnt.org/pnta/know-before-you-go/maps/',
    'tour-du-mont-blanc': 'https://www.autourdumontblanc.com/',
    'new-zealand-great-walks': 'https://www.doc.govt.nz/parks-and-recreation/things-to-do/walking-and-tramping/great-walks/',
    'st-olav-ways': 'https://www.pilegrimsleden.no/en/articles/hvilken-led-passer-best-for-deg',
    'laugavegur-fimmvorduhals': 'https://www.fi.is/en/hiking-trails/trails/view/laugavegur',
    'heysen-trail': 'https://heysentrail.asn.au/walking-the-heysen-trail/prepare-to-walk-the-trail/maps/',
    'maclehose-trail': 'https://www.afcd.gov.hk/english/country/cou_vis/cou_vis_rec/cou_vis_rec.html',
    'jeju-olle': 'https://www.jejuolle.org/trail',
}


def line_parts(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type == 'LineString':
        return [geometry]
    if geometry.geom_type in {'MultiLineString', 'GeometryCollection'}:
        return [line for part in geometry.geoms for line in line_parts(part)]
    return []


def lines_only(geometry, *, minimum=0):
    lines = [line for line in line_parts(geometry) if line.length > minimum]
    if not lines:
        raise ValueError('Spatial split produced no route linework')
    return line_merge(union_all(lines))


def relation_route(paths, roots, cache_name=None):
    cache = WORK / 'source-routes' / f'{cache_name}.geojson' if cache_name else None
    cache_meta = WORK / 'source-routes' / f'{cache_name}.json' if cache_name else None
    if cache and cache.is_file() and cache_meta.is_file():
        collection = json.loads(cache.read_text())
        route = line_merge(union_all([shape(item['geometry']) for item in collection['features']]))
        return route, json.loads(cache_meta.read_text())['relationVersions']
    resolved = relation_geometries(paths, set(roots))
    route = line_merge(union_all([resolved[root][0] for root in roots]))
    versions = {}
    for root in roots:
        versions.update(resolved[root][1])
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        save_collection(cache, [feature(cache_name, route)])
        write(cache_meta, {
            'roots': list(roots), 'relationVersions': versions,
            'sourceFiles': [str(path.relative_to(ROOT)) for path in paths],
            'sourceSHA256': {str(path.relative_to(ROOT)): digest(path) for path in paths},
        })
    return route, versions


def xml_full_route(path, root_id):
    """Resolve one self-contained OSM /relation/{id}/full response."""
    document = ET.parse(path).getroot()
    nodes = {int(node.attrib['id']): (float(node.attrib['lon']), float(node.attrib['lat']))
             for node in document.findall('node')}
    ways = {int(way.attrib['id']): tuple(int(node.attrib['ref']) for node in way.findall('nd'))
            for way in document.findall('way')}
    relations = {
        int(relation.attrib['id']): (
            int(relation.attrib['version']),
            tuple((member.attrib['type'][0], int(member.attrib['ref']),
                   member.attrib.get('role', ''))
                  for member in relation.findall('member')),
        )
        for relation in document.findall('relation')
    }
    pending, seen, wanted, versions = [root_id], set(), set(), {}
    while pending:
        identifier = pending.pop()
        if identifier in seen:
            continue
        seen.add(identifier)
        if identifier not in relations:
            raise ValueError(f'Full OSM response for {root_id} omits relation {identifier}')
        version, members = relations[identifier]
        versions[str(identifier)] = version
        for kind, reference, role in members:
            if role in {'alternative', 'alternate'}:
                continue
            if kind == 'r':
                pending.append(reference)
            elif kind == 'w':
                wanted.add(reference)
    if missing := wanted - set(ways):
        raise ValueError(f'Full OSM response for {root_id} omits {len(missing)} ways')
    required_nodes = {node for identifier in wanted for node in ways[identifier]}
    if missing := required_nodes - set(nodes):
        raise ValueError(f'Full OSM response for {root_id} omits {len(missing)} nodes')
    lines = [LineString(nodes[node] for node in ways[identifier])
             for identifier in wanted if len(ways[identifier]) > 1]
    return line_merge(union_all(lines)), versions


def xml_ordered_route_parts(path, root_id):
    """Expand an ordered relation tree without joining gaps between OSM ways."""
    document = ET.parse(path).getroot()
    nodes = {int(node.attrib['id']): (float(node.attrib['lon']), float(node.attrib['lat']))
             for node in document.findall('node')}
    ways = {int(way.attrib['id']): tuple(int(node.attrib['ref']) for node in way.findall('nd'))
            for way in document.findall('way')}
    relations = {
        int(relation.attrib['id']): (
            int(relation.attrib['version']),
            tuple((member.attrib['type'][0], int(member.attrib['ref']),
                   member.attrib.get('role', ''))
                  for member in relation.findall('member')),
        )
        for relation in document.findall('relation')
    }
    versions = {}

    def expand(identifier, stack=()):
        if identifier in stack:
            raise ValueError(f'OSM relation cycle at {identifier}')
        if identifier not in relations:
            raise ValueError(f'Full OSM response for {root_id} omits relation {identifier}')
        version, members = relations[identifier]
        versions[str(identifier)] = version
        result = []
        for kind, reference, role in members:
            if role in {'alternative', 'alternate'}:
                continue
            if kind == 'r':
                result.extend(expand(reference, (*stack, identifier)))
            elif kind == 'w':
                result.append(reference)
        return result

    ordered = expand(root_id)
    if missing := set(ordered) - set(ways):
        raise ValueError(f'Full OSM response for {root_id} omits {len(missing)} ways')
    parts = []
    previous = None
    for identifier in ordered:
        coordinates = [nodes[node] for node in ways[identifier]]
        if len(coordinates) < 2:
            continue
        if previous is not None:
            forward = Point(coordinates[0]).distance(Point(previous))
            reverse = Point(coordinates[-1]).distance(Point(previous))
            if reverse < forward:
                coordinates.reverse()
        line = LineString(coordinates)
        parts.append(line)
        previous = coordinates[-1]
    return parts, versions


def split_ordered_parts(parts, crs, count):
    """Split ordered OSM ways by walked distance while preserving real gaps."""
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    projected = [transform(part, forward, interleaved=False) for part in parts]
    total = sum(part.length for part in projected)
    result = []
    for index in range(count):
        lower, upper = total * index / count, total * (index + 1) / count
        selected = []
        travelled = 0
        for part in projected:
            start, end = travelled, travelled + part.length
            travelled = end
            if end <= lower or start >= upper:
                continue
            piece = substring(part, max(0, lower - start), min(part.length, upper - start))
            if not piece.is_empty and piece.length:
                selected.extend(line_parts(piece))
        geometry = selected[0] if len(selected) == 1 else MultiLineString(selected)
        result.append(transform(geometry, reverse, interleaved=False))
    return result


def xml_relation_route(roots):
    all_lines, versions, paths = [], {}, []
    for root_id in roots:
        path = INPUTS / 'osm-relations' / f'{root_id}-full.osm'
        paths.append(path)
        route, relation_versions = xml_full_route(path, root_id)
        all_lines.extend(line_parts(route))
        versions.update(relation_versions)
    return line_merge(union_all(all_lines)), versions, paths


def clip_latitude(route, south, north):
    return lines_only(route.intersection(box(-180, south, 180, north)))


def clip_longitude(route, west, east):
    return lines_only(route.intersection(box(west, -85, east, 85)))


def route_length(geometry, crs):
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    projected = transform(geometry, project, interleaved=False)
    return sum(line.length for line in line_parts(projected))


def snap(route, coordinate, crs):
    forward = Transformer.from_crs(4326, crs, always_xy=True)
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    projected = transform(route, forward.transform, interleaved=False)
    point = Point(*forward.transform(*coordinate))
    line = min(line_parts(projected), key=lambda item: item.distance(point))
    result = transform(line_interpolate_point(line, line.line_locate_point(point)),
                       reverse, interleaved=False)
    return result.x, result.y


def midpoint(route, crs):
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    projected = transform(route, forward, interleaved=False)
    line = max(line_parts(projected), key=lambda item: item.length)
    point = transform(line_interpolate_point(line, .5, normalized=True), reverse,
                      interleaved=False)
    return point.x, point.y


def source_settings(sources):
    us = {'new-mexico', 'colorado', 'idaho', 'montana', 'washington', 'wyoming', 'arizona'}
    if set(sources) <= us:
        base = 'https://download.geofabrik.de/north-america/us/'
        return base, {source: base + source + '/' for source in sources}
    roots = {'austria', 'slovenia', 'switzerland', 'liechtenstein', 'monaco'}
    overrides = {}
    for source in sources:
        if source in roots:
            overrides[source] = 'https://download.geofabrik.de/europe/'
        elif source == 'bayern':
            overrides[source] = 'https://download.geofabrik.de/europe/germany/bayern/'
        elif source in {'nord-est', 'nord-ovest'}:
            overrides[source] = f'https://download.geofabrik.de/europe/italy/{source}/'
        elif source in {'rhone-alpes', 'provence-alpes-cote-d-azur'}:
            overrides[source] = f'https://download.geofabrik.de/europe/france/{source}/'
        elif source == 'corse':
            overrides[source] = 'https://download.geofabrik.de/europe/france/'
        elif source == 'wales':
            overrides[source] = 'https://download.geofabrik.de/europe/united-kingdom/'
        elif source in {'norway', 'sweden', 'iceland'}:
            overrides[source] = f'https://download.geofabrik.de/europe/{source}/'
        elif source == 'new-zealand':
            overrides[source] = 'https://download.geofabrik.de/australia-oceania/new-zealand/'
        elif source == 'south-australia':
            overrides[source] = ('https://download.geofabrik.de/australia-oceania/australia/'
                                 'south-australia/')
        elif source == 'south-korea':
            overrides[source] = 'https://download.geofabrik.de/asia/south-korea/'
        elif source == 'china':
            overrides[source] = 'https://download.geofabrik.de/asia/china/'
        else:
            raise ValueError(f'No Geofabrik base configured for {source}')
    if set(sources) <= {'new-zealand', 'south-australia'}:
        return 'https://download.geofabrik.de/australia-oceania/', overrides
    if set(sources) <= {'south-korea', 'china'}:
        return 'https://download.geofabrik.de/asia/', overrides
    return 'https://download.geofabrik.de/europe/', overrides


def emit(spec, route, provenance):
    slug = spec['slug']
    zone = spec['zone']
    crs = spec.get('crs', f'EPSG:{32600 + zone}')
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(route, forward, interleaved=False)
    length = sum(line.length for line in line_parts(metric))
    if length < 20_000:
        raise ValueError(f'{slug}: route is implausibly short ({length / 1000:.1f} km)')
    coverage_metric = union_all(line_parts(metric)).buffer(BUFFER_METRES, quad_segs=16)
    coverage = transform(coverage_metric, reverse, interleaved=False)
    display = transform(lines_only(metric.simplify(5, preserve_topology=True)), reverse,
                        interleaved=False)
    start = snap(route, spec['start'][1:], crs)
    finish = snap(route, spec['finish'][1:], crs)
    middle = midpoint(route, crs)

    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    route_path = directory / 'camino-route.geojson'
    coverage_path = directory / 'coverage.geojson'
    save_collection(route_path, [feature(spec['overlay'], display)])
    save_collection(coverage_path, [feature('10 km route corridor', coverage)])
    save_collection(directory / 'coverage-mask.geojson',
                    [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
    save_collection(directory / 'park-boundary.geojson', [])
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'status': 'unpublished; held for iOS 2.0.2 approval',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'attribution': provenance['attribution'],
        'routeSource': provenance,
        'officialReference': {'url': spec['official'], 'purpose': 'Official scope and status'},
        'splitStart': spec['start'][0], 'splitEnd': spec['finish'][0],
        'bufferMetres': BUFFER_METRES, 'bufferCRS': crs,
        'routeLengthKilometres': round(length / 1000, 2),
        'coverageSquareKilometres': round(coverage_metric.area / 1e6, 1),
        'routeSHA256': digest(route_path), 'coverageSHA256': digest(coverage_path),
        'note': 'Only source route linework is drawn; no straight connectors are invented.',
    })

    west, south, east, north = coverage.bounds
    terrain = [floor(west), floor(south), ceil(east), ceil(north)]
    xmin, ymin, xmax, ymax = coverage_metric.bounds
    sources = list(spec['sources'])
    base, overrides = source_settings(sources)
    stops = {
        'start': (spec['start'][0], *start),
        'middle': ('Route midpoint', *middle),
        'finish': (spec['finish'][0], *finish),
    }
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'], 'family': spec['family'],
        'zone': zone, 'bounds': list(coverage.bounds), 'date': SOURCE_DATE,
        'sources': sources, 'base': base, 'overrides': overrides,
        'cache': 'pending-polyline-trails-inputs',
        'terrain_cache': 'pending-polyline-trails-inputs', 'language': spec.get('language', 'en'),
        'glyphs': spec.get('glyphs', 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'),
        'country': spec['country'], 'coverage': spec['coverage'],
        'destinations': stops, 'inspection': spec.get('inspection', ()),
        'ice': spec.get('ice', False),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    profile.update({
        'country': spec['country'], 'projectedCRS': crs, 'gridCRS': crs,
        'gridName': spec.get('gridName', f'WGS 84 / UTM zone {zone}N'),
        'gridExtent': [floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        'clipSource': True, 'clipBasemap': True, 'ignoreSourceHeaderBounds': True,
        'routeCorridor': True, 'routeBufferMetres': BUFFER_METRES,
        'coverageBoundary': True, 'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayLabel': spec['overlay'], 'boundaryAttribution': provenance['attribution'],
        'garminUseSourceOutline': True, 'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True,
        'overviewLandAnchors': {
            spec.get('overviewLandAnchorLabel', 'route midpoint'):
                list(spec.get('overviewLandAnchor', middle)),
        },
        'destinations': {**profile['destinations'], 'island': [*middle, spec.get('zoom', 8)]},
        'garminName': spec['garminName'],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry', 'cycling_route',
                                  'island_name', 'boundary', 'hiking_route', 'natural_line'],
        'publicationHold': {'reason': 'Awaiting iOS 2.0.2 approval',
                            'publish': False, 'deploy': False},
    })
    write(profile_path, profile)
    print(f'{spec["label"]}: {length / 1000:,.1f} km', flush=True)
    return {
        'region': slug, 'label': spec['label'], 'familyId': spec['family'],
        'routeLengthKilometres': round(length / 1000, 2),
        'routeSHA256': digest(route_path), 'status': 'prepared; publication held',
    }


def numbered(project, index, total, start, finish, family, zone, sources, country,
             *, language='en', glyphs=None, ice=False):
    number = f'{index}/{total}'
    label = f'{project} {number} {start[0]}–{finish[0]}'
    slug_project = project.lower().replace('’', '').replace(' ', '-').replace('(', '').replace(')', '')
    slug = f'{slug_project}-{index}-{start[0]}-{finish[0]}'.lower()
    slug = ''.join(character if character.isalnum() else '-' for character in slug)
    slug = '-'.join(filter(None, slug.split('-')))
    return {
        'slug': slug, 'label': label, 'overlay': label,
        'bundle': f'{project.replace(" ", "-")}-{index}-of-{total}',
        'family': family, 'zone': zone, 'sources': sources, 'country': country,
        'start': start, 'finish': finish,
        'coverage': f'{project} from {start[0]} to {finish[0]}, with 10 km of offline topographic coverage on each side of the mapped route.',
        'official': OFFICIAL[slug_project], 'language': language,
        'glyphs': glyphs or 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
        'ice': ice, 'garminName': f'OpenBareMap {project} {index}-{total}'[:50],
    }


def gpx_route(path):
    root = ET.parse(path).getroot()
    segments = []
    for segment in root.findall('.//{*}trkseg'):
        coordinates = [(float(point.attrib['lon']), float(point.attrib['lat']))
                       for point in segment.findall('{*}trkpt')]
        if len(coordinates) > 1:
            segments.append(LineString(coordinates))
    if len(segments) != 1:
        raise ValueError(f'Expected one GPX track segment in {path}, found {len(segments)}')
    return segments[0]


def kml_route(path):
    root = ET.parse(path).getroot()
    lines = []
    for node in root.findall('.//{*}LineString/{*}coordinates'):
        coordinates = []
        for token in (node.text or '').split():
            lon, lat, *_rest = token.split(',')
            coordinates.append((float(lon), float(lat)))
        if len(coordinates) > 1:
            lines.append(LineString(coordinates))
    if not lines:
        raise ValueError(f'No KML route linework in {path}')
    return line_merge(union_all(lines))


def set_member(set_name, title, index, total, slug, family, zone, sources, country,
               start, finish, coverage, *, language='en', glyphs=None, ice=False,
               official=None, crs=None, grid_name=None, numbered=True):
    label = f'{set_name} {index}/{total} {title}' if numbered else title
    spec = {
        'slug': slug, 'label': label, 'overlay': title,
        'bundle': (f'{set_name.replace(" ", "-")}-{index}-of-{total}' if numbered
                   else title.replace(' ', '-')),
        'family': family, 'zone': zone, 'sources': sources, 'country': country,
        'start': start, 'finish': finish, 'coverage': coverage,
        'official': official or OFFICIAL[set_name.lower().replace(' ', '-')],
        'language': language,
        'glyphs': glyphs or 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
        'ice': ice, 'garminName': (f'OpenBareMap {label}' if not numbered else
                                  f'OpenBareMap {title} {index}-{total}')[:50],
    }
    if crs:
        spec['crs'] = crs
    if grid_name:
        spec['gridName'] = grid_name
    return spec


def pinned_file_source(path, url, attribution, **extra):
    return {
        'url': url, 'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
        'attribution': attribution, **extra,
    }


def named_way_route(path, needles, bounds, cache_name=None):
    """Collect explicitly named OSM route ways inside a tight geographic bound."""
    cache = WORK / 'source-routes' / f'{cache_name}.geojson' if cache_name else None
    cache_meta = WORK / 'source-routes' / f'{cache_name}.json' if cache_name else None
    if cache and cache.is_file() and cache_meta.is_file():
        collection = json.loads(cache.read_text())
        route = line_merge(union_all([shape(item['geometry'])
                                      for item in collection['features']]))
        return route, json.loads(cache_meta.read_text())['wayVersions']
    west, south, east, north = bounds
    lines, versions = [], {}
    for item in osmium.FileProcessor(str(path)).with_locations():
        if item.type_str() != 'w':
            continue
        tags = dict(item.tags)
        searchable = ' '.join(str(tags.get(key, '')) for key in
                              ('name', 'name:en', 'ref', 'route_ref')).lower()
        if not any(needle.lower() in searchable for needle in needles):
            continue
        coordinates = [(node.lon, node.lat) for node in item.nodes
                       if node.location.valid()]
        if len(coordinates) < 2:
            continue
        if not any(west <= lon <= east and south <= lat <= north
                   for lon, lat in coordinates):
            continue
        lines.append(LineString(coordinates))
        versions[str(item.id)] = item.version
    if not lines:
        raise ValueError(f'No explicitly named OSM ways found in {path}')
    route = line_merge(union_all(lines))
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        save_collection(cache, [feature(cache_name, route)])
        write(cache_meta, {
            'wayVersions': versions, 'sourceFile': str(path.relative_to(ROOT)),
            'sourceSHA256': digest(path),
        })
    return route, versions


def arizona_route():
    path = INPUTS / 'arizona-trail-2026-09-04.kmz'
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read('doc.kml'))
    lines = []
    for item in root.findall('.//{*}LineString'):
        coordinates = []
        for token in (item.findtext('{*}coordinates') or '').split():
            lon, lat, *_rest = token.split(',')
            coordinates.append((float(lon), float(lat)))
        if len(coordinates) > 1:
            lines.append(LineString(coordinates))
    if len(lines) < 40:
        raise ValueError('Official Arizona Trail KMZ no longer contains all passage lines')
    return line_merge(union_all(lines)), {
        'url': 'https://aztrailmedia.s3.us-west-1.amazonaws.com/wp-content/uploads/2018/04/Arizona-National-Scenic-Trail.kmz',
        'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
        'attribution': 'Route alignment: Arizona Trail Association official KMZ.',
        'note': 'All official passage LineStrings are retained; gaps are not bridged.',
    }


def wales_route():
    path = INPUTS / 'wales-coast-path-2026-12-07.geojson'
    collection = json.loads(path.read_text())
    reverse = Transformer.from_crs(27700, 4326, always_xy=True).transform
    lines = [transform(shape(item['geometry']), reverse, interleaved=False)
             for item in collection['features'] if item['properties']['status'] == 'Main']
    return line_merge(union_all(lines)), {
        'url': ('https://datamap.gov.wales/geoserver/ows?service=WFS&version=1.0.0&'
                'request=GetFeature&typename=inspire-nrw%3ANRW_WALES_COASTAL_PATH&'
                'outputFormat=json&srsName=EPSG%3A27700'),
        'path': str(path.relative_to(ROOT)), 'sha256': digest(path),
        'license': 'Open Government Licence for Public Sector Information',
        'attribution': 'Route alignment: Natural Resources Wales / DataMapWales, OGL.',
        'note': 'Main-status official linework is retained; alternatives are excluded.',
    }


def relation_source(name, roots, paths, versions):
    return {
        'relations': list(roots),
        'urls': [f'https://www.openstreetmap.org/relation/{root}' for root in roots],
        'relationVersions': versions,
        'sourceFiles': [str(path.relative_to(ROOT)) for path in paths],
        'sourceSHA256': {str(path.relative_to(ROOT)): digest(path) for path in paths},
        'attribution': OSM_CREDIT,
        'note': f'Pinned OSM relation graph for {name}; no inferred connectors.',
    }


def prepared_route(slug):
    """Reuse a verified local overlay when only release metadata is being regenerated."""
    directory = ROOT / 'regions' / slug
    route_path = directory / 'camino-route.geojson'
    source_path = directory / 'boundary-source.json'
    if not route_path.is_file() or not source_path.is_file():
        return None
    collection = json.loads(route_path.read_text())
    route = line_merge(union_all([shape(item['geometry']) for item in collection['features']]))
    source = json.loads(source_path.read_text())['routeSource']
    return route, source


def prepare_all():
    results = []

    cdt_roots = (19113148, 19113150, 19113147, 19113149)
    cdt, versions, cdt_paths = xml_relation_route(cdt_roots)
    cdt_points = (
        ('Crazy Cook', -108.20866, 31.49704), ('Gila Wilderness', -108.04179, 33.67805),
        ('Cuba', -107.31938, 35.55661), ('Wolf Creek Pass', -107.12411, 37.60428),
        ('Leadville', -106.31422, 39.36106), ('Rabbit Ears Pass', -106.72291, 40.74700),
        ('Wind River Range', -109.30690, 42.79646),
        ('West Yellowstone', -111.52467, 44.58551), ('Big Hole', -113.74253, 45.81391),
        ('Helena', -112.32881, 47.00941), ('Canada Border', -113.90612, 48.99869),
    )
    cdt_sources = (
        ['new-mexico'], ['new-mexico'], ['new-mexico', 'colorado'], ['colorado'],
        ['colorado'], ['colorado', 'wyoming'], ['wyoming', 'idaho', 'montana'],
        ['idaho', 'montana'], ['montana'], ['montana'],
    )
    cdt_provenance = relation_source('Continental Divide Trail', cdt_roots, cdt_paths, versions)
    cdt_crs = 'EPSG:5070'
    cdt_metric = transform(cdt, Transformer.from_crs(4326, cdt_crs, always_xy=True).transform,
                           interleaved=False)
    for index in range(10):
        start, finish = cdt_points[index:index + 2]
        segment_metric = substring(cdt_metric, cdt_metric.length * index / 10,
                                   cdt_metric.length * (index + 1) / 10)
        segment = transform(segment_metric,
                            Transformer.from_crs(cdt_crs, 4326, always_xy=True).transform,
                            interleaved=False)
        zone = 13 if index < 5 else 12
        spec = numbered('Continental Divide Trail', index + 1, 10, start, finish,
                        5090 + index, zone, cdt_sources[index], 'USA', ice=index >= 4)
        results.append(emit(spec, segment, cdt_provenance))

    gr_paths = [ROUTE_INPUTS['gr20']]
    gr, versions = relation_route(gr_paths, (12484370,), 'gr20-source')
    gr_source = relation_source('GR20', (12484370,), gr_paths, versions)
    gr_spec = {
        'slug': 'gr20', 'label': 'GR20', 'overlay': 'GR20', 'bundle': 'GR20',
        'family': 5100, 'zone': 32, 'sources': ['corse'], 'country': 'France',
        'start': ('Calenzana', 8.856, 42.509), 'finish': ('Conca', 9.333, 41.735),
        'coverage': 'The complete GR20 from Calenzana to Conca, with a 10 km route corridor.',
        'official': OFFICIAL['gr20'], 'language': 'fr',
        'glyphs': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÀÂÇÈÉÊËÎÏÔÙÛÜàâçèéêëîïôùûü',
        'ice': False, 'garminName': 'OpenBareMap GR20',
    }
    results.append(emit(gr_spec, gr, gr_source))

    # Use the pinned OpenStreetMap superroute instead of the earlier third-party
    # GPX.  The latter did not carry sufficiently explicit redistribution terms
    # for publishing derived route overlays.
    via_paths = [INPUTS / 'osm-relations/via-alpina-20014200-family.osm']
    via_root = 20014200
    via_parts, versions = xml_ordered_route_parts(via_paths[0], via_root)
    via_crs = 'EPSG:3035'
    via_segments = split_ordered_parts(via_parts, via_crs, 8)
    via_points = (
        ('Muggia', 13.76766, 45.60412), ('Tarvisio', 13.68987, 46.52148),
        ('Antholz', 12.10528, 46.85481), ('Garmisch-Partenkirchen', 11.01254, 47.40869),
        ('Weisstannen', 9.37182, 47.01824), ('Kandersteg', 7.66399, 46.48787),
        ('Sainte-Foy-Tarentaise', 6.97350, 45.60011), ('Ceillac', 6.81162, 44.61984),
        ('Monaco', 7.42090, 43.73084),
    )
    via_sources = (
        ['nord-est', 'slovenia'], ['nord-est', 'austria'],
        ['austria', 'nord-est', 'bayern'],
        ['bayern', 'austria', 'liechtenstein', 'switzerland'], ['switzerland'],
        ['switzerland', 'rhone-alpes', 'nord-ovest'],
        ['rhone-alpes', 'provence-alpes-cote-d-azur', 'nord-ovest'],
        ['provence-alpes-cote-d-azur', 'nord-ovest', 'monaco'],
    )
    via_countries = (
        'Italy & Slovenia', 'Italy & Austria', 'Austria & Italy',
        'Germany, Austria, Liechtenstein & Switzerland', 'Switzerland',
        'Switzerland, France & Italy', 'France & Italy', 'France, Italy & Monaco',
    )
    via_source = relation_source('Via Alpina', (via_root,), via_paths, versions)
    for index in range(8):
        spec = numbered('Via Alpina Red Trail', index + 1, 8,
                        via_points[index], via_points[index + 1], 5101 + index,
                        33 if index < 3 else 32, via_sources[index], via_countries[index],
                        ice=True)
        results.append(emit(spec, via_segments[index], via_source))

    wales, wales_source = wales_route()
    wales_points = (
        ('Chester', -2.890, 53.192), ('Caernarfon', -4.277, 53.139),
        ('Aberystwyth', -4.083, 52.414), ('Tenby', -4.703, 51.672),
        ('Chepstow', -2.676, 51.642),
    )
    wales_bands = ((53.139, 90), (52.414, 53.139), (51.672, 52.414), (-90, 51.672))
    for index, (south, north) in enumerate(wales_bands):
        spec = numbered('Wales Coast Path', index + 1, 4,
                        wales_points[index], wales_points[index + 1], 5109 + index,
                        30, ['wales'], 'Wales')
        spec.update(crs='EPSG:27700', gridName='British National Grid')
        results.append(emit(spec, clip_latitude(wales, south, north), wales_source))

    az, az_source = arizona_route()
    az_points = (
        ('Mexico Border', -110.300, 31.334), ('Oracle', -110.770, 32.610),
        ('Flagstaff', -111.651, 35.199), ('Utah Border', -112.000, 37.001),
    )
    for index in range(3):
        start, finish = az_points[index:index + 2]
        spec = numbered('Arizona Trail', index + 1, 3, start, finish, 5113 + index,
                        12, ['arizona'], 'USA')
        results.append(emit(spec, clip_latitude(az, start[2], finish[2]), az_source))

    pnt_roots = (11225404, 11225403, 3718820)
    pnt, versions, pnt_paths = xml_relation_route(pnt_roots)
    pnt_points = (
        ('Chief Mountain', -113.65978, 48.99593), ('Bonners Ferry', -116.37052, 48.90282),
        ('Republic', -118.83474, 48.51674), ('Ross Lake', -121.04092, 48.74650),
        ('Deception Pass', -122.70333, 48.31001), ('Cape Alava', -124.73169, 48.16067),
    )
    pnt_sources = (
        ['montana', 'idaho'], ['idaho', 'washington'], ['washington'],
        ['washington'], ['washington'],
    )
    pnt_source = relation_source('Pacific Northwest Trail', pnt_roots, pnt_paths, versions)
    for index in range(5):
        start, finish = pnt_points[index:index + 2]
        spec = numbered('Pacific Northwest Trail', index + 1, 5, start, finish,
                        5116 + index, 12 if index == 0 else 11 if index < 3 else 10,
                        pnt_sources[index], 'USA', ice=index < 3)
        results.append(emit(spec, clip_longitude(pnt, finish[1], start[1]), pnt_source))

    tmb_paths = [ROUTE_INPUTS['alps']]
    tmb, versions = relation_route(tmb_paths, (9678362,), 'tour-du-mont-blanc-source')
    tmb = max(line_parts(tmb), key=lambda item: item.length)
    tmb_source = relation_source('Tour du Mont Blanc', (9678362,), tmb_paths, versions)
    tmb_spec = {
        'slug': 'tour-du-mont-blanc', 'label': 'Tour du Mont Blanc',
        'overlay': 'Tour du Mont Blanc', 'bundle': 'Tour-du-Mont-Blanc',
        'family': 5121, 'zone': 32, 'sources': ['rhone-alpes', 'nord-ovest', 'switzerland'],
        'country': 'France, Italy & Switzerland',
        'start': ('Les Houches', 6.798, 45.924), 'finish': ('Les Houches', 6.798, 45.924),
        'coverage': 'The complete Tour du Mont Blanc circuit, with a 10 km route corridor.',
        'official': OFFICIAL['tour-du-mont-blanc'], 'language': 'fr',
        'glyphs': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÀÂÇÈÉÊËÎÏÔÙÛÜàâçèéêëîïôùûü',
        'ice': True, 'garminName': 'OpenBareMap Tour du Mont Blanc',
    }
    results.append(emit(tmb_spec, tmb, tmb_source))

    # New Zealand's walking Great Walks. Lake Waikaremoana and Paparoa already
    # exist as route-corridor editions and are recorded as retained set members
    # in the release plan; Whanganui is a paddle journey and is intentionally out.
    nz_path = ROUTE_INPUTS['new-zealand']
    nz_routes = (
        (2, 'Tongariro Northern Circuit', 'tongariro-northern-circuit', 173345, 5122, 60,
         ('Whakapapa Village', 175.540, -39.201), ('Whakapapa Village', 175.540, -39.201)),
        (3, 'Abel Tasman Coast Track', 'abel-tasman-coast-track', 5987159, 5123, 59,
         ('Marahau', 173.009, -41.003), ('Wainui', 172.944, -40.823)),
        (4, 'Heaphy Track', 'heaphy-track', 1385145, 5124, 59,
         ('Brown Hut', 172.491, -40.887), ('Kohaihai', 172.108, -41.106)),
        (5, 'Routeburn Track', 'routeburn-track', 1385139, 5125, 59,
         ('Routeburn Shelter', 168.172, -44.719), ('The Divide', 168.119, -44.821)),
        (6, 'Milford Track', 'milford-track', 1385121, 5126, 59,
         ('Glade Wharf', 167.740, -44.936), ('Sandfly Point', 167.912, -44.683)),
        (7, 'Kepler Track', 'kepler-track', 1385141, 5127, 59,
         ('Kepler Track car park', 167.684, -45.476),
         ('Kepler Track car park', 167.684, -45.476)),
        (8, 'Rakiura Track', 'rakiura-track', 1385146, 5128, 59,
         ('Lee Bay', 168.130, -46.854), ('Lee Bay', 168.130, -46.854)),
        (10, 'Hump Ridge Track', 'hump-ridge-track', 11620232, 5129, 59,
         ('Rarakau', 167.535, -46.126), ('Rarakau', 167.535, -46.126)),
    )
    nz_resolved = relation_geometries([nz_path], {item[3] for item in nz_routes})
    maori = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzĀĒĪŌŪāēīōū'
    for index, title, slug, relation_id, family, zone, start, finish in nz_routes:
        route, versions = nz_resolved[relation_id]
        provenance = relation_source(title, (relation_id,), [nz_path], versions)
        spec = set_member(
            'New Zealand Great Walks', title, index, 10, slug, family, zone,
            ['new-zealand'], 'New Zealand', start, finish,
            f'The complete {title}, with 10 km of offline topographic coverage on each side of the mapped route.',
            glyphs=maori, ice=True, official=OFFICIAL['new-zealand-great-walks'],
            crs='EPSG:2193', grid_name='New Zealand Transverse Mercator 2000',
            numbered=False)
        if slug == 'abel-tasman-coast-track':
            # The geometric midpoint falls in a tidal inlet at low overview
            # zooms; use a stable inland context point for land validation.
            spec['overviewLandAnchorLabel'] = 'Abel Tasman inland context'
            spec['overviewLandAnchor'] = (172.90, -41.02)
        results.append(emit(spec, route, provenance))

    # The eight official land-based St Olav Ways. Kystpilegrimsleia is omitted:
    # it is the separate land-and-sea coastal route, not a continuous walk.
    # The official KML downloads are useful references but have no explicit
    # redistribution licence.  Build the publishable overlays from the ODbL
    # OpenStreetMap relations in the pinned Norway and Sweden extracts instead.
    st_paths = [ROUTE_INPUTS['norway'], ROUTE_INPUTS['sweden']]
    st_roots = {
        'gudbrandsdalsleden': (1370273, 5659125, 3917970, 3918309, 1671572,
                               5677571, 5697677, 5659103),
        'st-olavsleden': (10524322,),
        'borgleden': (5672944,),
        # Tunsbergleden follows the national Vestfoldveien relation in OSM.
        'tunsbergleden': (5670126, 5661086),
        'osterdalsleden': (5129262,),
        'valldalsleden': (11218584,),
        'romboleden': (1151161,),
        'nordleden': (1585449,),
    }
    st_resolved = relation_geometries(
        st_paths, {root for roots in st_roots.values() for root in roots})
    st_routes = {
        name: line_merge(union_all([st_resolved[root][0] for root in roots]))
        for name, roots in st_roots.items()
    }
    st_segments = (
        ('Gudbrandsdalsleden Oslo–Lillehammer', 'st-olav-ways-1-oslo-lillehammer',
         clip_latitude(st_routes['gudbrandsdalsleden'], -90, 61.2), 'gudbrandsdalsleden',
         ('Oslo', 10.752, 59.913), ('Lillehammer', 10.466, 61.115), ['norway']),
        ('Gudbrandsdalsleden Lillehammer–Dovrefjell', 'st-olav-ways-2-lillehammer-dovrefjell',
         clip_latitude(st_routes['gudbrandsdalsleden'], 61.2, 62.4), 'gudbrandsdalsleden',
         ('Lillehammer', 10.466, 61.115), ('Dovrefjell', 9.630, 62.300), ['norway']),
        ('Gudbrandsdalsleden Dovrefjell–Trondheim', 'st-olav-ways-3-dovrefjell-trondheim',
         clip_latitude(st_routes['gudbrandsdalsleden'], 62.4, 90), 'gudbrandsdalsleden',
         ('Dovrefjell', 9.630, 62.300), ('Trondheim', 10.395, 63.427), ['norway']),
        ('St. Olavsleden Selånger–Östersund', 'st-olav-ways-4-selanger-ostersund',
         clip_longitude(st_routes['st-olavsleden'], 14.5, 180), 'st-olavsleden',
         ('Selånger', 17.315, 62.387), ('Östersund', 14.636, 63.179), ['sweden']),
        ('St. Olavsleden Östersund–Stiklestad', 'st-olav-ways-5-ostersund-stiklestad',
         clip_longitude(st_routes['st-olavsleden'], 11.55, 14.5), 'st-olavsleden',
         ('Östersund', 14.636, 63.179), ('Stiklestad', 11.558, 63.796), ['sweden', 'norway']),
        ('St. Olavsleden Stiklestad–Trondheim', 'st-olav-ways-6-stiklestad-trondheim',
         clip_longitude(st_routes['st-olavsleden'], -180, 11.55), 'st-olavsleden',
         ('Stiklestad', 11.558, 63.796), ('Trondheim', 10.395, 63.427), ['norway']),
        ('Borgleden Vassbotten–Oslo', 'st-olav-ways-7-borgleden', st_routes['borgleden'],
         'borgleden', ('Vassbotten', 11.532, 58.886), ('Oslo', 10.768, 59.906),
         ['sweden', 'norway']),
        ('Tunsbergleden Larvik–Oslo', 'st-olav-ways-8-tunsbergleden', st_routes['tunsbergleden'],
         'tunsbergleden', ('Larvik', 10.036, 59.047), ('Oslo', 10.558, 59.936), ['norway']),
        ('Østerdalsleden Rena & Trysil–Tynset', 'st-olav-ways-9-osterdalsleden-south',
         clip_latitude(st_routes['osterdalsleden'], -90, 62.0), 'osterdalsleden',
         ('Rena', 11.387, 61.137), ('Tynset', 10.782, 62.276), ['norway']),
        ('Østerdalsleden Tynset–Trondheim', 'st-olav-ways-10-osterdalsleden-north',
         clip_latitude(st_routes['osterdalsleden'], 62.0, 90), 'osterdalsleden',
         ('Tynset', 10.782, 62.276), ('Trondheim', 10.396, 63.427), ['norway']),
        ('Valldalsleden Valldal–Dovre', 'st-olav-ways-11-valldalsleden', st_routes['valldalsleden'],
         'valldalsleden', ('Valldal', 7.263, 62.297), ('Dovre', 9.282, 62.111), ['norway']),
        ('Romboleden Funäsdalen–Trondheim', 'st-olav-ways-12-romboleden', st_routes['romboleden'],
         'romboleden', ('Funäsdalen', 12.559, 62.580), ('Trondheim', 10.395, 63.427),
         ['sweden', 'norway']),
        ('Nordleden Swedish border–Stiklestad', 'st-olav-ways-13-nordleden', st_routes['nordleden'],
         'nordleden', ('Swedish border', 12.401, 64.535), ('Stiklestad', 11.561, 63.797),
         ['sweden', 'norway']),
    )
    nordic_glyphs = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÆØÅÄÖæøåäöÉéÜü'
    for offset, (title, slug, route, source_key, start, finish, sources) in enumerate(st_segments):
        roots = st_roots[source_key]
        relation_versions = {
            identifier: version
            for root in roots for identifier, version in st_resolved[root][1].items()
        }
        provenance = relation_source(title, roots, st_paths, relation_versions)
        spec = set_member(
            'St Olav Ways', title, offset + 1, 13, slug, 5130 + offset, 32, sources,
            'Norway' if sources == ['norway'] else 'Norway & Sweden', start, finish,
            f'{title}, with 10 km of offline topographic coverage on each side of the mapped route.',
            glyphs=nordic_glyphs, ice=True, crs='EPSG:25833',
            grid_name='ETRS89 / UTM zone 33N')
        if offset < 3:
            spec['label'] = f'Gudbrandsdalsleden {offset + 1}/3 ' + title.removeprefix('Gudbrandsdalsleden ')
        elif offset < 6:
            spec['label'] = f'St. Olavsleden {offset - 2}/3 ' + title.removeprefix('St. Olavsleden ')
        elif offset in (8, 9):
            spec['label'] = f'Østerdalsleden {offset - 7}/2 ' + title.removeprefix('Østerdalsleden ')
        else:
            spec['label'] = title
        spec['bundle'] = bundle_name(spec['label'])
        spec['garminName'] = f'OpenBareMap {spec["label"]}'[:50]
        results.append(emit(spec, route, provenance))

    # Laugavegur and Fimmvörðuháls are intentionally one continuous edition.
    ice_path = ROUTE_INPUTS['iceland']
    ice_roots = (1225037, 396940)
    ice_route, versions = relation_route([ice_path], ice_roots,
                                         'laugavegur-fimmvorduhals-source')
    ice_source = relation_source('Laugavegur & Fimmvörðuháls', ice_roots, [ice_path], versions)
    ice_spec = set_member(
        'Laugavegur & Fimmvörðuháls', 'Laugavegur & Fimmvörðuháls', 1, 1,
        'laugavegur-fimmvorduhals', 5143, 27, ['iceland'], 'Iceland',
        ('Landmannalaugar', -19.061, 63.990), ('Skógar', -19.511, 63.527),
        'The combined Laugavegur and Fimmvörðuháls route from Landmannalaugar to Skógar, with a 10 km route corridor.',
        glyphs='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÁÐÉÍÓÚÝÞÆÖáðéíóúýþæö', ice=True,
        official=OFFICIAL['laugavegur-fimmvorduhals'])
    ice_spec['label'] = 'Laugavegur & Fimmvörðuháls'
    ice_spec['bundle'] = 'Laugavegur-Fimmvorduhals'
    results.append(emit(ice_spec, ice_route, ice_source))

    # Heysen Trail: eight editions match the eight official map-sheet sections.
    heysen_path = ROUTE_INPUTS['south-australia']
    heysen_id = 124080
    heysen, versions = relation_route([heysen_path], (heysen_id,), 'heysen-trail-source')
    heysen_source = relation_source('Heysen Trail', (heysen_id,), [heysen_path], versions)
    heysen_points = (
        ('Cape Jervis', 138.095, -35.606), ('Kuitpo Forest', 138.710, -35.200),
        ('Tanunda', 138.960, -34.500), ('Burra', 138.935, -33.680),
        ('Spalding', 138.610, -33.500), ('Wirrabara Forest', 138.210, -33.030),
        ('Dutchmans Stern', 138.130, -32.400), ('Mernmerna Creek', 138.280, -31.920),
        ('Parachilna Gorge', 138.530, -31.135),
    )
    heysen_bands = ((-90, -35.2), (-35.2, -34.5), (-34.5, -33.68),
                    (-33.68, -33.5), (-33.5, -33.03), (-33.03, -32.4),
                    (-32.4, -31.92), (-31.92, 90))
    for index, (south, north) in enumerate(heysen_bands):
        start, finish = heysen_points[index:index + 2]
        spec = set_member(
            'Heysen Trail', f'{start[0]}–{finish[0]}', index + 1, 8,
            f'heysen-trail-{index + 1}-{start[0]}-{finish[0]}'.lower().replace(' ', '-'),
            5144 + index, 54, ['south-australia'], 'Australia', start, finish,
            f'The Heysen Trail from {start[0]} to {finish[0]}, with a 10 km route corridor.',
            official=OFFICIAL['heysen-trail'], crs='EPSG:32754',
            grid_name='WGS 84 / UTM zone 54S')
        results.append(emit(spec, clip_latitude(heysen, south, north), heysen_source))

    mac_ids = (11815657, 11815656, 11815655, 11815654, 11815653,
               11815652, 11815651, 11815650, 11815649, 11815648)
    mac, versions, mac_paths = xml_relation_route(mac_ids)
    mac_source = relation_source('MacLehose Trail', mac_ids, mac_paths, versions)
    mac_spec = set_member(
        'MacLehose Trail', 'MacLehose Trail', 1, 1, 'maclehose-trail', 5152, 50,
        ['china'], 'Hong Kong', ('Pak Tam Chung', 114.321, 22.401),
        ('Tuen Mun', 113.978, 22.409),
        'The complete ten-section MacLehose Trail, with a 10 km route corridor.',
        glyphs='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz麥理浩徑第段',
        official=OFFICIAL['maclehose-trail'])
    mac_spec['label'] = 'MacLehose Trail'
    mac_spec['bundle'] = 'MacLehose-Trail'
    results.append(emit(mac_spec, mac, mac_source))

    # OSM currently contains most, but not all, of the 27 official Jeju Olle
    # courses. Keep this edition held until the missing official course geometry
    # (12, 13, 15, 17 and the outlying-island variants) has an open source.
    jeju_path = ROUTE_INPUTS['south-korea']
    jeju_ids = (
        3793143, 3793206, 3809942, 3878188, 4869085, 5232945, 5458299,
        5535857, 5539069, 5637062, 5650389, 6089470, 6089589, 6107767,
        7248520, 7248521, 7248522, 7248523, 9149294, 9149725, 9173551,
        9180869,
    )
    jeju, versions = relation_route([jeju_path], jeju_ids, 'jeju-olle-source')
    named_ways, way_versions = named_way_route(
        jeju_path, ('ollegil', 'jeju olle', '올레길'), (126.0, 33.0, 127.2, 34.0),
        'jeju-olle-named-ways')
    jeju = line_merge(union_all([jeju, named_ways]))
    jeju_source = relation_source('Jeju Olle', jeju_ids, [jeju_path], versions)
    jeju_source['namedWayVersions'] = way_versions
    jeju_source['publicationBlocker'] = (
        'OSM does not yet contain all 27 official courses; obtain openly licensed '
        'geometry for the missing routes before publication.')
    jeju_spec = set_member(
        'Jeju Olle', 'Jeju Olle', 1, 1, 'jeju-olle', 5153, 52,
        ['south-korea'], 'South Korea', ('Route 1 start', 126.905, 33.475),
        ('Jeju Olle network', 126.905, 33.475),
        'The implemented Jeju Olle route network, with a 10 km route corridor; publication is held pending complete official geometry.',
        official=OFFICIAL['jeju-olle'])
    jeju_spec['label'] = 'Jeju Olle'
    jeju_spec['bundle'] = 'Jeju-Olle'
    results.append(emit(jeju_spec, jeju, jeju_source))

    return results


def main():
    required = [
        INPUTS / 'arizona-trail-2026-09-04.kmz',
        INPUTS / 'wales-coast-path-2026-12-07.geojson',
        INPUTS / 'osm-relations/via-alpina-20014200-family.osm',
        *(INPUTS / 'osm-relations' / f'{identifier}-full.osm' for identifier in
          (19113148, 19113150, 19113147, 19113149, 11225404, 11225403, 3718820,
           11815657, 11815656, 11815655, 11815654, 11815653,
           11815652, 11815651, 11815650, 11815649, 11815648)),
        *ROUTE_INPUTS.values(),
    ]
    if missing := [str(path) for path in required if not path.is_file()]:
        raise FileNotFoundError('Missing pinned route inputs: ' + ', '.join(missing))
    WORK.mkdir(parents=True, exist_ok=True)
    results = prepare_all()
    if len(results) != 64:
        raise ValueError(f'Expected 64 pending editions, prepared {len(results)}')
    write(WORK / 'release-plan.json', {
        'format': 'openbaremap-pending-release-plan-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'gate': 'iOS 2.0.2 App Store approval',
        'status': 'prepared locally; publication prohibited until gate is cleared',
        'buildStatus': ('route overlays, 10 km corridors and regional profiles are prepared; '
                        'basemap, terrain, app and Garmin bundles are not yet built'),
        'projects': [
            {'name': 'Continental Divide Trail', 'editions': 10, 'mapSet': True},
            {'name': 'GR20', 'editions': 1, 'mapSet': False},
            {'name': 'Via Alpina Red Trail', 'editions': 8, 'mapSet': True},
            {'name': 'Wales Coast Path', 'editions': 4, 'mapSet': True},
            {'name': 'Arizona Trail', 'editions': 3, 'mapSet': True},
            {'name': 'Pacific Northwest Trail', 'editions': 5, 'mapSet': True},
            {'name': 'Tour du Mont Blanc', 'editions': 1, 'mapSet': False},
            {'name': 'New Zealand Great Walks', 'editions': 10, 'pendingEditions': 8,
             'mapSet': True,
             'retainedExistingMembers': [
                 {'region': 'lake-waikaremoana-track', 'futureLabel': 'Lake Waikaremoana Track'},
                 {'region': 'paparoa-track', 'futureLabel': 'Paparoa Track'},
             ],
             'exclusion': 'Whanganui Journey is a paddle route, not a walking track'},
            {'name': 'St Olav Ways', 'editions': 13, 'mapSet': True,
             'scope': 'Eight official land routes; Kystpilegrimsleia excluded as land-and-sea'},
            {'name': 'Laugavegur & Fimmvörðuháls', 'editions': 1, 'mapSet': False},
            {'name': 'Heysen Trail', 'editions': 8, 'mapSet': True},
            {'name': 'MacLehose Trail', 'editions': 1, 'mapSet': False},
            {'name': 'Jeju Olle', 'editions': 1, 'mapSet': False,
             'blocker': 'Complete the missing official course geometry before publication'},
        ],
        'forbiddenUntilApproval': ['R2 upload', 'website deployment', 'live catalogue update',
                                   'git commit', 'git push'],
        'promotionChecklist': [
            'Confirm iOS 2.0.2 App Store approval',
            'Complete Jeju Olle route geometry from an openly licensed source',
            'Register the 64 pending editions, canonical area groups, preview URLs and Garmin identities',
            'Relabel the retained Lake Waikaremoana and Paparoa maps for their Great Walks set positions',
            'Add eight route sets and the 13 projects to Long-distance walks',
            'Build and validate basemap, terrain, iOS, Android and Garmin outputs',
            'Build complete map-set downloads for CDT, Via Alpina, Wales, Arizona and PNT',
            'Update catalogue, website map pages, stats, sitemap and mapping documentation',
            'Publish, read back, deploy, commit and push only after all gates pass',
        ],
        'editions': results,
    })
    print(f'Prepared {len(results)} editions. Publication remains held for iOS 2.0.2 approval.')


if __name__ == '__main__':
    main()
