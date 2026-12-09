import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from prepare_alta_via_via_degli_dei_hrp import EDITIONS, VIA_DEGLI_DEI_STAGES
from regions import ALTA_VIA_VIA_DEGLI_DEI_HRP, ITALIAN_ROUTE_TRAILS, profile, region_path


class AltaViaViaDegliDeiHrpTest(unittest.TestCase):
    def test_release_and_registry_match(self):
        self.assertEqual(tuple(EDITIONS), ITALIAN_ROUTE_TRAILS)
        self.assertEqual(ALTA_VIA_VIA_DEGLI_DEI_HRP,
                         (*ITALIAN_ROUTE_TRAILS, 'gr10-gr11-pyrenees'))

    def test_new_maps_are_independent_route_corridors(self):
        for region in ITALIAN_ROUTE_TRAILS:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeOverlayId'], 'trail-route')
            self.assertEqual(edition['country'], 'Italy')
            self.assertTrue(region_path(region, 'trail-route.geojson').is_file())

    def test_via_degli_dei_has_all_six_principal_stages(self):
        provenance = json.loads(
            region_path('via-degli-dei', 'boundary-source.json').read_text())
        relations = set(map(int, provenance['routeRelations']))
        self.assertLessEqual(set(VIA_DEGLI_DEI_STAGES), relations)
        self.assertIn(222322, relations)

    def test_lengths_are_plausible(self):
        expected = {
            'alta-via-1': (105, 135),
            'alta-via-2': (145, 190),
            'via-degli-dei': (110, 140),
        }
        for region, limits in expected.items():
            provenance = json.loads(
                region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], limits[0])
            self.assertLess(provenance['routeLengthKilometres'], limits[1])

    def test_garmin_families_follow_previous_batch(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        self.assertEqual(
            [identities[region]['familyId'] for region in ITALIAN_ROUTE_TRAILS],
            [5210, 5211, 5212],
        )


if __name__ == '__main__':
    unittest.main()
