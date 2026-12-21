import json
import unittest

from shapely.geometry import Point, shape

from catalogue_presentation import classification_for
from explore_pages import TOPICS, topic_region_ids
from openbaremap import ROOT
from prepare_regional_maps_first_six import EDITIONS
from regions import REGIONAL_MAPS_FIRST_SIX_NEW, REGIONS, profile


class RegionalMapsFirstSixTest(unittest.TestCase):
    def test_five_new_maps_complete_the_ranked_first_six(self):
        self.assertEqual(tuple(EDITIONS), REGIONAL_MAPS_FIRST_SIX_NEW)
        self.assertEqual(len(REGIONAL_MAPS_FIRST_SIX_NEW), 5)
        self.assertIn('el-cocuy-national-park', REGIONS)
        self.assertLessEqual(set(REGIONAL_MAPS_FIRST_SIX_NEW), set(REGIONS))

    def test_every_map_is_a_national_park_not_a_route(self):
        parks = topic_region_ids(TOPICS['national-parks'])
        for slug in REGIONAL_MAPS_FIRST_SIX_NEW:
            edition = profile(slug)
            self.assertEqual(classification_for(slug), 'National park', slug)
            self.assertIn(slug, parks)
            self.assertTrue(edition['coverageBoundary'])
            self.assertFalse(edition.get('routeCorridor', False))
            self.assertFalse((ROOT / 'regions' / slug / 'trail-route.geojson').exists())

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [profile(slug)['garminFamilyId']
                    for slug in REGIONAL_MAPS_FIRST_SIX_NEW]
        self.assertEqual(families, list(range(5488, 5493)))
        for slug in REGIONAL_MAPS_FIRST_SIX_NEW:
            self.assertEqual(identities[slug]['familyId'], profile(slug)['garminFamilyId'])

    def test_langtang_continuous_footprint_covers_helambu(self):
        slug = 'langtang-gosainkunda-helambu'
        provenance = json.loads((ROOT / 'regions' / slug / 'boundary-source.json').read_text())
        self.assertEqual(provenance['coverageMode'], 'convex-destinations')
        coverage = shape(json.loads(
            (ROOT / 'regions' / slug / 'coverage.geojson').read_text())['features'][0]['geometry'])
        self.assertTrue(coverage.covers(Point(85.421, 27.759)))

    def test_yushan_has_offline_cjk_glyph_ranges(self):
        fonts = ROOT / 'regions/yushan-national-park/fonts'
        self.assertTrue((fonts / 'japanese-glyphs.lock.json').is_file())
        self.assertTrue((fonts / 'Open Sans Regular/19968-20223.pbf').is_file())
        self.assertIn('玉山', profile('yushan-national-park')['labelGlyphs'])

    def test_required_glacier_policies_are_enabled(self):
        for slug in ('los-nevados-cocora', 'nahuel-huapi-bariloche',
                     'langtang-gosainkunda-helambu'):
            self.assertIn('glacier', profile(slug)['requiredPermanentIce'])
        self.assertIn('permanent_snow', profile(
            'langtang-gosainkunda-helambu')['requiredPermanentIce'])


if __name__ == '__main__':
    unittest.main()
