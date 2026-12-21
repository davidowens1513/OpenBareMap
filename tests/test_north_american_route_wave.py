import json
import unittest

from openbaremap import ROOT, digest
from map_sets import MAP_SETS_BY_SLUG
from prepare_north_american_route_wave import EDITIONS
from regions import (INTERNATIONAL_APPALACHIAN_TRAIL, NORTH_AMERICAN_ROUTE_WAVE,
                     NORTH_COUNTRY_TRAIL, REGIONS, SUPERIOR_HIKING_TRAIL, profile)


class NorthAmericanRouteWaveTest(unittest.TestCase):
    def test_release_contains_nineteen_numbered_maps(self):
        self.assertEqual(tuple(EDITIONS), NORTH_AMERICAN_ROUTE_WAVE)
        self.assertEqual(len(NORTH_COUNTRY_TRAIL), 13)
        self.assertEqual(len(SUPERIOR_HIKING_TRAIL), 2)
        self.assertEqual(len(INTERNATIONAL_APPALACHIAN_TRAIL), 4)
        self.assertLessEqual(set(NORTH_AMERICAN_ROUTE_WAVE), set(REGIONS))

    def test_every_map_has_locked_route_mountain_and_snow_policies(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in NORTH_AMERICAN_ROUTE_WAVE:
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
        self.assertEqual(families, list(range(5450, 5469)))

    def test_all_three_routes_have_main_pages_and_complete_download_sets(self):
        expected = {
            'north-country-trail': NORTH_COUNTRY_TRAIL,
            'superior-hiking-trail': SUPERIOR_HIKING_TRAIL,
            'international-appalachian-trail': INTERNATIONAL_APPALACHIAN_TRAIL,
        }
        for slug, members in expected.items():
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(item['kind'], 'Route set')
            self.assertEqual(tuple(item['members']), members)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})


if __name__ == '__main__':
    unittest.main()
