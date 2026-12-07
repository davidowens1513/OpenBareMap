import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from openbaremap import ROOT, digest
from prepare_british_long_routes import EDITIONS
from regions import (BRITISH_LONG_ROUTES, OFFAS_DYKE_PATH,
                     PENNINE_WAY, REGIONS, SOUTHERN_UPLAND_WAY, profile)


class BritishLongRoutesTest(unittest.TestCase):
    def test_collection_contains_six_complete_routes_in_nine_maps(self):
        self.assertEqual(tuple(EDITIONS), BRITISH_LONG_ROUTES)
        self.assertEqual(len(BRITISH_LONG_ROUTES), 9)
        self.assertLessEqual(set(BRITISH_LONG_ROUTES), set(REGIONS))
        self.assertEqual(tuple(map(len, (PENNINE_WAY, OFFAS_DYKE_PATH,
                                         SOUTHERN_UPLAND_WAY))), (2, 2, 2))

    def test_every_map_has_a_pinned_route_corridor(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in BRITISH_LONG_ROUTES:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10000)
            self.assertGreater(provenance['routeLengthKilometres'], 50, slug)
            self.assertEqual(provenance['routeRelations'], [EDITIONS[slug]['parent']])
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, [5079, 5080, 5083, 5084, 5085, 5086, 5087, 5088, 5089])

    def test_numbered_titles_follow_existing_set_format(self):
        for members in (PENNINE_WAY, OFFAS_DYKE_PATH, SOUTHERN_UPLAND_WAY):
            total = len(members)
            for index, slug in enumerate(members, 1):
                self.assertIn(f'{index}/{total}', profile(slug)['label'])
                self.assertIn(f'{index}-of-{total}', profile(slug)['appBundleName'])


if __name__ == '__main__':
    unittest.main()
