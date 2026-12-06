import json
import unittest

from shapely.geometry import Point, shape

from openbaremap import ROOT, digest
from regions import VIA_FRANCIGENA, profile


class ViaFrancigenaTest(unittest.TestCase):
    def test_collection_profiles_and_complete_official_scope(self):
        self.assertEqual(len(VIA_FRANCIGENA), 9)
        families = []
        principal = 0.0
        displayed = 0.0
        for index, region in enumerate(VIA_FRANCIGENA, 1):
            edition = profile(region)
            self.assertTrue(edition['label'].startswith(f'Via Francigena {index}/9 '))
            self.assertTrue(edition['routeCorridor'])
            families.append(edition['garminFamilyId'])
            directory = ROOT / 'regions' / region
            route = json.loads((directory / 'camino-route.geojson').read_text())
            self.assertGreater(len(route['features']), 0)
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            principal += provenance['principalRouteLengthKilometres']
            displayed += provenance['displayedTrackLengthKilometres']
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            self.assertTrue(provenance['francigenaBritannicaExcluded'])
            self.assertTrue(provenance['englishChannelConnectionExcluded'])
        self.assertEqual(families, list(range(4988, 4997)))
        self.assertGreater(principal, 3190)
        self.assertLess(principal, 3225)
        self.assertGreater(displayed, principal)

    def test_endpoints_channel_break_and_variants(self):
        first = ROOT / 'regions' / VIA_FRANCIGENA[0]
        features = json.loads((first / 'camino-route.geojson').read_text())['features']
        points = [Point(coordinate[:2]) for feature in features
                  for coordinate in feature['geometry']['coordinates']]
        self.assertLess(min(point.distance(Point(1.080, 51.280)) for point in points), .02)
        self.assertLess(min(point.distance(Point(1.85, 50.95)) for point in points), .03)

        fourth = json.loads((ROOT / 'regions' / VIA_FRANCIGENA[3] /
                             'boundary-source.json').read_text())
        eighth = json.loads((ROOT / 'regions' / VIA_FRANCIGENA[7] /
                             'boundary-source.json').read_text())
        self.assertIn('Italy - Variant of Val di Susa', fourth['includedSections'])
        self.assertEqual(set(eighth['includedSections']) & {
            'Italy - Variant Monte S.Angelo', 'Italy - Variant Litoranea',
            'Italy - Variant Bradanica'}, {
            'Italy - Variant Monte S.Angelo', 'Italy - Variant Litoranea',
            'Italy - Variant Bradanica'})

        last = ROOT / 'regions' / VIA_FRANCIGENA[-1]
        route = json.loads((last / 'camino-route.geojson').read_text())
        geometry = [shape(feature['geometry']) for feature in route['features']]
        leuca = Point(18.36, 39.80)
        self.assertLess(min(line.distance(leuca) for line in geometry), .08)

    def test_official_source_is_pinned(self):
        lock_path = ROOT / 'data/regions/via-francigena-inputs/sources.lock.json'
        if not lock_path.exists():
            self.skipTest('Optional Via Francigena source payload is not installed')
        lock = json.loads(lock_path.read_text())
        self.assertEqual(lock['walkingTracks']['principalStageCount'], 149)
        self.assertEqual(lock['scope']['excludedSection'], 'England - Francigena Britannica')
        for key in ('walkingTracks', 'apiDefinition'):
            record = lock[key]
            self.assertEqual(record['sha256'], digest(ROOT / record['path']))


if __name__ == '__main__':
    unittest.main()
