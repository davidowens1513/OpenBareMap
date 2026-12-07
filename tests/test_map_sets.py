import re
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from catalogue_presentation import website_countries
from map_sets import MAP_SETS, MAP_SETS_BY_SLUG, render_map_set_pages, render_set_page
from regions import REGIONS, has_route_overlay, profile, region_path, route_overlay_id


class MapSetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.countries = website_countries(
            ROOT / 'work/release-2.0.2/AppsByOnzy-Website/openbaremap/maps'
        )

    def test_every_set_has_unique_members_and_published_maps(self):
        self.assertEqual(len(MAP_SETS), len(MAP_SETS_BY_SLUG))
        for item in MAP_SETS:
            self.assertGreater(len(item['members']), 1, item['slug'])
            self.assertEqual(len(item['members']), len(set(item['members'])), item['slug'])
            self.assertLessEqual(set(item['members']), set(REGIONS), item['slug'])

    def test_national_park_collections_have_expected_sizes(self):
        self.assertEqual(len(MAP_SETS_BY_SLUG['uk-national-parks']['members']), 15)
        self.assertEqual(len(MAP_SETS_BY_SLUG['ireland-national-parks']['members']), 8)
        self.assertEqual(len(MAP_SETS_BY_SLUG['us-national-parks']['members']), 19)

    def test_transcaucasian_set_contains_only_implemented_sections(self):
        self.assertEqual(len(MAP_SETS_BY_SLUG['transcaucasian-trail']['members']), 12)

    def test_oceania_route_sets_have_expected_sizes(self):
        self.assertEqual(len(MAP_SETS_BY_SLUG['bibbulmun-track']['members']), 4)
        self.assertEqual(len(MAP_SETS_BY_SLUG['australian-alps-walking-track']['members']), 3)
        self.assertEqual(len(MAP_SETS_BY_SLUG['te-araroa']['members']), 11)

    def test_long_route_sets_have_dedicated_route_outlines(self):
        self.assertEqual(MAP_SETS_BY_SLUG['kungsleden']['kind'], 'Map collection')
        for item in MAP_SETS:
            if item['kind'] != 'Route set':
                continue
            for region in item['members']:
                metadata = profile(region)
                self.assertTrue(has_route_overlay(metadata), region)
                self.assertTrue(metadata.get('routeOverlayLabel'), region)
                overlay = region_path(region, route_overlay_id(metadata) + '.geojson')
                self.assertTrue(overlay.is_file(), region)

    def test_set_page_links_every_member_once(self):
        for item in MAP_SETS:
            page = render_set_page(item, self.countries)
            linked = re.findall(r'href="/maps/([a-z0-9-]+)/"', page)
            self.assertEqual(linked, list(item['members']), item['slug'])

    def test_every_set_has_all_three_complete_downloads(self):
        for item in MAP_SETS:
            page = render_set_page(item, self.countries)
            self.assertEqual(page.count('Download complete '), 3, item['slug'])
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})
            expected_path = f'/OpenBareMap/map-sets/{item["slug"]}/{item["packageVersion"]}/'
            self.assertTrue(
                all(expected_path in url for url in item['packages'].values()),
                item['slug'],
            )
            self.assertIn(f'OpenBareMap-{item["packageName"]}-Garmin.zip', page)
            self.assertIn('<summary>iOS and Android bundles for app developers</summary>', page)
            self.assertLess(page.index('Download complete Garmin set'), page.index('<details class="card developers">'))
            bundles = page[page.index('<details class="card developers">'):]
            self.assertIn('Download complete iOS set', bundles)
            self.assertIn('Download complete Android set', bundles)

    def test_renderer_writes_index_details_and_homepage_links(self):
        source = ROOT / 'work/release-2.0.2/AppsByOnzy-Website/openbaremap/index.html'
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary)
            (site / 'index.html').write_text(source.read_text())
            paths = render_map_set_pages(site, REGIONS, self.countries)
            self.assertEqual(len(paths), len(MAP_SETS) + 1)
            home = (site / 'index.html').read_text()
            self.assertIn('id="map-set-search-data" hidden', home)
            self.assertNotIn('id="map-set-links"', home)
            for item in MAP_SETS:
                self.assertIn(f'href="/sets/{item["slug"]}/"', home)


if __name__ == '__main__':
    unittest.main()
