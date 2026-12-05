import json
import unittest

from shapely.geometry import shape

from openbaremap import ROOT, digest
from regions import APPALACHIAN_TRAIL, profile


class AppalachianTrailTest(unittest.TestCase):
    def test_numbered_collection_profiles_and_provenance(self):
        self.assertEqual(len(APPALACHIAN_TRAIL), 8)
        previous_end = None
        total_length = 0
        for number, region in enumerate(APPALACHIAN_TRAIL, 1):
            edition = profile(region)
            self.assertTrue(edition['label'].startswith(f'Appalachian Trail {number}/8 '))
            self.assertEqual(edition['garminFamilyId'], 4968 + number)
            self.assertTrue(edition['routeCorridor'])
            directory = ROOT / 'regions' / region
            route = json.loads((directory / 'camino-route.geojson').read_text())
            self.assertGreaterEqual(len(route['features']), 1)
            main = shape(route['features'][0]['geometry'])
            if previous_end is not None:
                self.assertEqual(tuple(main.coords[0]), previous_end)
            previous_end = tuple(main.coords[-1])
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertEqual(provenance['superroute']['id'], 156553)
            self.assertEqual(len(provenance['routeRelations']), 12)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            total_length += provenance['routeLengthKilometres']
        self.assertGreater(total_length, 3300)
        self.assertLess(total_length, 3500)

    def test_approach_is_separate_and_alternatives_are_excluded(self):
        first = ROOT / 'regions' / APPALACHIAN_TRAIL[0]
        route = json.loads((first / 'camino-route.geojson').read_text())
        self.assertEqual(route['features'][1]['properties']['name'], 'Appalachian Approach Trail')
        for region in APPALACHIAN_TRAIL:
            provenance = json.loads((ROOT / 'regions' / region / 'boundary-source.json').read_text())
            self.assertIn('alternative', provenance['excludedRelationRoles'])


if __name__ == '__main__':
    unittest.main()
