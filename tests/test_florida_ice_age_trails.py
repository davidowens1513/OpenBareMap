import json
import unittest

from openbaremap import ROOT, digest
from explore_pages import TOPICS, topic_region_ids
from map_sets import MAP_SETS_BY_SLUG
from prepare_florida_ice_age_trails import EDITIONS
from regions import FLORIDA_ICE_AGE_TRAILS, FLORIDA_TRAIL, ICE_AGE_TRAIL, REGIONS, profile


class FloridaIceAgeTrailsTest(unittest.TestCase):
    def test_collection_contains_fourteen_editions(self):
        self.assertEqual(tuple(EDITIONS), FLORIDA_ICE_AGE_TRAILS)
        self.assertEqual(len(FLORIDA_TRAIL), 8)
        self.assertEqual(len(ICE_AGE_TRAIL), 6)
        self.assertLessEqual(set(FLORIDA_ICE_AGE_TRAILS), set(REGIONS))

    def test_every_map_has_locked_route_mountain_and_ice_audits(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in FLORIDA_ICE_AGE_TRAILS:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 20, slug)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'trail-route.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5339, 5353)))

    def test_connections_are_preserved_and_distinguished(self):
        for slug in ICE_AGE_TRAIL:
            source = json.loads((ROOT / 'regions' / slug / 'boundary-source.json').read_text())
            self.assertGreater(source['routeClassesKilometres']['trail'], 0)
            self.assertGreater(source['routeClassesKilometres']['connection'], 0)
            overlay = json.loads((ROOT / 'regions' / slug / 'trail-route.geojson').read_text())
            self.assertEqual({feature['properties']['class'] for feature in overlay['features']},
                             {'trail', 'connection'})
            self.assertTrue(profile(slug)['routeConnectionStyle'])

    def test_complete_route_sets_and_long_distance_allocation(self):
        for slug, members in {'florida-trail': FLORIDA_TRAIL,
                              'ice-age-trail': ICE_AGE_TRAIL}.items():
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(item['members'], members)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})
        self.assertLessEqual(set(FLORIDA_ICE_AGE_TRAILS),
                             topic_region_ids(TOPICS['long-distance-walks']))


if __name__ == '__main__':
    unittest.main()
