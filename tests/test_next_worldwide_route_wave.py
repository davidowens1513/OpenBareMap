import json
import unittest

from openbaremap import ROOT, digest
from map_sets import MAP_SETS_BY_SLUG
from prepare_next_worldwide_route_wave import EDITIONS, ROUTE_EDITIONS
from regions import (BENTON_MACKAYE_TRAIL, MOUNTAINS_TO_SEA_TRAIL,
                     NEXT_WORLDWIDE_REGIONAL_MAPS,
                     NEXT_WORLDWIDE_ROUTE_WAVE, REGIONS, profile)


class NextWorldwideRouteWaveTest(unittest.TestCase):
    def test_release_contains_fourteen_maps(self):
        self.assertEqual(tuple(EDITIONS), NEXT_WORLDWIDE_ROUTE_WAVE)
        self.assertEqual(len(NEXT_WORLDWIDE_ROUTE_WAVE), 14)
        self.assertLessEqual(set(NEXT_WORLDWIDE_ROUTE_WAVE), set(REGIONS))

    def test_route_maps_have_locked_corridors_and_numbered_labels(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in ROUTE_EDITIONS:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 20, slug)
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5474, 5485)))
        for index, slug in enumerate(BENTON_MACKAYE_TRAIL, 1):
            self.assertIn(f'{index}/2', profile(slug)['label'])
        for index, slug in enumerate(MOUNTAINS_TO_SEA_TRAIL, 1):
            self.assertIn(f'{index}/6', profile(slug)['label'])

    def test_route_sets_have_main_pages_and_complete_downloads(self):
        for slug, members in (
                ('benton-mackaye-trail', BENTON_MACKAYE_TRAIL),
                ('mountains-to-sea-trail', MOUNTAINS_TO_SEA_TRAIL)):
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(item['kind'], 'Route set')
            self.assertEqual(tuple(item['members']), members)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})

    def test_regional_maps_are_not_route_corridors(self):
        families = []
        for slug in NEXT_WORLDWIDE_REGIONAL_MAPS:
            edition = profile(slug)
            self.assertFalse(edition.get('routeCorridor', False), slug)
            self.assertTrue(edition['coverageBoundary'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertFalse((ROOT / 'regions' / slug / 'trail-route.geojson').exists())
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5485, 5488)))

    def test_mountains_to_sea_excludes_alternatives_and_paddle_route(self):
        for slug in MOUNTAINS_TO_SEA_TRAIL:
            provenance = json.loads(
                (ROOT / 'regions' / slug / 'boundary-source.json').read_text())
            source = provenance['routeSources'][0]
            self.assertNotIn('Neuse River Paddle Route', source['selectedStatuses'])
            self.assertNotIn('Alternate Route', source['selectedStatuses'])
            self.assertTrue(all(segment.isdigit()
                                for segment in source['selectedSegments']))


if __name__ == '__main__':
    unittest.main()
