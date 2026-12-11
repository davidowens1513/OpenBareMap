import json
import unittest

from openbaremap import ROOT, digest
from catalogue_presentation import COUNTRY_PRESENTATION
from explore_pages import TOPICS, topic_region_ids
from map_sets import MAP_SETS_BY_SLUG
from prepare_worldwide_famous_trails import EDITIONS
from regions import WORLDWIDE_FAMOUS_TRAILS, REGIONS, profile


class WorldwideFamousTrailsTest(unittest.TestCase):
    def test_collection_contains_twenty_editions_for_eight_trails(self):
        self.assertEqual(tuple(EDITIONS), WORLDWIDE_FAMOUS_TRAILS)
        self.assertEqual(len(WORLDWIDE_FAMOUS_TRAILS), 20)
        self.assertLessEqual(set(WORLDWIDE_FAMOUS_TRAILS), set(REGIONS))

    def test_every_map_has_locked_route_and_mountain_policies(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in WORLDWIDE_FAMOUS_TRAILS:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertTrue(edition['requireSummitFeatures'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 100, slug)
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'],
                             digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'],
                             edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5301, 5321)))

    def test_formal_alternatives_and_bruce_main_route_are_explicit(self):
        colorado = json.loads((ROOT / 'regions/colorado-trail-2-collegiate-routes/'
                               'boundary-source.json').read_text())
        self.assertEqual(colorado['sectionRelations'], [3823497, 19467582])
        nord = json.loads((ROOT / 'regions/nordkalottleden-3-pauro-sulitjelma-kvikkjokk/'
                           'boundary-source.json').read_text())
        self.assertIn(19059738, nord['sectionRelations'])
        bruce_relations = {
            relation
            for slug in WORLDWIDE_FAMOUS_TRAILS if slug.startswith('bruce-trail-')
            for relation in json.loads(
                (ROOT / 'regions' / slug / 'boundary-source.json').read_text()
            )['sectionRelations']
        }
        self.assertEqual(len(bruce_relations), 9)
        self.assertFalse(bruce_relations & {
            9670078, 9673129, 9675935, 9679384, 9681846, 9689485, 9692184})

    def test_split_routes_have_complete_download_sets(self):
        expected = {
            'colorado-trail': 3, 'great-divide-trail': 4, 'bruce-trail': 3,
            'nordkalottleden': 3, 'alpe-adria-trail': 3,
            'trans-bhutan-trail': 2,
        }
        for slug, count in expected.items():
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(len(item['members']), count)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})

    def test_every_country_and_long_distance_entry_is_present(self):
        for spec in EDITIONS.values():
            self.assertIn(spec['country'], COUNTRY_PRESENTATION)
        self.assertLessEqual(
            set(WORLDWIDE_FAMOUS_TRAILS),
            topic_region_ids(TOPICS['long-distance-walks']),
        )


if __name__ == '__main__':
    unittest.main()
