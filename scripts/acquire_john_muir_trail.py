#!/usr/bin/env python3
"""Pin the National Park Service modern John Muir Trail geometry."""

from datetime import datetime, timezone
import json
import urllib.parse
import urllib.request

from pyproj import Transformer
from shapely import transform
from shapely.geometry import shape

from openbaremap import ROOT, digest, write


ITEM = '38dfd522304741bb8d1e4881f354a821'
YOSEMITE_ITEM = 'fd151d9ef53f45408b93b267354090ef'
DIRECTORY = ROOT / 'data/regions/john-muir-trail-inputs'
LOCK = DIRECTORY / 'sources.lock.json'
FEATURE_LAYER = ('https://services1.arcgis.com/fBc8EJBxQRMcHlei/ArcGIS/rest/services/'
                 'John_Muir_Trail_(Modern)/FeatureServer/0')
ROUTE_URL = FEATURE_LAYER + '/query?' + urllib.parse.urlencode({
    'where': '1=1', 'outFields': '*', 'returnGeometry': 'true',
    'outSR': '4326', 'f': 'geojson',
})
ITEM_URL = f'https://www.arcgis.com/sharing/rest/content/items/{ITEM}?f=json'
YOSEMITE_LAYER = ('https://services1.arcgis.com/fBc8EJBxQRMcHlei/ArcGIS/rest/services/'
                  'JMT_PCT_final/FeatureServer/0')
YOSEMITE_URL = YOSEMITE_LAYER + '/query?' + urllib.parse.urlencode({
    'where': '1=1', 'outFields': '*', 'returnGeometry': 'true',
    'outSR': '4326', 'f': 'geojson',
})
YOSEMITE_ITEM_URL = (f'https://www.arcgis.com/sharing/rest/content/items/'
                     f'{YOSEMITE_ITEM}?f=json')
PCTA_LAYER = ('https://services5.arcgis.com/ZldHa25efPFpMmfB/ArcGIS/rest/services/'
              'PCTA_Centerline/FeatureServer/0')
