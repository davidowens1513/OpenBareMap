import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from regions import GERMAN_PYRENEES_TRAILS, profile, region_path


class GermanPyreneesTrailsTest(unittest.TestCase):
    def test_all_editions_are_independent_route_corridors(self):
        for region in GERMAN_PYRENEES_TRAILS:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeOverlayId'], 'trail-route')
            self.assertTrue(region_path(region, 'trail-route.geojson').is_file(), region)

    def test_german_editions_are_not_a_map_set(self):
        from map_sets import MAP_SETS
        german = set(GERMAN_PYRENEES_TRAILS[:8])
        self.assertFalse(any(german <= set(item['members']) for item in MAP_SETS))

    def test_combined_pyrenees_map_has_three_named_lines(self):
        path = region_path('gr10-gr11-pyrenees', 'trail-route.geojson')
        overlay = json.loads(path.read_text())
        self.assertEqual([feature['properties']['name'] for feature in overlay['features']],
                         ['GR10', 'GR11', 'HRP'])

    def test_combined_pyrenees_coverage_names_both_routes_at_both_coasts(self):
        edition = profile('gr10-gr11-pyrenees')
        self.assertEqual(
            {edition['destinationLabels'][key] for key in edition['destinations']
             if key.startswith(('gr10-', 'gr11-', 'hrp-'))},
            {'GR10 Atlantic', 'GR10 Mediterranean',
             'GR11 Atlantic', 'GR11 Mediterranean',
             'HRP Atlantic', 'HRP Mediterranean'},
        )

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in GERMAN_PYRENEES_TRAILS]
        self.assertEqual(families, list(range(5153, 5162)))
        self.assertEqual(len(families), len(set(families)))

    def test_routes_have_substantial_mapped_length(self):
        for region in GERMAN_PYRENEES_TRAILS:
            provenance = json.loads(region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 75, region)


if __name__ == '__main__':
    unittest.main()
