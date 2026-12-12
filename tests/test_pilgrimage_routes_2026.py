import json
import sys
import unittest
from pathlib import Path

from shapely.geometry import shape


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from explore_pages import TOPICS, topic_region_ids
from openbaremap import digest
from prepare_pilgrimage_routes_2026 import EDITIONS
from regions import PILGRIMAGE_ROUTES_2026, REGIONS, profile, region_path
from stage_pilgrimage_routes_2026 import verify_release_audits


class PilgrimageRoutes2026Test(unittest.TestCase):
    def test_registered_editions_and_unique_garmin_families(self):
        self.assertEqual(tuple(EDITIONS), PILGRIMAGE_ROUTES_2026)
        self.assertLessEqual(set(PILGRIMAGE_ROUTES_2026), set(REGIONS))
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in PILGRIMAGE_ROUTES_2026]
        self.assertEqual(families, list(range(5367, 5374)))
        self.assertEqual(len(families), len(set(families)))

    def test_route_corridors_are_pinned_and_disclosed(self):
        for region in PILGRIMAGE_ROUTES_2026:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertTrue(edition['routeDisclosure'], region)
            route = region_path(region, 'trail-route.geojson')
            provenance = json.loads(region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 10, region)
            self.assertEqual(provenance['routeSHA256'], digest(route), region)
            self.assertFalse(shape(json.loads(route.read_text())['features'][0]['geometry']).is_empty)

    def test_jasna_gora_disclosure_is_unambiguous(self):
        edition = profile('warsaw-jasna-gora-pilgrimage')
        self.assertIn('Warsaw Way of St James', edition['routeDisclosure'])
        self.assertIn('does not represent every', edition['routeDisclosure'])
        self.assertIn('vary', edition['routeDisclosure'])

    def test_all_are_caminos_and_long_distance_walks(self):
        caminos = topic_region_ids(TOPICS['caminos'])
        walks = topic_region_ids(TOPICS['long-distance-walks'])
        self.assertLessEqual(set(PILGRIMAGE_ROUTES_2026), caminos)
        self.assertLessEqual(set(PILGRIMAGE_ROUTES_2026), walks)

    def test_named_summits_and_permanent_ice_are_release_gates(self):
        verify_release_audits()
        kailash = json.loads(
            region_path('mount-kailash-outer-kora', 'permanent-ice-audit.json').read_text())
        self.assertGreater(kailash['deliveredCounts']['glacier'], 0)
        self.assertEqual(kailash['deliveredCounts']['permanent_snow'], 0)


if __name__ == '__main__':
    unittest.main()
