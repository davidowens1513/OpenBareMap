import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from area_groups import area_groups
from map_sets import MAP_SETS_BY_SLUG
from openbaremap import digest
from prepare_next_gr_routes import EDITIONS
from regions import GR5, GR131, NEXT_GR_ROUTES, REGIONS, profile, region_path


class NextGRRoutesTest(unittest.TestCase):
    def test_collection_contains_six_routes_in_sixteen_maps(self):
        self.assertEqual(tuple(EDITIONS), NEXT_GR_ROUTES)
        self.assertEqual(len(NEXT_GR_ROUTES), 16)
        self.assertLessEqual(set(NEXT_GR_ROUTES), set(REGIONS))
        self.assertEqual((len(GR5), len(GR131)), (5, 7))

    def test_numbered_titles_follow_existing_set_format(self):
        for route, members in (('GR5', GR5), ('GR131', GR131)):
            total = len(members)
            for index, slug in enumerate(members, 1):
                label = profile(slug)['label']
                self.assertRegex(label, rf'^{route} {index}/{total} .+')
                self.assertNotRegex(label, rf'\[{index}/{total}\]')

    def test_sets_and_standalone_routes_are_registered_correctly(self):
        self.assertEqual(MAP_SETS_BY_SLUG['gr5']['members'], GR5)
        self.assertEqual(MAP_SETS_BY_SLUG['gr131']['members'], GR131)
        set_members = {member for item in MAP_SETS_BY_SLUG.values()
                       for member in item['members']}
        standalone = set(NEXT_GR_ROUTES) - set(GR5) - set(GR131)
        self.assertTrue(standalone.isdisjoint(set_members))

    def test_all_editions_are_formal_route_corridors(self):
        for region in NEXT_GR_ROUTES:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertEqual(edition['routeOverlayId'], 'trail-route')
            overlay = region_path(region, 'trail-route.geojson')
            self.assertTrue(overlay.is_file(), region)
            provenance = json.loads(region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 25, region)
            self.assertTrue(provenance['routeRelations'], region)
            self.assertTrue(provenance['routeSources'], region)
            self.assertEqual(provenance['routeSHA256'], digest(overlay))
            self.assertIn('No straight route connectors', provenance['note'])

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in NEXT_GR_ROUTES]
        self.assertEqual(families, list(range(5194, 5210)))
        self.assertEqual(len(families), len(set(families)))

    def test_geographical_groups_are_canonical(self):
        groups = {group['title']: set(group['regions']) for group in area_groups()}
        self.assertTrue(set(GR5) <= groups['European Alps'])
        self.assertTrue(({'gr130-la-palma', 'gr132-la-gomera'} | set(GR131))
                        <= groups['Atlantic Islands'])
        self.assertTrue({'gr141-serrania-de-ronda', 'gr93-sierras-de-la-rioja'}
                        <= groups['Western Europe'])

    def test_gr5_corridors_include_neighbouring_country_sources(self):
        self.assertIn('switzerland',
                      profile(GR5[0])['sourceSlugs'])
        for region in GR5[1:]:
            self.assertIn('nord-ovest', profile(region)['sourceSlugs'], region)


if __name__ == '__main__':
    unittest.main()
