import json
import unittest

from openbaremap import ROOT, digest
from catalogue_presentation import COUNTRY_PRESENTATION
from explore_pages import TOPICS, topic_region_ids
from map_sets import MAP_SETS_BY_SLUG
from prepare_worldwide_trails_7_14 import EDITIONS
from regions import (FULL_JORDAN_TRAIL, LONG_TRAIL, PEKOE_TRAIL, REGIONS,
                     WORLDWIDE_TRAILS_7_14, profile)


class WorldwideTrailsSevenToFourteenTest(unittest.TestCase):
    def test_collection_contains_nine_new_editions(self):
        self.assertEqual(tuple(EDITIONS), WORLDWIDE_TRAILS_7_14)
        self.assertEqual(len(WORLDWIDE_TRAILS_7_14), 9)
        self.assertLessEqual(set(WORLDWIDE_TRAILS_7_14), set(REGIONS))

    def test_every_map_has_locked_route_mountain_and_ice_policies(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in WORLDWIDE_TRAILS_7_14:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertTrue(edition['requireSummitFeatures'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 50, slug)
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'],
                             digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'],
                             edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5321, 5330)))
        self.assertEqual(profile('tour-monte-rosa')['requiredPermanentIce'],
                         ['glacier', 'permanent_snow'])
        self.assertTrue(profile(FULL_JORDAN_TRAIL[1])['permanentIce'])
        self.assertEqual(profile(FULL_JORDAN_TRAIL[1])['requiredPermanentIce'], [])

    def test_role_filters_and_direct_stage_resolution_are_explicit(self):
        great_north = json.loads(
            (ROOT / 'regions/great-north-walk/boundary-source.json').read_text())
        self.assertEqual(great_north['relationRoles'], ['', 'forward'])
        monte_rosa = json.loads(
            (ROOT / 'regions/tour-monte-rosa/boundary-source.json').read_text())
        self.assertEqual(monte_rosa['relationRoles'], [''])
        for slug in PEKOE_TRAIL:
            provenance = json.loads(
                (ROOT / 'regions' / slug / 'boundary-source.json').read_text())
            self.assertTrue(provenance['directWayMembersOnly'])
            self.assertEqual(len(provenance['rootRelations']), 11)
        pekoe_two = json.loads(
            (ROOT / 'regions' / PEKOE_TRAIL[1] / 'boundary-source.json').read_text())
        self.assertIn(19415123, pekoe_two['rootRelations'])
        self.assertNotIn('19413306', pekoe_two['routeRelations'])

    def test_split_routes_have_complete_download_sets(self):
        expected = {
            'long-trail': LONG_TRAIL,
            'jordan-trail': FULL_JORDAN_TRAIL,
            'pekoe-trail': PEKOE_TRAIL,
        }
        for slug, members in expected.items():
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(item['members'], members)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})

    def test_every_country_and_long_distance_entry_is_present(self):
        for spec in EDITIONS.values():
            self.assertIn(spec['country'], COUNTRY_PRESENTATION)
        long_distance = topic_region_ids(TOPICS['long-distance-walks'])
        self.assertLessEqual(set(WORLDWIDE_TRAILS_7_14), long_distance)
        self.assertIn('jordan-trail-dana-petra-wadi-rum', long_distance)
        self.assertIn('east-coast-trail-newfoundland', long_distance)
        self.assertIn('trans-bhutan-trail-1-haa-yotong-la', long_distance)


if __name__ == '__main__':
    unittest.main()
