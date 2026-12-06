import json
import unittest

from openbaremap import ROOT, digest
from prepare_uk_ireland_trails import EDITIONS
from regions import REGIONS, UK_IRELAND_TRAILS, profile


class UKIrelandTrailsTest(unittest.TestCase):
    def test_collection_contains_the_five_requested_trails(self):
        self.assertEqual(tuple(EDITIONS), UK_IRELAND_TRAILS)
        self.assertEqual(len(UK_IRELAND_TRAILS), 5)
        self.assertLessEqual(set(UK_IRELAND_TRAILS), set(REGIONS))

    def test_profiles_use_complete_pinned_route_corridors(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in UK_IRELAND_TRAILS:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'])
            self.assertEqual(edition['routeBufferMetres'], 10000)
            self.assertEqual(provenance['routeRelations'], [EDITIONS[slug]['relation']])
            self.assertGreater(provenance['routeLengthKilometres'], 100)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5038, 5043)))


if __name__ == '__main__':
    unittest.main()
