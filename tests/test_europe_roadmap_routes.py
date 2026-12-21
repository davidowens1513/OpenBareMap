import json
import unittest

from explore_pages import TOPICS, topic_region_ids
from map_sets import map_set, sets_for_member
from openbaremap import ROOT, digest
from regions import (BALTIC_FOREST_TRAIL, EUROPE_ROADMAP_ROUTES, HAERVEJEN,
                     KOM_EMINE, NATIONAL_BLUE_TRAIL, REGIONS, SNP_TRAIL, profile)


class EuropeRoadmapRoutesTest(unittest.TestCase):
    def test_registry_contains_five_complete_families(self):
        expected = (*NATIONAL_BLUE_TRAIL, *SNP_TRAIL, *KOM_EMINE,
                    *HAERVEJEN, *BALTIC_FOREST_TRAIL)
        self.assertEqual(EUROPE_ROADMAP_ROUTES, expected)
        self.assertEqual(len(expected), 22)
        self.assertLessEqual(set(expected), set(REGIONS))

    def test_profiles_and_provenance_are_explicit(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        for offset, region in enumerate(EUROPE_ROADMAP_ROUTES):
            edition = profile(region)
            directory = ROOT / 'regions' / region
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertEqual(identities[region]['familyId'], 5385 + offset)
            self.assertEqual(edition['garminFamilyId'], 5385 + offset)
            self.assertTrue(edition['routeCorridor'])
            self.assertTrue(edition['permanentIce'])
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            self.assertGreater(provenance['routeLengthKilometres'], 25)

    def test_each_family_has_a_route_set_and_explore_entry(self):
        walks = topic_region_ids(TOPICS['long-distance-walks'])
        for slug, members in (
                ('national-blue-trail', NATIONAL_BLUE_TRAIL),
                ('snp-trail', SNP_TRAIL), ('kom-emine', KOM_EMINE),
                ('haervejen', HAERVEJEN),
                ('baltic-forest-trail', BALTIC_FOREST_TRAIL)):
            self.assertEqual(map_set(slug)['members'], members)
            self.assertLessEqual(set(members), walks)
            for member in members:
                self.assertEqual(sets_for_member(member), (map_set(slug),))

    def test_flat_families_do_not_require_summits(self):
        for region in HAERVEJEN + BALTIC_FOREST_TRAIL:
            self.assertFalse(profile(region)['requireSummitFeatures'])
        for region in NATIONAL_BLUE_TRAIL + SNP_TRAIL + KOM_EMINE:
            self.assertTrue(profile(region)['requireSummitFeatures'])

    def test_garmin_background_validator_knows_every_edition(self):
        validator = (ROOT / 'garmin/CheckRegionalBackgrounds.java').read_text()
        for prefix in ('national-blue-trail-', 'snp-trail-', 'kom-emine-',
                       'haervejen-', 'baltic-forest-trail-'):
            self.assertIn(f'startsWith("{prefix}")', validator)


if __name__ == '__main__':
    unittest.main()
