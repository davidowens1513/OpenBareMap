import json
import unittest

from openbaremap import ROOT, digest
from map_sets import MAP_SETS_BY_SLUG
from prepare_worldwide_route_wave import EDITIONS
from regions import JIRISAN_DULLE_GIL, REGIONS, WORLDWIDE_ROUTE_WAVE, profile


class WorldwideRouteWaveTest(unittest.TestCase):
    def test_release_contains_five_maps(self):
        self.assertEqual(tuple(EDITIONS), WORLDWIDE_ROUTE_WAVE)
        self.assertEqual(len(JIRISAN_DULLE_GIL), 2)
        self.assertLessEqual(set(WORLDWIDE_ROUTE_WAVE), set(REGIONS))

    def test_every_map_has_locked_route_mountain_and_snow_policies(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in WORLDWIDE_ROUTE_WAVE:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertIn('requireSummitFeatures', edition, slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 20, slug)
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'],
                             digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5469, 5474)))

    def test_jirisan_has_a_main_page_and_complete_download_set(self):
        item = MAP_SETS_BY_SLUG['jirisan-dulle-gil']
        self.assertEqual(item['kind'], 'Route set')
        self.assertEqual(tuple(item['members']), JIRISAN_DULLE_GIL)
        self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})

    def test_safety_and_geometry_disclosures_are_present(self):
        chilkoot = profile('chilkoot-trail')['routeDisclosure']
        mayab = profile('camino-del-mayab')['routeDisclosure']
        self.assertIn('border', chilkoot.lower())
        self.assertIn('not an official', mayab.lower())


if __name__ == '__main__':
    unittest.main()
