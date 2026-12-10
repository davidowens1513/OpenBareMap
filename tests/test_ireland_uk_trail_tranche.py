import json
import unittest

from openbaremap import ROOT, digest
from prepare_ireland_uk_trail_tranche import EDITIONS
from catalogue_presentation import COUNTRY_PRESENTATION
from explore_pages import TOPICS, topic_region_ids
from regions import (IRELAND_UK_TRAIL_TRANCHE, REGIONS, WESTERN_WAY, profile)


class IrelandUKTrailTrancheTest(unittest.TestCase):
    def test_collection_contains_nine_priority_editions(self):
        self.assertEqual(tuple(EDITIONS), IRELAND_UK_TRAIL_TRANCHE)
        self.assertEqual(len(IRELAND_UK_TRAIL_TRANCHE), 9)
        self.assertEqual(WESTERN_WAY,
                         ('western-way-galway', 'western-way-mayo'))
        self.assertLessEqual(set(IRELAND_UK_TRAIL_TRANCHE), set(REGIONS))

    def test_every_map_has_audited_route_corridor(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in IRELAND_UK_TRAIL_TRANCHE:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 25, slug)
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'],
                             digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'],
                             edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5284, 5293)))

    def test_official_and_osm_route_sources_are_distinguished(self):
        official = {'burren-way', 'sheeps-head-way', 'western-way-mayo'}
        for slug in IRELAND_UK_TRAIL_TRANCHE:
            sources = json.loads(
                (ROOT / 'regions' / slug / 'boundary-source.json').read_text()
            )['routeSources']
            if slug in official:
                self.assertEqual(sources[0]['attribution'], 'Sport Ireland')
                self.assertEqual(sources[0]['licence'], 'CC BY 4.0')
            else:
                self.assertTrue(all(
                    row['attribution'] == 'OpenStreetMap contributors, ODbL'
                    for row in sources))

    def test_every_country_has_catalogue_presentation(self):
        for spec in EDITIONS.values():
            self.assertIn(spec['country'], COUNTRY_PRESENTATION)

    def test_every_trail_is_in_the_long_distance_walks_collection(self):
        self.assertLessEqual(
            set(IRELAND_UK_TRAIL_TRANCHE),
            topic_region_ids(TOPICS['long-distance-walks']),
        )


if __name__ == '__main__':
    unittest.main()
