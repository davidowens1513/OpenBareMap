import json
import unittest

from explore_pages import TOPICS, topic_region_ids
from map_sets import map_set, sets_for_member
from openbaremap import ROOT, digest
from prepare_next_route_programme import INTERNATIONAL, SKANE_ROOTS, UK_IRELAND
from regions import (NEXT_ROUTE_PROGRAMME, NEXT_ROUTE_PROGRAMME_UK_IRELAND,
                     REGIONS, SKANELEDEN, profile)


class NextRouteProgrammeTest(unittest.TestCase):
    def test_registry_is_exact_and_uses_consecutive_family_ids(self):
        expected = (*NEXT_ROUTE_PROGRAMME_UK_IRELAND, *SKANELEDEN, 'corfu-trail')
        self.assertEqual(NEXT_ROUTE_PROGRAMME, expected)
        self.assertEqual(len(expected), 18)
        self.assertLessEqual(set(expected), set(REGIONS))
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        for offset, region in enumerate(expected):
            self.assertEqual(identities[region]['familyId'], 5407 + offset)
            self.assertEqual(profile(region)['garminFamilyId'], 5407 + offset)

    def test_pinned_route_roots_are_exact(self):
        self.assertEqual(
            tuple(spec['roots'][0] for spec in UK_IRELAND.values()),
            (1756395, 3170152, 1754599, 1754624, 1756398,
             1330089, 2177435, 10520310, 2885025, 14358339),
        )
        self.assertEqual(SKANE_ROOTS,
                         (23828, 415700, 68019, 408995, 399333, 11583146, 18194568))
        self.assertEqual(INTERNATIONAL['corfu-trail']['root'], 1659988)
        self.assertNotEqual(INTERNATIONAL['corfu-trail']['root'], 13268789)

    def test_profiles_and_provenance_are_explicit(self):
        for region in NEXT_ROUTE_PROGRAMME:
            edition = profile(region)
            directory = ROOT / 'regions' / region
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'])
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertTrue(edition['permanentIce'])
            self.assertEqual(edition['requiredPermanentIce'], [])
            self.assertEqual(provenance['routeSHA256'], digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'], digest(directory / 'coverage.geojson'))
            self.assertGreater(provenance['routeLengthKilometres'], 20)

    def test_skaneleden_is_one_complete_seven_map_collection(self):
        route_set = map_set('skaneleden')
        self.assertEqual(route_set['members'], SKANELEDEN)
        self.assertEqual(route_set['kind'], 'Map collection')
        walks = topic_region_ids(TOPICS['long-distance-walks'])
        self.assertLessEqual(set(SKANELEDEN), walks)
        for member in SKANELEDEN:
            self.assertEqual(sets_for_member(member), (route_set,))

    def test_lowland_routes_do_not_require_summits_or_index_contours(self):
        flat = ('moray-coast-trail', 'dava-way',
                'forth-clyde-union-canal-towpath', 'grand-canal-way',
                'lough-derg-way', *SKANELEDEN)
        for region in flat:
            self.assertFalse(profile(region)['requireSummitFeatures'])
            self.assertFalse(profile(region).get('requireIndexContours', False))

    def test_garmin_validator_knows_every_edition(self):
        validator = (ROOT / 'garmin/CheckRegionalBackgrounds.java').read_text()
        self.assertIn('startsWith("skaneleden-")', validator)
        for region in (*NEXT_ROUTE_PROGRAMME_UK_IRELAND, 'corfu-trail'):
            self.assertIn(f'"{region}"', validator)


if __name__ == '__main__':
    unittest.main()
