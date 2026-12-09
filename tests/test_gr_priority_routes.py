import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from area_groups import area_groups
from map_sets import MAP_SETS
from regions import GR_PRIORITY_ROUTES, profile, region_path


class GRPriorityRoutesTest(unittest.TestCase):
    def test_all_editions_are_formal_route_corridors(self):
        for region in GR_PRIORITY_ROUTES:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeOverlayId'], 'trail-route')
            self.assertTrue(region_path(region, 'trail-route.geojson').is_file(), region)

    def test_routes_have_plausible_lengths_and_pinned_relations(self):
        for region in GR_PRIORITY_ROUTES:
            provenance = json.loads(
                region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 50, region)
            self.assertLess(provenance['routeLengthKilometres'], 400, region)
            self.assertTrue(provenance['routeRelations'], region)
            self.assertIn('No straight route connectors', provenance['note'])

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in GR_PRIORITY_ROUTES]
        self.assertEqual(families, list(range(5184, 5194)))
        self.assertEqual(len(families), len(set(families)))

    def test_geographical_groups_are_canonical(self):
        groups = {group['title']: set(group['regions']) for group in area_groups()}
        alpine = set(GR_PRIORITY_ROUTES[:4])
        self.assertTrue(alpine <= groups['European Alps'])
        self.assertTrue(set(GR_PRIORITY_ROUTES[4:]) <= groups['Western Europe'])

    def test_current_batch_is_standalone(self):
        members = {member for item in MAP_SETS for member in item['members']}
        self.assertTrue(set(GR_PRIORITY_ROUTES).isdisjoint(members))

if __name__ == '__main__':
    unittest.main()
