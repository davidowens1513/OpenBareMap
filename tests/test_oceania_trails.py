import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from map_sets import MAP_SETS_BY_SLUG
from regions import (AUSTRALIAN_ALPS_WALKING_TRACK, BIBBULMUN_TRACK,
                     OCEANIA_TRAILS, TE_ARAROA, profile, region_path)


class OceaniaTrailsTest(unittest.TestCase):
    def test_numbered_map_sets_are_complete(self):
        expected = {
            'bibbulmun-track': BIBBULMUN_TRACK,
            'australian-alps-walking-track': AUSTRALIAN_ALPS_WALKING_TRACK,
            'te-araroa': TE_ARAROA,
        }
        for slug, members in expected.items():
            self.assertEqual(tuple(MAP_SETS_BY_SLUG[slug]['members']), members)
            for index, region in enumerate(members, 1):
                label = profile(region)['label']
                self.assertIn(f' {index}/{len(members)} ', label)
                self.assertNotIn(f'{index} of {len(members)}', label)

    def test_every_route_is_outlined_and_provenanced(self):
        for region in OCEANIA_TRAILS:
            edition = profile(region)
            self.assertTrue(edition.get('routeCorridor') or edition.get('routeOverlay'), region)
            self.assertTrue(region_path(region, 'oceania-trail-route.geojson').is_file(), region)
            provenance = json.loads(region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 25, region)

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in OCEANIA_TRAILS]
        self.assertEqual(families, list(range(5055, 5079)))
        self.assertEqual(len(families), len(set(families)))

    def test_rakiura_is_a_wider_area_with_a_route_overlay(self):
        edition = profile('rakiura-stewart-island')
        self.assertTrue(edition['routeOverlay'])
        self.assertFalse(edition.get('routeCorridor', False))


if __name__ == '__main__':
    unittest.main()
