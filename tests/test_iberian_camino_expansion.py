import json
import unittest

from openbaremap import ROOT, digest
from regions import IBERIAN_CAMINO_EXPANSION, profile


class IberianCaminoExpansionTest(unittest.TestCase):
    def test_all_nine_profiles_and_provenance(self):
        self.assertEqual(len(IBERIAN_CAMINO_EXPANSION), 9)
        families = []
        for region in IBERIAN_CAMINO_EXPANSION:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'])
            families.append(edition['garminFamilyId'])
            directory = ROOT / 'regions' / region
            route = json.loads((directory / 'camino-route.geojson').read_text())
            self.assertGreater(len(route['features']), 0)
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 100)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'camino-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
        self.assertEqual(families, list(range(4997, 5006)))

    def test_complete_branch_scope(self):
        finisterre = json.loads((ROOT / 'regions/camino-finisterre-muxia' /
                                 'boundary-source.json').read_text())
        self.assertEqual([row['relation'].rsplit('/', 1)[-1] for row in finisterre['routes']], ['385098'])
        mozarabe = []
        for region in IBERIAN_CAMINO_EXPANSION[5:8]:
            record = json.loads((ROOT / 'regions' / region / 'boundary-source.json').read_text())
            mozarabe.extend(row['relation'].rsplit('/', 1)[-1] for row in record['routes'])
        for relation in ('7400576', '14689195', '1211396', '9631621', '9537946', '9881816'):
            self.assertIn(relation, mozarabe)
        lebaniego = json.loads((ROOT / 'regions/camino-lebaniego-vadiniense' /
                                'boundary-source.json').read_text())
        self.assertEqual(lebaniego['excludedRoute']['relation'].rsplit('/', 1)[-1], '21015017')


if __name__ == '__main__':
    unittest.main()
