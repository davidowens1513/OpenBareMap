import json
import unittest

from openbaremap import ROOT, digest
from explore_pages import TOPICS, topic_region_ids
from map_sets import sets_for_member
from prepare_uk_ireland_route_expansion import EDITIONS
from regions import UK_IRELAND_ROUTE_EXPANSION, REGIONS, profile


class UKIrelandRouteExpansionTest(unittest.TestCase):
    def test_collection_contains_ten_audited_editions(self):
        self.assertEqual(tuple(EDITIONS), UK_IRELAND_ROUTE_EXPANSION)
        self.assertEqual(len(UK_IRELAND_ROUTE_EXPANSION), 10)
        self.assertLessEqual(set(UK_IRELAND_ROUTE_EXPANSION), set(REGIONS))

    def test_every_map_has_audited_route_corridor(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in UK_IRELAND_ROUTE_EXPANSION:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 70, slug)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5374, 5384)))

    def test_relations_and_official_status_are_recorded(self):
        for slug, spec in EDITIONS.items():
            provenance = json.loads((ROOT / 'regions' / slug / 'boundary-source.json').read_text())
            self.assertEqual(provenance['routeSources'][0]['rootRelation'], spec['roots'][0])
            self.assertEqual(provenance['reference']['url'], spec['reference'])
            self.assertTrue(all(source['attribution'] == 'OpenStreetMap contributors, ODbL'
                                for source in provenance['routeSources']))
        south = json.loads((ROOT / 'regions/south-leinster-way/boundary-source.json').read_text())
        self.assertIn('closure between Carrick-on-Suir and Piltown', south['statusNote'])

    def test_topics_group_and_standalone_decisions(self):
        regions = set(UK_IRELAND_ROUTE_EXPANSION)
        self.assertLessEqual(regions, topic_region_ids(TOPICS['long-distance-walks']))
        for topic in ('caminos', 'islands', 'national-parks'):
            self.assertTrue(regions.isdisjoint(topic_region_ids(TOPICS[topic])))
        for slug in regions:
            self.assertEqual(sets_for_member(slug), (), slug)


if __name__ == '__main__':
    unittest.main()
