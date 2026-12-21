import json
import unittest

from shapely.geometry import Point, shape

from catalogue_presentation import classification_for
from explore_pages import TOPICS, topic_region_ids
from openbaremap import ROOT
from prepare_regional_maps_second_six import EDITIONS
from regions import REGIONAL_MAPS_SECOND_SIX_NEW, REGIONS, profile


class RegionalMapsSecondSixTest(unittest.TestCase):
    def test_four_new_maps_complete_the_remaining_ranked_regions(self):
        self.assertEqual(tuple(EDITIONS), REGIONAL_MAPS_SECOND_SIX_NEW)
        self.assertEqual(len(REGIONAL_MAPS_SECOND_SIX_NEW), 4)
        self.assertIn('serra-dos-orgaos', REGIONS)
        self.assertIn('southwest-tasmania', REGIONS)
        self.assertLessEqual(set(REGIONAL_MAPS_SECOND_SIX_NEW), set(REGIONS))

    def test_every_map_is_a_national_park_not_a_route(self):
        parks = topic_region_ids(TOPICS['national-parks'])
        for slug in REGIONAL_MAPS_SECOND_SIX_NEW:
            edition = profile(slug)
            self.assertEqual(classification_for(slug), 'National park', slug)
            self.assertIn(slug, parks)
            self.assertTrue(edition['coverageBoundary'])
            self.assertFalse(edition.get('routeCorridor', False))
            self.assertFalse((ROOT / 'regions' / slug / 'trail-route.geojson').exists())

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [profile(slug)['garminFamilyId']
                    for slug in REGIONAL_MAPS_SECOND_SIX_NEW]
        self.assertEqual(families, list(range(5493, 5497)))
        for slug in REGIONAL_MAPS_SECOND_SIX_NEW:
            self.assertEqual(identities[slug]['familyId'], profile(slug)['garminFamilyId'])

    def test_mount_elgon_combines_both_national_park_objects(self):
        provenance = json.loads((ROOT / 'regions/mount-elgon/boundary-source.json').read_text())
        self.assertEqual(provenance['osmObjects'], [
            {'type': 'relation', 'id': 21872056},
            {'type': 'relation', 'id': 17518554},
        ])
        coverage = shape(json.loads(
            (ROOT / 'regions/mount-elgon/coverage.geojson').read_text()
        )['features'][0]['geometry'])
        self.assertTrue(coverage.covers(Point(34.543, 1.118)))
        self.assertTrue(coverage.covers(Point(34.746, 1.145)))

    def test_popocatepetl_is_not_published_as_a_route(self):
        slug = 'iztaccihuatl-popocatepetl'
        edition = profile(slug)
        self.assertIn('does not present an ascent', edition['coverage'])
        self.assertFalse((ROOT / 'regions' / slug / 'trail-route.geojson').exists())
        self.assertNotIn('routeOverlayId', edition)
        self.assertIn('glacier', edition['requiredPermanentIce'])


if __name__ == '__main__':
    unittest.main()
