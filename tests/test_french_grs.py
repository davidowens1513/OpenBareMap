import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from map_sets import MAP_SETS
from regions import FRENCH_GRS, GR34, profile, region_path


class FrenchGRsTest(unittest.TestCase):
    def test_all_editions_are_formal_route_corridors(self):
        for region in FRENCH_GRS:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeOverlayId'], 'trail-route')
            self.assertEqual(edition['country'], 'France')
            self.assertTrue(region_path(region, 'trail-route.geojson').is_file(), region)

    def test_gr34_is_an_ordered_seven_map_set(self):
        map_set = next(item for item in MAP_SETS if item['slug'] == 'gr34')
        self.assertEqual(tuple(map_set['members']), GR34)
        self.assertEqual(len(map_set['members']), 7)
        self.assertEqual(set(map_set['packages']), {'iOS', 'Android', 'Garmin'})
        self.assertEqual(
            [profile(region)['label'].split()[1] for region in GR34],
            [f'{index}/7' for index in range(1, 8)],
        )

    def test_other_grs_are_not_map_set_members(self):
        members = {member for item in MAP_SETS for member in item['members']}
        self.assertTrue(set(FRENCH_GRS[7:]).isdisjoint(members))

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in FRENCH_GRS]
        self.assertEqual(families, list(range(5162, 5173)))
        self.assertEqual(len(families), len(set(families)))

    def test_routes_have_plausible_lengths(self):
        for region in FRENCH_GRS:
            provenance = json.loads(region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 100, region)
            self.assertLess(provenance['routeLengthKilometres'], 450, region)


if __name__ == '__main__':
    unittest.main()
