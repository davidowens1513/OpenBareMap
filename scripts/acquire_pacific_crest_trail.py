#!/usr/bin/env python3
"""Pin the authoritative PCTA centerline and supplementary OSM route graph."""

from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import transform
from shapely.geometry import shape

from openbaremap import ROOT, digest, write


SUPERROUTE = 1225378
RELATIONS = (
    1246902, 1246901, 1236787, 1238538, 1243366, 1243414, 1243679,
    1244686, 1245492, 1246906, 1247934, 1249228, 1249245, 1251009,
    1253065, 1253310, 1255154, 1255155, 1258061, 1260310, 1260388,
    1260401, 1268073, 1268116, 1285294, 1285818, 1296807, 1304995,
    1322978,
)
DIRECTORY = ROOT / 'data/regions/pacific-crest-trail-inputs'
OSM_DIRECTORY = DIRECTORY / 'osm-relations'
LOCK = DIRECTORY / 'sources.lock.json'
API = 'https://api.openstreetmap.org/api/0.6'
FEATURE_LAYER = ('https://services5.arcgis.com/ZldHa25efPFpMmfB/ArcGIS/rest/services/'
                 'PCTA_Centerline/FeatureServer/0')
CENTERLINE_URL = FEATURE_LAYER + '/query?' + urllib.parse.urlencode({
    'where': '1=1', 'outFields': '*', 'returnGeometry': 'true',
    'outSR': '4326', 'f': 'geojson',
})


def download(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(path.suffix + '.part')
        request = urllib.request.Request(
            url, headers={'User-Agent': 'OpenBareMap/2.0 (+https://openbaremap.org)'})
        with urllib.request.urlopen(request, timeout=300) as source, part.open('wb') as output:
            while block := source.read(1024 * 1024):
                output.write(block)
        part.rename(path)
    return path


def source_record(url, path):
    download(url, path)
    return {
        'url': url, 'path': str(path.relative_to(ROOT)),
        'bytes': path.stat().st_size, 'sha256': digest(path),
    }


def relation_record(identifier, full):
    suffix = 'full' if full else 'relation'
    url = f'{API}/relation/{identifier}' + ('/full' if full else '')
    path = download(url, OSM_DIRECTORY / f'{identifier}-{suffix}.osm')
    root = ET.parse(path).getroot()
    relation = next((row for row in root.findall('relation')
                     if int(row.attrib['id']) == identifier), None)
    if relation is None:
        raise ValueError(f'OSM response is missing relation {identifier}')
    return {
        'id': identifier, 'version': int(relation.attrib['version']),
        'timestamp': relation.attrib['timestamp'],
        'url': f'https://www.openstreetmap.org/relation/{identifier}',
        'apiURL': url, 'path': str(path.relative_to(ROOT)),
        'bytes': path.stat().st_size, 'sha256': digest(path),
    }


def validate_superroute(record, children):
    root = ET.parse(ROOT / record['path']).getroot()
    relation = next(row for row in root.findall('relation')
                    if int(row.attrib['id']) == SUPERROUTE)
    actual = tuple(int(member.attrib['ref']) for member in relation.findall('member')
                   if member.attrib['type'] == 'relation')
    if actual != children:
        raise ValueError(f'Pacific Crest Trail superroute order changed: {actual}')


def validate_centerline(record):
    collection = json.loads((ROOT / record['path']).read_text())
    if len(collection.get('features', ())) != 1:
        raise ValueError('PCTA centerline must contain exactly one feature')
    route = shape(collection['features'][0]['geometry'])
    if route.geom_type != 'LineString' or len(route.coords) < 1_000_000:
        raise ValueError('PCTA centerline is no longer the expected detailed LineString')
    start, end = route.coords[0], route.coords[-1]
    if abs(start[0] + 116.46698) > .001 or abs(start[1] - 32.58974) > .001:
        raise ValueError(f'Unexpected PCTA southern terminus: {start}')
    if abs(end[0] + 120.80211) > .001 or abs(end[1] - 49.00030) > .001:
        raise ValueError(f'Unexpected PCTA northern terminus: {end}')
    projected = transform(route, Transformer.from_crs(4326, 5070, always_xy=True).transform,
                          interleaved=False)
    if not 4_250_000 <= projected.length <= 4_300_000:
        raise ValueError(f'Unexpected PCTA centerline length: {projected.length/1000:.1f} km')
    return len(route.coords), projected.length


def verify_lock(lock):
    records = [lock['centerline'], lock['metadata'], lock['osm']['superroute'],
               *lock['osm']['relations']]
    for record in records:
        path = ROOT / record['path']
        if not path.exists() or digest(path) != record['sha256']:
            raise ValueError(f'Pinned Pacific Crest Trail source changed: {path}')
    validate_centerline(lock['centerline'])
    validate_superroute(lock['osm']['superroute'],
                        tuple(row['id'] for row in lock['osm']['relations']))


def main():
    if LOCK.exists():
        lock = json.loads(LOCK.read_text())
        verify_lock(lock)
        print('Pinned Pacific Crest Trail sources verified.')
        return

    centerline = source_record(CENTERLINE_URL, DIRECTORY / 'pcta-centerline-2026.geojson')
    metadata = source_record(FEATURE_LAYER + '?f=json', DIRECTORY / 'pcta-centerline-layer.json')
    coordinate_count, length = validate_centerline(centerline)
    layer = json.loads((ROOT / metadata['path']).read_text())
    edit_millis = layer.get('editingInfo', {}).get('lastEditDate')
    if not edit_millis:
        raise ValueError('PCTA feature layer no longer reports a last edit date')
    superroute = relation_record(SUPERROUTE, False)
    relations = [relation_record(identifier, True) for identifier in RELATIONS]
    validate_superroute(superroute, RELATIONS)
    write(LOCK, {
        'format': 'openbaremap-pacific-crest-trail-source-lock-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'centerline': {
            **centerline,
            'attribution': 'Pacific Crest Trail Association, CC BY 4.0',
            'license': 'https://creativecommons.org/licenses/by/4.0/',
            'coordinateCount': coordinate_count,
            'projectedLengthKilometres': round(length / 1000, 3),
        },
        'metadata': {**metadata, 'lastEditEpochMilliseconds': edit_millis},
        'osm': {
            'attribution': 'OpenStreetMap contributors, ODbL',
            'superroute': superroute, 'relations': relations,
            'note': 'Supplementary topology audit only; the PCTA centerline is authoritative.',
        },
    })
    print(f'Pinned the PCTA centerline and {len(relations)} OSM child relations.')


if __name__ == '__main__':
    main()
