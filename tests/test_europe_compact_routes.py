import json
import unittest

from openbaremap import ROOT, digest
from explore_pages import TOPICS, topic_region_ids
from map_sets import sets_for_member
from regions import EUROPE_COMPACT_ROUTES, REGIONS, profile


class EuropeCompactRoutesTest(unittest.TestCase):
    def test_collection_contains_the_licence_cleared_route(self):
        self.assertEqual(EUROPE_COMPACT_ROUTES, ('mullerthal-trail',))
        self.assertLessEqual(set(EUROPE_COMPACT_ROUTES), set(REGIONS))

    def test_mullerthal_keeps_three_official_loops(self):
        directory = ROOT / 'regions/mullerthal-trail'
        route = json.loads((directory / 'trail-route.geojson').read_text())
        self.assertEqual(
            [feature['properties']['name'] for feature in route['features']],
            ['Route 1', 'Route 2', 'Route 3'],
        )
        provenance = json.loads((directory / 'boundary-source.json').read_text())
        self.assertEqual(provenance['routeSources'][0]['licence'], 'CC0 1.0')
        self.assertEqual(provenance['routeSHA256'], digest(directory / 'trail-route.geojson'))
        self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
        self.assertGreater(provenance['routeLengthKilometres'], 110)
        self.assertLess(provenance['routeLengthKilometres'], 116)
        self.assertEqual(len(provenance['includedSourceFeatures']), 3)
        self.assertTrue(all('Extra Tour' in name
                            for name in provenance['excludedSourceFeatures']))

    def test_map_profile_and_public_position_are_explicit(self):
        edition = profile('mullerthal-trail')
        identity = json.loads((ROOT / 'garmin/map-identities.json').read_text())[
            'mullerthal-trail']
        self.assertEqual(identity['familyId'], 5384)
        self.assertEqual(edition['garminFamilyId'], 5384)
        self.assertEqual(edition['country'], 'Luxembourg')
        self.assertTrue(edition['routeCorridor'])
        self.assertTrue(edition['permanentIce'])
        self.assertEqual(edition['routeBufferMetres'], 10_000)
        self.assertIn('mullerthal-trail', topic_region_ids(TOPICS['long-distance-walks']))
        for topic in ('caminos', 'islands', 'national-parks'):
            self.assertNotIn('mullerthal-trail', topic_region_ids(TOPICS[topic]))
        self.assertEqual(sets_for_member('mullerthal-trail'), ())


if __name__ == '__main__':
    unittest.main()
