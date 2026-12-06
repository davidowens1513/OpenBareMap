import json
import unittest

from shapely.geometry import shape

from openbaremap import ROOT, digest
from regions import PACIFIC_CREST_TRAIL, profile


class PacificCrestTrailTest(unittest.TestCase):
    def test_numbered_collection_profiles_and_provenance(self):
        self.assertEqual(len(PACIFIC_CREST_TRAIL), 10)
        previous_end = None
        total_length = 0
        for number, region in enumerate(PACIFIC_CREST_TRAIL, 1):
            edition = profile(region)
            self.assertTrue(edition['label'].startswith(f'Pacific Crest Trail {number}/10 '))
            self.assertEqual(edition['garminFamilyId'], 4976 + number)
            self.assertTrue(edition['routeCorridor'])
            directory = ROOT / 'regions' / region
            route = json.loads((directory / 'camino-route.geojson').read_text())
            self.assertEqual(len(route['features']), 1)
            main = shape(route['features'][0]['geometry'])
            if previous_end is not None:
                self.assertEqual(tuple(main.coords[0]), previous_end)
            previous_end = tuple(main.coords[-1])
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertEqual(provenance['supplementaryOSM']['superroute']['id'], 1225378)
            self.assertEqual(len(provenance['supplementaryOSM']['relationAudit']), 29)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            self.assertTrue(provenance['canadianConnectorExcluded'])
            self.assertEqual(provenance['attribution'],
                             'Pacific Crest Trail Association, CC BY 4.0')
            total_length += provenance['routeLengthKilometres']
        self.assertGreater(total_length, 4250)
        self.assertLess(total_length, 4300)
        self.assertAlmostEqual(previous_end[1], 49.0003017, places=5)

    def test_authoritative_source_and_osm_order_anomaly_are_recorded(self):
        first = json.loads((ROOT / 'regions' / PACIFIC_CREST_TRAIL[0] /
                            'boundary-source.json').read_text())
        source = first['authoritativeCenterline']
        self.assertGreater(source['coordinateCount'], 1_000_000)
        self.assertRegex(source['sha256'], r'^[0-9a-f]{64}$')
        source_path = ROOT / source['path']
        if source_path.exists():
            self.assertEqual(source['sha256'], digest(source_path))
        audits = first['supplementaryOSM']['relationAudit']
        section_g = next(row for row in audits if row['id'] == 1243679)
        self.assertGreater(section_g['largestListedOrderGapMetres'], 10_000)


if __name__ == '__main__':
    unittest.main()
