import json
import unittest

from shapely.geometry import Point, shape

from openbaremap import ROOT, digest
from regions import JOHN_MUIR_TRAIL, profile


class JohnMuirTrailTest(unittest.TestCase):
    def test_complete_route_profile_and_provenance(self):
        self.assertEqual(JOHN_MUIR_TRAIL, ('john-muir-trail',))
        edition = profile('john-muir-trail')
        self.assertEqual(edition['label'], 'John Muir Trail')
        self.assertEqual(edition['garminFamilyId'], 4987)
        self.assertTrue(edition['routeCorridor'])
        directory = ROOT / 'regions/john-muir-trail'
        route_data = json.loads((directory / 'camino-route.geojson').read_text())
        route = shape(route_data['features'][0]['geometry'])
        self.assertEqual(route.geom_type, 'LineString')
        self.assertLess(Point(route.coords[0]).distance(Point(-119.558193, 37.732611)), .0003)
        self.assertLess(Point(route.coords[-1]).distance(Point(-118.292276, 36.578518)), .0003)
        provenance = json.loads((directory / 'boundary-source.json').read_text())
        self.assertGreater(provenance['routeLengthKilometres'], 339)
        self.assertLess(provenance['routeLengthKilometres'], 341)
        self.assertGreater(provenance['coverageSquareKilometres'], 4800)
        self.assertLess(provenance['coverageSquareKilometres'], 5200)
        self.assertTrue(provenance['whitneyPortalExcluded'])
        self.assertEqual([row['attribution'] for row in provenance['sources']], [
            'National Park Service', 'Pacific Crest Trail Association, CC BY 4.0'])
        self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
        self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))

    def test_nps_source_and_assembly_are_pinned(self):
        provenance = json.loads((ROOT / 'regions/john-muir-trail' /
                                 'boundary-source.json').read_text())
        source = provenance['authoritativeRoute']
        self.assertEqual(source['attribution'], 'National Park Service')
        self.assertEqual(source['arcgisItem'], '38dfd522304741bb8d1e4881f354a821')
        self.assertRegex(source['sha256'], r'^[0-9a-f]{64}$')
        source_path = ROOT / source['path']
        if source_path.exists():
            self.assertEqual(source['sha256'], digest(source_path))
        audit = provenance['assemblyAudit']
        self.assertGreater(audit['selectedSourceParts'], 100)
        self.assertLessEqual(audit['largestSourceGapMetres'], 200)
        self.assertLess(audit['sourceGapStraightTotalMetres'], 1000)
        self.assertEqual(len(audit['materialGapTraces']), 5)
        self.assertEqual({row['reference'] for row in audit['materialGapTraces']}, {
            'Yosemite National Park JMT/PCT',
            'Pacific Crest Trail Association centerline',
        })


if __name__ == '__main__':
    unittest.main()
