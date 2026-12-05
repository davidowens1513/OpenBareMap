import json
import unittest

from openbaremap import ROOT, digest
from regions import profile


class CaminoSanabresTest(unittest.TestCase):
    def test_complete_route_profile_and_provenance(self):
        edition = profile('camino-sanabres')
        self.assertEqual(edition['garminFamilyId'], 4968)
        self.assertEqual(edition['appBundleName'], 'Camino-Sanabres')
        self.assertTrue(edition['routeCorridor'])

        directory = ROOT/'regions/camino-sanabres'
        route = json.loads((directory/'camino-route.geojson').read_text())
        self.assertEqual(
            [feature['properties']['name'] for feature in route['features']],
            ['Camino Sanabrés via Laza', 'Camino Sanabrés via Verín/Monterrei'],
        )
        provenance = json.loads((directory/'boundary-source.json').read_text())
        self.assertEqual(provenance['connectorWayIds'], [1534112561, 87643716])
        self.assertEqual([row['relationVersion'] for row in provenance['routes']], [122, 236, 68])
        self.assertGreater(provenance['coverageSquareKilometres'], 7000)
        self.assertEqual(provenance['routeSHA256'], digest(directory/'camino-route.geojson'))
        self.assertEqual(provenance['coverageSHA256'], digest(directory/'coverage.geojson'))


if __name__ == '__main__':
    unittest.main()
