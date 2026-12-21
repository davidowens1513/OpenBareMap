#!/usr/bin/env python3
"""Generate deterministic GPX downloads from canonical route overlays."""

from html import escape
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
from xml.etree import ElementTree as ET

from map_sets import MAP_SETS
from openbaremap import ROOT, digest
from regions import REGIONS, has_route_overlay, profile, region_path, route_overlay_id


PUBLIC = 'https://downloads.appsbyonzy.dev/'
SCHEMA_VERSION = 1
GPX_NAMESPACE = 'http://www.topografix.com/GPX/1/1'
ROUTE_REGIONS = tuple(region for region in REGIONS if has_route_overlay(profile(region)))
# An unordered route collection still benefits from one combined GPX download.
# Area-only collections are excluded because they have no canonical overlays.
# ROUTE_SETS remains as a compatibility alias for the existing manifest schema.
ROUTE_DOWNLOAD_SETS = tuple(
    item for item in MAP_SETS
    if item['members'] and all(region in ROUTE_REGIONS for region in item['members'])
)
ROUTE_SETS = ROUTE_DOWNLOAD_SETS


def route_source(region):
    metadata = profile(region)
    return region_path(region, route_overlay_id(metadata) + '.geojson')


def lines(geometry):
    kind = geometry.get('type')
    coordinates = geometry.get('coordinates')
    if kind == 'LineString':
        yield coordinates
    elif kind == 'MultiLineString':
        yield from coordinates
    else:
        raise ValueError(f'GPX route geometry must be LineString or MultiLineString, not {kind}')


def route_tracks(region):
    document = json.loads(route_source(region).read_text())
    if document.get('type') != 'FeatureCollection':
        raise ValueError(f'{region}: route overlay must be a FeatureCollection')
    tracks = []
    fallback = profile(region).get('routeOverlayLabel') or profile(region)['label']
    for index, feature in enumerate(document.get('features', ()), 1):
        name = feature.get('properties', {}).get('name') or fallback
        segments = []
        for segment in lines(feature.get('geometry') or {}):
            if len(segment) < 2:
                raise ValueError(f'{region}: route segment {index} has fewer than two points')
            checked = []
            for coordinate in segment:
                if len(coordinate) < 2:
                    raise ValueError(f'{region}: invalid route coordinate')
                lon, lat = map(float, coordinate[:2])
                if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                    raise ValueError(f'{region}: route coordinate is outside WGS 84')
                checked.append((lon, lat))
            segments.append(checked)
        if segments:
            tracks.append((str(name), segments))
    if not tracks:
        raise ValueError(f'{region}: route overlay contains no line geometry')
    return tracks


def segment_length_km(segment):
    total = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(segment, segment[1:]):
        phi1, phi2 = radians(lat1), radians(lat2)
        dphi = phi2 - phi1
        dlambda = radians(lon2 - lon1)
        value = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2) ** 2
        total += 12_742.0088 * asin(sqrt(min(1.0, value)))
    return total


def track_stats(tracks):
    segments = [segment for _name, track_segments in tracks for segment in track_segments]
    return {
        'lengthKm': round(sum(segment_length_km(segment) for segment in segments), 3),
        'tracks': len(tracks),
        'segments': len(segments),
        'points': sum(map(len, segments)),
    }


def individual_key(region):
    version = profile(region)['mapVersion']
    return f'OpenBareMap/{region}/{version}/gpx/OpenBareMap-{region}-Route.gpx'


def set_key(item):
    filename = f'OpenBareMap-{item["packageName"]}-Route.gpx'
    return f'OpenBareMap/map-sets/{item["slug"]}/{item["packageVersion"]}/{filename}'


