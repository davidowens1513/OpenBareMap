import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from area_groups import area_groups
from map_sets import MAP_SETS
from regions import GR92, SPANISH_GRS, profile, region_path


class SpanishGRsTest(unittest.TestCase):
    def test_all_editions_are_formal_route_corridors(self):
        for region in SPANISH_GRS:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeOverlayId'], 'trail-route')
            self.assertEqual(edition['country'], 'Spain')
            self.assertTrue(region_path(region, 'trail-route.geojson').is_file(), region)

    def test_gr92_is_an_ordered_five_map_set(self):
        map_set = next(item for item in MAP_SETS if item['slug'] == 'gr92')
        self.assertEqual(tuple(map_set['members']), GR92)
        self.assertEqual(len(map_set['members']), 5)
        self.assertEqual(set(map_set['packages']), {'iOS', 'Android', 'Garmin'})
        self.assertEqual(
            [profile(region)['label'].split()[1] for region in GR92],
            [f'{index}/5' for index in range(1, 6)],
        )

    def test_other_grs_are_not_map_set_members(self):
        members = {member for item in MAP_SETS for member in item['members']}
        self.assertTrue(set(SPANISH_GRS[5:]).isdisjoint(members))

    def test_island_routes_use_mediterranean_islands_app_group(self):
        groups = {group['title']: set(group['regions']) for group in area_groups()}
        self.assertIn('gr221-ruta-pedra-en-sec', groups['Mediterranean Islands'])
        self.assertIn('gr223-cami-de-cavalls', groups['Mediterranean Islands'])
        self.assertTrue(set(SPANISH_GRS) - {
            'gr221-ruta-pedra-en-sec', 'gr223-cami-de-cavalls'
        } <= groups['Western Europe'])

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in SPANISH_GRS]
        self.assertEqual(families, list(range(5173, 5184)))
        self.assertEqual(len(families), len(set(families)))

    def test_routes_have_plausible_lengths(self):
        for region in SPANISH_GRS:
            provenance = json.loads(region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 40, region)
            self.assertLess(provenance['routeLengthKilometres'], 700, region)


if __name__ == '__main__':
    unittest.main()
