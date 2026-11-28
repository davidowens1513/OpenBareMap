#!/usr/bin/env python3
"""Pin the reviewed permanent-ice inputs for the November 28 collection."""

import argparse
import json
from pathlib import Path

import osmium
from shapely.geometry import box, shape

from build_region_geometry import permanent_ice_class
from openbaremap import ROOT, digest, write
from regions import profile, region_path


US_INVENTORY = 'https://doi.org/10.15760/geology-data.03'
US_POLYGONS = 'https://apps.fs.usda.gov/fsgisx02/rest/services/wo_nfs_gstc/WO_OSC_Glaciers/MapServer/2'
JAPAN_STUDIES = {
    'glaciers': 'https://doi.org/10.5194/tc-16-1091-2022',
    'kaerazuzawa': 'https://doi.org/10.3389/feart.2025.1442884',
    'daisekkei': 'https://doi.org/10.5026/jgeography.134.217',
    'tsurugisawa': 'https://doi.org/10.5331/seppyo.46.11',
}
JAPAN_WAYS = {
    630075291: ('glacier', 'Kaerazuzawa Glacier', 'kaerazuzawa'),
    630078210: ('glacier', 'Karamatsuzawa Glacier', 'glaciers'),
    924347232: ('glacier', 'Komado Glacier', 'glaciers'),
    924821690: ('glacier', 'Gozenzawa Glacier', 'glaciers'),
    924821694: ('glacier', 'Kuranosuke Glacier', 'glaciers'),
    925838166: ('permanent_snow', 'Hakuba Daisekkei', 'daisekkei'),
    925848898: ('permanent_snow', 'Tsurugisawa Snowfield', 'tsurugisawa'),
    925848901: ('glacier', 'Sannomado Glacier', 'glaciers'),
    927699864: ('glacier', 'Kakunezato Glacier', 'glaciers'),
    1323581333: ('glacier', 'Ikenotan Glacier', 'glaciers'),
}


def japan_features(source):
    factory = osmium.geom.GeoJSONFactory()
    features = {}

    class IceAreas(osmium.SimpleHandler):
        def area(self, area):
            if not area.from_way() or area.orig_id() not in JAPAN_WAYS:
                return
            if permanent_ice_class(area.tags) != 'glacier':
                raise ValueError(f'Unexpected source classification at OSM way {area.orig_id()}')
            kind, name, study = JAPAN_WAYS[area.orig_id()]
            features[area.orig_id()] = {
                'type': 'Feature',
                'geometry': json.loads(factory.create_multipolygon(area)),
                'properties': {'class': kind, 'name': name, 'source_id': f'way/{area.orig_id()}',
                               'source': JAPAN_STUDIES[study]},
            }

    IceAreas().apply_file(str(source), locations=True, idx='flex_mem')
    if set(features) != set(JAPAN_WAYS):
        raise ValueError('One or more reviewed Japanese ice outlines are missing')
    return [features[key] for key in sorted(features)]


def us_features(source):
    classes = {'glacier': 'glacier', 'perennial snowfield': 'permanent_snow'}
    collection = json.loads(source.read_text())
    if collection.get('type') != 'FeatureCollection' or not collection.get('features'):
        raise ValueError('The Forest Service query did not return a feature collection')
    features = []
    for feature in collection['features']:
        fields = feature['properties']
        category = fields['CLASS'].casefold()
        if category == 'buried ice':
            continue
        properties = {'class': classes[category], 'source': US_INVENTORY,
                      'source_id': fields['INV_ID'], 'imagery_year': fields['YEAR']}
        if name := (fields.get('GLACNAME') or '').strip():
            properties['name'] = name
        features.append({**feature, 'properties': properties})
    return sorted(features, key=lambda feature: feature['properties']['source_id'])


def pin(region, features, metadata):
    footprint = box(*profile(region)['bounds'])
    identities = set()
    for feature in features:
        geometry = shape(feature['geometry'])
        identity = feature['properties']['source_id']
        if (not geometry.is_valid or geometry.is_empty or not geometry.intersects(footprint)
                or geometry.geom_type not in ('Polygon', 'MultiPolygon') or identity in identities):
            raise ValueError(f'Invalid or repeated reviewed outline in {region}: {identity}')
        identities.add(identity)
    output = region_path(region, 'reviewed-permanent-ice.geojson')
    write(output, {'type': 'FeatureCollection', 'features': features})
    lock_path = region_path(region, 'sources.lock.json')
    lock = json.loads(lock_path.read_text())
    lock['permanentIce'] = {'path': str(output.relative_to(ROOT)), 'sha256': digest(output),
                            'classes': ['glacier', 'permanent_snow'], **metadata}
    write(lock_path, lock)
    print(f'Pinned {len(features)} reviewed outlines for {region}')


def main(us_inventory):
    japan = 'northern-japan-alps'
    source = json.loads(region_path(japan, 'sources.lock.json').read_text())['osm']
    osm = ROOT / source['path']
    if digest(osm) != source['sha256']:
        raise ValueError('The Japanese OSM extract differs from its source lock')
    pin(japan, japan_features(osm), {
        'attribution': 'OpenStreetMap contributors (outlines), classified against published field studies',
        'references': JAPAN_STUDIES,
    })
    pin('us-sequoia-kings-canyon', us_features(us_inventory), {
        'attribution': 'Fountain, Glenn and McNeil glacier and perennial snowfield inventory (CC0)',
        'inventoryDOI': US_INVENTORY, 'polygonService': US_POLYGONS,
        'serviceResponseSHA256': digest(us_inventory),
    })


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('us_inventory', type=Path)
    main(parser.parse_args().us_inventory)