PCTA_URL = PCTA_LAYER + '/query?' + urllib.parse.urlencode({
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


def validate_route(record):
    collection = json.loads((ROOT / record['path']).read_text())
    if len(collection.get('features', ())) != 1:
        raise ValueError('NPS modern John Muir Trail source must contain exactly one feature')
    route = shape(collection['features'][0]['geometry'])
    if route.geom_type != 'MultiLineString' or not 100 <= len(route.geoms) <= 150:
        raise ValueError('NPS modern John Muir Trail source has unexpected geometry')
    count = sum(len(line.coords) for line in route.geoms)
    projected = transform(
        route, Transformer.from_crs(4326, 5070, always_xy=True).transform,
        interleaved=False)
    if count < 100_000 or not 340_000 <= projected.length <= 343_000:
        raise ValueError('NPS modern John Muir Trail source has unexpected detail or length')
    west, south, east, north = route.bounds
    if not (-119.57 < west < -119.54 and 36.54 < south < 36.57 and
            -118.31 < east < -118.28 and 37.86 < north < 37.89):
        raise ValueError(f'NPS modern John Muir Trail source has unexpected bounds: {route.bounds}')
    return len(route.geoms), count, projected.length


def validate_metadata(layer_record, item_record):
    layer = json.loads((ROOT / layer_record['path']).read_text())
    item = json.loads((ROOT / item_record['path']).read_text())
    if layer.get('name') != 'John_Muir_Trail_(Modern)':
        raise ValueError('Unexpected NPS feature-layer name')
    if item.get('id') != ITEM or item.get('orgId') != 'fBc8EJBxQRMcHlei':
        raise ValueError('Unexpected ArcGIS item identity')
    if not item.get('owner', '').endswith('@nps.gov_nps'):
        raise ValueError('John Muir Trail source is no longer owned by an NPS account')
    if item.get('accessInformation') != 'National Park Service':
        raise ValueError('John Muir Trail source no longer credits the National Park Service')
    if item.get('access') != 'public':
        raise ValueError('John Muir Trail source is no longer public')
    return layer, item


def validate_supplements(yosemite_record, yosemite_item_record, pcta_record):
    yosemite = json.loads((ROOT / yosemite_record['path']).read_text())
    names = {feature['properties'].get('Name') for feature in yosemite.get('features', ())}
    if names != {'JMT', 'JMT_PCT', 'PCT'}:
        raise ValueError(f'Unexpected Yosemite JMT/PCT features: {names}')
    yosemite_item = json.loads((ROOT / yosemite_item_record['path']).read_text())
    if (yosemite_item.get('id') != YOSEMITE_ITEM or
            not yosemite_item.get('owner', '').endswith('@nps.gov_nps')):
        raise ValueError('Unexpected Yosemite JMT/PCT ArcGIS item identity')
    pcta = json.loads((ROOT / pcta_record['path']).read_text())
    if len(pcta.get('features', ())) != 1:
        raise ValueError('PCTA centerline must contain exactly one feature')
    pcta_line = shape(pcta['features'][0]['geometry'])
    if pcta_line.geom_type != 'LineString' or len(pcta_line.coords) < 1_000_000:
        raise ValueError('PCTA centerline has unexpected geometry')


def verify_lock(lock):
    supplements = lock['supplements']
    records = (lock['route'], lock['layerMetadata'], lock['itemMetadata'],
               supplements['yosemite']['route'], supplements['yosemite']['layerMetadata'],
               supplements['yosemite']['itemMetadata'], supplements['pcta']['route'],
               supplements['pcta']['layerMetadata'])
    for record in records:
        path = ROOT / record['path']
        if not path.exists() or digest(path) != record['sha256']:
            raise ValueError(f'Pinned John Muir Trail source changed: {path}')
    validate_route(lock['route'])
    validate_metadata(lock['layerMetadata'], lock['itemMetadata'])
    validate_supplements(supplements['yosemite']['route'],
                         supplements['yosemite']['itemMetadata'],
                         supplements['pcta']['route'])


def main():
    if LOCK.exists() and 'supplements' in json.loads(LOCK.read_text()):
        lock = json.loads(LOCK.read_text())
        verify_lock(lock)
        print('Pinned National Park Service John Muir Trail sources verified.')
        return

    route = source_record(ROUTE_URL, DIRECTORY / 'nps-john-muir-trail-modern.geojson')
    layer = source_record(FEATURE_LAYER + '?f=json', DIRECTORY / 'nps-layer.json')
    item = source_record(ITEM_URL, DIRECTORY / 'nps-item.json')
    yosemite = source_record(YOSEMITE_URL, DIRECTORY / 'nps-yosemite-jmt-pct.geojson')
    yosemite_layer = source_record(YOSEMITE_LAYER + '?f=json',
                                   DIRECTORY / 'nps-yosemite-layer.json')
    yosemite_item = source_record(YOSEMITE_ITEM_URL, DIRECTORY / 'nps-yosemite-item.json')
    pcta = source_record(PCTA_URL, DIRECTORY / 'pcta-centerline-2026.geojson')
    pcta_layer = source_record(PCTA_LAYER + '?f=json', DIRECTORY / 'pcta-layer.json')
    part_count, coordinate_count, length = validate_route(route)
    layer_data, item_data = validate_metadata(layer, item)
    validate_supplements(yosemite, yosemite_item, pcta)
    write(LOCK, {
        'format': 'openbaremap-john-muir-trail-source-lock-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'route': {
            **route, 'attribution': 'National Park Service',
            'arcgisItem': ITEM, 'partCount': part_count,
            'coordinateCount': coordinate_count,
            'publishedPartsLengthKilometres': round(length / 1000, 3),
        },
        'layerMetadata': {
            **layer,
            'lastEditEpochMilliseconds': layer_data['editingInfo']['lastEditDate'],
        },
        'itemMetadata': {
            **item, 'owner': item_data['owner'],
            'modifiedEpochMilliseconds': item_data['modified'],
            'accessInformation': item_data['accessInformation'],
        },
        'licenseAndUse': {
            'itemPage': f'https://www.arcgis.com/home/item.html?id={ITEM}',
            'attribution': 'National Park Service',
            'note': 'The pinned ArcGIS item contains the NPS data-use disclaimer.',
        },
        'supplements': {
            'yosemite': {
                'route': {**yosemite, 'attribution': 'Yosemite National Park'},
                'layerMetadata': yosemite_layer,
                'itemMetadata': {**yosemite_item, 'arcgisItem': YOSEMITE_ITEM},
                'note': 'Official Yosemite JMT/PCT geometry used only to trace short gaps in '
                        'the NPS modern route source.',
            },
            'pcta': {
                'route': {**pcta,
                          'attribution': 'Pacific Crest Trail Association, CC BY 4.0',
                          'license': 'https://creativecommons.org/licenses/by/4.0/'},
                'layerMetadata': pcta_layer,
                'note': 'Official PCTA centerline used only to trace short gaps where the JMT '
                        'and PCT share the same trail.',
            },
        },
    })
    print(f'Pinned the NPS modern John Muir Trail ({part_count} source parts) and official '
          'Yosemite/PCTA gap references.')


if __name__ == '__main__':
    main()
