import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from map_sets import MAP_SETS_BY_SLUG
from regions import TRANSCAUCASIAN_TRAIL, profile, region_path


class TranscaucasianTrailTest(unittest.TestCase):
    def test_set_contains_every_implemented_section(self):
        self.assertEqual(len(TRANSCAUCASIAN_TRAIL), 12)
        self.assertEqual(
            tuple(MAP_SETS_BY_SLUG['transcaucasian-trail']['members']),
            TRANSCAUCASIAN_TRAIL,
        )
        for index, region in enumerate(TRANSCAUCASIAN_TRAIL, 1):
            label = profile(region)['label']
            self.assertIn(f' {index}/12 ', label)
            self.assertNotIn(f'{index} of 12', label)

    def test_every_section_has_a_locked_official_route_and_corridor(self):
        for region in TRANSCAUCASIAN_TRAIL:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeOverlayLabel'], 'Transcaucasian Trail', region)
            self.assertTrue(region_path(region, 'transcaucasian-trail-route.geojson').is_file(), region)
            provenance = json.loads(region_path(region, 'boundary-source.json').read_text())
            self.assertEqual(len(provenance['sources']), 1, region)
            self.assertIn('transcaucasiantrail.org', provenance['reference']['url'], region)
            self.assertGreater(provenance['routeLengthKilometres'], 50, region)

    def test_new_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in TRANSCAUCASIAN_TRAIL]
        self.assertEqual(families, list(range(5043, 5055)))
        self.assertEqual(len(families), len(set(families)))


if __name__ == '__main__':
    unittest.main()
