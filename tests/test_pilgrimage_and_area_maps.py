import json
import unittest

from openbaremap import ROOT, digest
from regions import PILGRIMAGE_AND_AREA_MAPS, profile


class PilgrimageAndAreaMapsTest(unittest.TestCase):
    def test_profiles_catalogue_and_garmin_identities(self):
        self.assertEqual(len(PILGRIMAGE_AND_AREA_MAPS), 9)
        catalogue = {row['id'] for row in json.loads((ROOT / 'config/preview-regions.json').read_text())}
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in PILGRIMAGE_AND_AREA_MAPS:
            edition = profile(slug)
            self.assertIn(slug, catalogue)
            self.assertEqual(edition['garminFamilyId'], identities[slug]['familyId'])
            families.append(edition['garminFamilyId'])
            west, south, east, north = edition['bounds']
            for lon, lat in edition['validationAnchors'].values():
                self.assertLessEqual(west, lon)
                self.assertLessEqual(lon, east)
                self.assertLessEqual(south, lat)
                self.assertLessEqual(lat, north)
        self.assertEqual(families, list(range(5006, 5015)))

    def test_five_walks_have_complete_route_provenance(self):
        for slug in PILGRIMAGE_AND_AREA_MAPS[:5]:
            edition = profile(slug)
            self.assertTrue(edition['routeCorridor'])
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 100)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))

    def test_area_maps_are_not_presented_as_tracked_walks(self):
        for slug in PILGRIMAGE_AND_AREA_MAPS[5:]:
            edition = profile(slug)
            self.assertFalse(edition.get('routeCorridor', False))
            self.assertFalse((ROOT / 'regions' / slug / 'camino-route.geojson').exists())


if __name__ == '__main__':
    unittest.main()