def write_gpx(path, title, description, page_url, tracks):
    """Stream GPX so the largest routes do not need a second in-memory tree."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as stream:
        stream.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        stream.write('<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1" creator="OpenBareMap" ')
        stream.write('xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" ')
        stream.write('xsi:schemaLocation="http://www.topografix.com/GPX/1/1 ')
        stream.write('http://www.topografix.com/GPX/1/1/gpx.xsd">\n')
        stream.write(f'  <metadata><name>{escape(title)}</name><desc>{escape(description)}</desc>')
        stream.write(f'<link href="{escape(page_url, quote=True)}"><text>OpenBareMap route page</text></link></metadata>\n')
        for name, segments in tracks:
            stream.write(f'  <trk><name>{escape(name)}</name>\n')
            for segment in segments:
                stream.write('    <trkseg>\n')
                for lon, lat in segment:
                    stream.write(f'      <trkpt lat="{lat:.7f}" lon="{lon:.7f}"/>\n')
                stream.write('    </trkseg>\n')
            stream.write('  </trk>\n')
        stream.write('</gpx>\n')


def asset_record(path, key):
    return {
        'key': key,
        'path': str(path.relative_to(ROOT)),
        'bytes': path.stat().st_size,
        'sha256': digest(path),
        'url': PUBLIC + key,
    }


def build(output):
    output = Path(output)
    assets_root = output / 'assets'
    route_records = {}
    tracks_by_region = {}
    assets = []
    for region in ROUTE_REGIONS:
        tracks = route_tracks(region)
        tracks_by_region[region] = tracks
        metadata = profile(region)
        key = individual_key(region)
        path = assets_root / key
        write_gpx(
            path, metadata['label'],
            f'Bare route geometry for {metadata["label"]}. Gaps and branches are preserved as separate track segments.',
            f'https://openbaremap.com/maps/{region}/', tracks,
        )
        asset = asset_record(path, key)
        assets.append({key: asset[key] for key in ('key', 'path', 'bytes', 'sha256')})
        route_records[region] = {
            'title': metadata['label'],
            'source': str(route_source(region).relative_to(ROOT)),
            'sourceSHA256': digest(route_source(region)),
            **track_stats(tracks),
            'asset': {key: asset[key] for key in ('key', 'url', 'bytes', 'sha256')},
        }

    set_records = {}
    for item in ROUTE_SETS:
        complete = []
        for region in item['members']:
            section = profile(region)['label']
            complete.extend((f'{section} — {name}', segments) for name, segments in tracks_by_region[region])
        key = set_key(item)
        path = assets_root / key
        write_gpx(
            path, item['title'],
            (f'Complete bare route geometry for {item["title"]}. '
             if item['kind'] == 'Route set' else
             f'Combined bare route geometry for the {item["title"]} collection. ')
            + 'Section boundaries, gaps and branches remain separate track segments.',
            f'https://openbaremap.com/sets/{item["slug"]}/', complete,
        )
        asset = asset_record(path, key)
        assets.append({key: asset[key] for key in ('key', 'path', 'bytes', 'sha256')})
        set_records[item['slug']] = {
            'title': item['title'], 'kind': item['kind'], 'members': list(item['members']),
            **track_stats(complete),
            'asset': {key: asset[key] for key in ('key', 'url', 'bytes', 'sha256')},
        }

    manifest = {
        'schemaVersion': SCHEMA_VERSION,
        'routes': route_records,
        'routeSets': set_records,
    }
    return manifest, assets


def format_size(value):
    if value < 1_000_000:
        return f'{max(1, round(value / 1_000)):,} KB'
    return f'{value / 1_000_000:,.1f} MB'


def display_length(value):
    return f'{round(value):,}'


def validate_gpx(path, expected):
    root = ET.parse(path).getroot()
    if root.tag != f'{{{GPX_NAMESPACE}}}gpx' or root.get('version') != '1.1':
        raise ValueError(f'{path}: expected GPX 1.1')
    tracks = root.findall(f'{{{GPX_NAMESPACE}}}trk')
    segments = root.findall(f'.//{{{GPX_NAMESPACE}}}trkseg')
    points = root.findall(f'.//{{{GPX_NAMESPACE}}}trkpt')
    actual = {'tracks': len(tracks), 'segments': len(segments), 'points': len(points)}
    for key, value in actual.items():
        if value != expected[key]:
            raise ValueError(f'{path}: {key}={value}, expected {expected[key]}')
    for point in points:
        lon, lat = float(point.get('lon')), float(point.get('lat'))
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f'{path}: invalid WGS 84 coordinate')
    return actual
