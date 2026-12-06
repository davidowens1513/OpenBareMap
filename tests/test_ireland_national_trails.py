import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from openbaremap import digest
from regions import profile, provenance_files, region_style


ROOT = Path(__file__).resolve().parents[1]


class IrelandNationalTrailsTests(unittest.TestCase):
    def setUp(self):
        self.routes = json.loads((ROOT / 'national-trails.geojson').read_text())
        self.sources = json.loads((ROOT / 'national-trails-sources.json').read_text())
        self.summary = json.loads((ROOT / 'national-trails-summary.json').read_text())

    def test_published_route_suite_is_complete_and_unique(self):
        features = self.routes['features']
        names = [feature['properties']['name'] for feature in features]
        kinds = {}
        for feature in features:
            kind = feature['properties']['kind']
            kinds[kind] = kinds.get(kind, 0) + 1
            self.assertIn(feature['geometry']['type'], {'LineString', 'MultiLineString'})
            self.assertTrue(feature['geometry']['coordinates'])
        self.assertEqual(len(features), 55)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(kinds, {
            'Northern Ireland Waymarked Way': 10,
            'Sport Ireland Long Distance Waymarked Way': 45,
        })
        self.assertEqual(self.summary['counts_by_kind'], kinds)
        self.assertTrue(self.summary['publication_ready'])

    def test_source_record_pins_output_and_open_licences(self):
        output = self.sources['output']
        self.assertEqual(output['path'], 'national-trails.geojson')
        self.assertEqual(output['sha256'], digest(ROOT / output['path']))
        self.assertEqual(output['bytes'], (ROOT / output['path']).stat().st_size)
        sport = self.sources['sport_ireland']
        self.assertEqual(sport['licence'], 'Creative Commons Attribution 4.0')
        self.assertEqual(sport['dataset_url'],
                         'https://data.gov.ie/dataset/getirelandactive_trailroutes')
        self.assertEqual(self.sources['openstreetmap']['sha256'],
                         json.loads((ROOT / 'sources.lock.json').read_text())['osm']['sha256'])

    def test_routes_are_part_of_the_ireland_map_only(self):
        self.assertTrue(profile('ireland')['nationalTrails'])
        style = region_style('ireland')
        self.assertEqual(len(style['sources']['national-trails']['data']['features']), 55)
        ids = [layer['id'] for layer in style['layers']]
        self.assertLess(ids.index('national-trails'), ids.index('road-labels'))
        self.assertIn('national-trail-labels', ids)
        self.assertNotIn('national-trails', region_style('england-wales')['sources'])
        packaged = {path.name for path in provenance_files('ireland')}
        self.assertTrue({'national-trails.geojson', 'national-trails-sources.json',
                         'national-trails-summary.json'} <= packaged)

    def test_routes_are_locked_for_the_garmin_overlay(self):
        garmin_inputs = json.loads((ROOT / 'garmin/inputs.lock.json').read_text())
        locked = {item['path']: item for item in garmin_inputs['inputs']}
        self.assertEqual(locked['national-trails.geojson']['sha256'],
                         digest(ROOT / 'national-trails.geojson'))
        prepare = (ROOT / 'garmin/prepare_inputs.py').read_text()
        self.assertIn("'obm:national_trail':'yes'", prepare)
        self.assertIn("'obm:walking':'yes'", prepare)

    def test_release_versions_are_2_0_2(self):
        active = json.loads((ROOT / 'active-map.json').read_text())
        garmin = json.loads((ROOT / 'garmin/config.json').read_text())
        self.assertEqual(profile('ireland')['mapVersion'], '2.0.2')
        self.assertEqual(active['mapVersion'], '2.0.2')
        self.assertEqual(garmin['garminPackageRevision'], '2.0.2-national-trails-r1')
        self.assertEqual(garmin['nationalTrailResolution'], 20)


if __name__ == '__main__':
    unittest.main()
