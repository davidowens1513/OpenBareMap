import json
import unittest

from openbaremap import ROOT, digest
from explore_pages import TOPICS, topic_region_ids
from map_sets import MAP_SETS_BY_SLUG
from prepare_three_major_trails import EDITIONS
from regions import (ISRAEL_NATIONAL_TRAIL, REGIONS, THREE_MAJOR_TRAILS,
                     TOKAI_NATURE_TRAIL, VIA_ADRIATICA, profile)


class ThreeMajorTrailsTest(unittest.TestCase):
    def test_collection_contains_fourteen_editions(self):
        self.assertEqual(tuple(EDITIONS), THREE_MAJOR_TRAILS)
        self.assertEqual(tuple(map(len, (ISRAEL_NATIONAL_TRAIL, VIA_ADRIATICA,
                                         TOKAI_NATURE_TRAIL))), (4, 4, 6))
        self.assertLessEqual(set(THREE_MAJOR_TRAILS), set(REGIONS))

    def test_every_map_has_route_mountain_and_ice_audits(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in THREE_MAJOR_TRAILS:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertTrue(edition['requireSummitFeatures'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 100, slug)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'trail-route.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5353, 5367)))

    def test_tokai_official_branches_are_preserved(self):
        for slug in TOKAI_NATURE_TRAIL:
            source = json.loads((ROOT / 'regions' / slug / 'boundary-source.json').read_text())
            self.assertGreater(source['routeClassesKilometres']['trail'], 180)
            self.assertGreater(source['routeClassesKilometres']['alternate'], 0)
            overlay = json.loads((ROOT / 'regions' / slug / 'trail-route.geojson').read_text())
            self.assertEqual({feature['properties']['class'] for feature in overlay['features']},
                             {'trail', 'alternate'})

    def test_complete_route_sets_and_long_distance_allocation(self):
        sets = {'israel-national-trail': ISRAEL_NATIONAL_TRAIL,
                'via-adriatica': VIA_ADRIATICA,
                'tokai-nature-trail': TOKAI_NATURE_TRAIL}
        for slug, members in sets.items():
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(item['members'], members)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})
        self.assertLessEqual(set(THREE_MAJOR_TRAILS),
                             topic_region_ids(TOPICS['long-distance-walks']))


if __name__ == '__main__':
    unittest.main()
