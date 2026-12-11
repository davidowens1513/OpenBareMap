import json
import unittest

from openbaremap import ROOT, digest
from explore_pages import TOPICS, topic_region_ids
from map_sets import MAP_SETS_BY_SLUG
from prepare_famous_complex_nine import EDITIONS
from regions import CARIAN_TRAIL, FAMOUS_COMPLEX_NINE, REGIONS, ST_PAUL_TRAIL, profile


class FamousComplexNineTest(unittest.TestCase):
    def test_collection_contains_nine_editions(self):
        self.assertEqual(tuple(EDITIONS), FAMOUS_COMPLEX_NINE)
        self.assertEqual(len(FAMOUS_COMPLEX_NINE), 9)
        self.assertLessEqual(set(FAMOUS_COMPLEX_NINE), set(REGIONS))

    def test_route_mountain_and_ice_audits_are_mandatory(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in FAMOUS_COMPLEX_NINE:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertTrue(edition['requireSummitFeatures'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 20, slug)
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5330, 5339)))

    def test_e5_is_the_crossing_not_the_whole_european_route(self):
        source = json.loads((ROOT / 'regions/e5-alpine-crossing-oberstdorf-meran/'
                             'boundary-source.json').read_text())
        self.assertEqual(source['rootRelations'], [300393])
        self.assertEqual(source['sectionRelations'], [300392, 14073053, 934999])
        self.assertIsNotNone(source['geographicClip'])
        self.assertLess(source['routeLengthKilometres'], 300)

    def test_split_routes_have_complete_sets(self):
        for slug, members in {'st-paul-trail': ST_PAUL_TRAIL,
                              'carian-trail': CARIAN_TRAIL}.items():
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(item['members'], members)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})

    def test_all_maps_are_long_distance_walks(self):
        self.assertLessEqual(set(FAMOUS_COMPLEX_NINE),
                             topic_region_ids(TOPICS['long-distance-walks']))


if __name__ == '__main__':
    unittest.main()
