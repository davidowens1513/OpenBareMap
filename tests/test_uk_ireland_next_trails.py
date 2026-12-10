import json
import unittest

from openbaremap import ROOT, digest
from catalogue_presentation import COUNTRY_PRESENTATION
from explore_pages import TOPICS, topic_region_ids
from prepare_uk_ireland_next_trails import EDITIONS
from regions import UK_IRELAND_NEXT_TRAILS, REGIONS, profile


class UKIrelandNextTrailsTest(unittest.TestCase):
    def test_collection_contains_eight_requested_editions(self):
        self.assertEqual(tuple(EDITIONS), UK_IRELAND_NEXT_TRAILS)
        self.assertEqual(len(UK_IRELAND_NEXT_TRAILS), 8)
        self.assertLessEqual(set(UK_IRELAND_NEXT_TRAILS), set(REGIONS))

    def test_every_map_has_audited_route_corridor(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in UK_IRELAND_NEXT_TRAILS:
            edition = profile(slug)
            directory = ROOT / 'regions' / slug
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'], slug)
            self.assertTrue(edition['permanentIce'], slug)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertGreater(provenance['routeLengthKilometres'], 30, slug)
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'],
                             digest(directory / 'coverage.geojson'))
            self.assertEqual(identities[slug]['familyId'],
                             edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(families, list(range(5293, 5301)))

    def test_source_policies_are_explicit(self):
        famine = json.loads((ROOT / 'regions/national-famine-way/'
                             'boundary-source.json').read_text())
        self.assertEqual(famine['routeSources'][0]['attribution'], 'Sport Ireland')
        self.assertEqual(famine['routeSources'][0]['licence'], 'CC BY 4.0')
        for slug in set(UK_IRELAND_NEXT_TRAILS) - {'national-famine-way'}:
            sources = json.loads(
                (ROOT / 'regions' / slug / 'boundary-source.json').read_text()
            )['routeSources']
            self.assertTrue(all(
                row['attribution'] == 'OpenStreetMap contributors, ODbL'
                for row in sources), slug)

    def test_pennine_bridleway_is_explicitly_multi_use_and_complete(self):
        edition = profile('pennine-bridleway')
        provenance = json.loads((ROOT / 'regions/pennine-bridleway/'
                                 'boundary-source.json').read_text())
        self.assertIn('walkers, cyclists and horse riders', edition['coverage'])
        self.assertEqual(len(provenance['routeSources']), 3)
        self.assertGreater(provenance['routeLengthKilometres'], 330)

    def test_cross_border_st_cuthberts_sources_both_countries(self):
        edition = profile('st-cuthberts-way')
        self.assertEqual(edition['sourceSlugs'], ['england', 'scotland'])
        self.assertEqual(edition['country'], 'England & Scotland')

    def test_every_country_and_explore_entry_is_present(self):
        for spec in EDITIONS.values():
            self.assertIn(spec['country'], COUNTRY_PRESENTATION)
        self.assertLessEqual(
            set(UK_IRELAND_NEXT_TRAILS),
            topic_region_ids(TOPICS['long-distance-walks']),
        )


if __name__ == '__main__':
    unittest.main()
