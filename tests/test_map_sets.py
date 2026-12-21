import re
import sys
import tempfile
import unittest
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from catalogue_presentation import website_countries
from map_sets import (MAP_SETS, MAP_SETS_BY_SLUG, member_set_links,
                      package_size_label, render_map_set_pages, render_set_page)
from national_park_routes import (ROUTE_NATIONAL_PARKS, SECTION_NATIONAL_PARKS,
                                  with_national_parks)
from regions import REGIONS, has_route_overlay, profile, region_path, route_overlay_id
from route_narratives import route_section_card_narrative
from stage_mediterranean_islands_batch import add_rows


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

    def test_readme_rows_replace_renamed_region_by_stable_identifier(self):
        header = '| Region | iOS Bundle | Android Bundle | Garmin |'
        text = (
            header + '\n'
            '| --- | --- | --- | --- |\n'
            '| Old display name | [Download](https://downloads.appsbyonzy.dev/'
            'OpenBareMap/example-region/2.0.0/app-bundles-v1/ios/old.zip) | A | G |\n\n'
        )
        replacement = (
            '| New display name | [Download](https://downloads.appsbyonzy.dev/'
            'OpenBareMap/example-region/2.0.0/app-bundles-v1-r2/ios/new.zip) | A | G |'
        )
        updated = add_rows(text, header, [replacement], ('/OpenBareMap/example-region/',))
        self.assertNotIn('Old display name', updated)
        self.assertEqual(updated.count('New display name'), 1)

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

    def test_route_stage_names_sort_in_set_order(self):
        for item in MAP_SETS:
            if item['kind'] != 'Route set':
                continue
            total = len(item['members'])
            for index, region in enumerate(item['members'], 1):
                label = profile(region)['label']
                self.assertTrue(
                    label.startswith(f'{item["title"]} {index}/{total}'),
                    f'{region}: {label}',
                )
                self.assertNotRegex(label, rf'\[{index}/{total}\]')

    def test_new_zealand_great_walks_are_independent_names(self):
        item = MAP_SETS_BY_SLUG['new-zealand-great-walks']
        total = len(item['members'])
        for index, region in enumerate(item['members'], 1):
            self.assertNotIn(f'{index}/{total}', profile(region)['label'])

    def test_disconnected_or_networked_routes_are_collections(self):
        for slug in ('transcaucasian-trail', 'gr131', 'carian-trail', 'skaneleden'):
            with self.subTest(slug=slug):
                self.assertEqual(MAP_SETS_BY_SLUG[slug]['kind'], 'Map collection')

    def test_st_olav_numbering_is_per_route_not_per_collection(self):
        item = MAP_SETS_BY_SLUG['st-olav-ways']
        self.assertEqual(item['kind'], 'Map collection')
        labels = [profile(region)['label'] for region in item['members']]
        self.assertEqual(
            [label.split(' ', 2)[:2] for label in labels[:3]],
            [['Gudbrandsdalsleden', '1/3'], ['Gudbrandsdalsleden', '2/3'],
             ['Gudbrandsdalsleden', '3/3']],
        )
        self.assertTrue(labels[3].startswith('St. Olavsleden 1/3 '))
        self.assertTrue(labels[4].startswith('St. Olavsleden 2/3 '))
        self.assertTrue(labels[5].startswith('St. Olavsleden 3/3 '))
        self.assertEqual(labels[6], 'Borgleden Vassbotten–Oslo')
        self.assertEqual(labels[7], 'Tunsbergleden Larvik–Oslo')
        self.assertTrue(labels[8].startswith('Østerdalsleden 1/2 '))
        self.assertTrue(labels[9].startswith('Østerdalsleden 2/2 '))
        self.assertFalse(any('/13' in label for label in labels))

    def test_set_page_links_every_member_once(self):
        for item in MAP_SETS:
            page = render_set_page(item, self.countries)
            linked = re.findall(r'href="/maps/([a-z0-9-]+)/"', page)
            self.assertEqual(linked, list(item['members']), item['slug'])

    def test_numbered_route_cards_name_only_the_parks_in_that_section(self):
        owner = {
            region: item['slug']
            for item in MAP_SETS
            if item['slug'] in ROUTE_NATIONAL_PARKS
            for region in item['members']
        }
        self.assertEqual(set(SECTION_NATIONAL_PARKS), {
            region for region in owner if region in SECTION_NATIONAL_PARKS
        })
        for region, parks in SECTION_NATIONAL_PARKS.items():
            self.assertLessEqual(set(parks), set(ROUTE_NATIONAL_PARKS[owner[region]]), region)

        for slug in set(owner.values()):
            page = render_set_page(MAP_SETS_BY_SLUG[slug], self.countries)
            cards = re.findall(r'<li class="card">.*?</li>', page, re.S)
            self.assertEqual(len(cards), len(MAP_SETS_BY_SLUG[slug]['members']))
            for region, card in zip(MAP_SETS_BY_SLUG[slug]['members'], cards):
                self.assertIn(f'href="/maps/{region}/"', card)
                item = MAP_SETS_BY_SLUG[slug]
                narrative = (
                    route_section_card_narrative(region, family=slug, route_title=item['title'])
                    if item['kind'] == 'Route set' else
                    with_national_parks(profile(region)['coverage'],
                                        SECTION_NATIONAL_PARKS.get(region, ()), section=True)
                )
                self.assertIn(
                    f'<p>{escape(narrative)}</p>',
                    card,
                )
                expected = SECTION_NATIONAL_PARKS.get(region, ())
                self.assertEqual('This section passes through' in card, bool(expected), region)
                for park in expected:
                    self.assertIn(escape(park), card, region)
                for park in set(ROUTE_NATIONAL_PARKS[slug]) - set(expected):
                    self.assertNotIn(escape(park), card, region)

    def test_every_member_page_links_back_to_every_parent_set(self):
        for item in MAP_SETS:
            for region in item['members']:
                links = member_set_links(region)
                self.assertIn(f'href="/sets/{item["slug"]}/"', links)
                self.assertIn('>Main page</a>', links)

    def test_route_members_link_to_start_previous_next_and_end(self):
        item = MAP_SETS_BY_SLUG['appalachian-trail']
        members = item['members']

        first = member_set_links(members[0])
        self.assertIn('<span class="map-set-current" aria-current="page">Start</span>', first)
        self.assertIn('<span class="map-set-disabled" aria-disabled="true">Previous</span>', first)
        self.assertIn(f'<a href="/maps/{members[1]}/">Next</a>', first)
        self.assertIn(f'<a href="/maps/{members[-1]}/">End</a>', first)

        middle = member_set_links(members[3])
        self.assertIn(f'<a href="/maps/{members[0]}/">Start</a>', middle)
        self.assertIn(f'<a href="/maps/{members[2]}/">Previous</a>', middle)
        self.assertIn(f'<a href="/maps/{members[4]}/">Next</a>', middle)
        self.assertIn(f'<a href="/maps/{members[-1]}/">End</a>', middle)

        last = member_set_links(members[-1])
        self.assertIn(f'<a href="/maps/{members[-2]}/">Previous</a>', last)
        self.assertIn('<span class="map-set-disabled" aria-disabled="true">Next</span>', last)
        self.assertIn('<span class="map-set-current" aria-current="page">End</span>', last)

    def test_unordered_collections_keep_main_page_link_only(self):
        item = MAP_SETS_BY_SLUG['uk-national-parks']
        links = member_set_links(item['members'][0])
        self.assertIn(f'href="/sets/{item["slug"]}/"', links)
        self.assertNotIn('route navigation', links)
        self.assertNotIn('>Previous</a>', links)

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
            self.assertIn('Download the complete map set', page)
            for platform in ('Garmin', 'iOS', 'Android'):
                self.assertIn(
                    f'Download complete {platform} map set</a> · {package_size_label(item, platform)}',
                    page,
                )
            self.assertIn('<summary>iOS and Android bundles for app developers</summary>', page)
            self.assertLess(page.index('Download complete Garmin map set'), page.index('map-set-developer-bundles'))
            bundles = page[page.index('map-set-developer-bundles'):]
            self.assertIn('Download complete iOS map set', bundles)
            self.assertIn('Download complete Android map set', bundles)

    def test_route_pages_offer_combined_gpx_when_every_member_has_geometry(self):
        record = {
            'title': 'Appalachian Trail', 'lengthKm': 3524.4,
            'asset': {'url': 'https://downloads.example/Appalachian-Trail.gpx', 'bytes': 1_600_000},
        }
        page = render_set_page(MAP_SETS_BY_SLUG['appalachian-trail'], self.countries, record)
        self.assertIn('Total route length is 3,524 km.', page)
        self.assertIn('<h2>GPX Files</h2>', page)
        self.assertIn('Download combined bare .gpx file for Appalachian Trail</a> · 1.6 MB', page)
        self.assertIn('Complete route.', page)
        self.assertLess(page.index('Total route length is '), page.index('Download the complete map set'))
        self.assertLess(page.index('Download the complete map set'), page.index('<h2>GPX Files</h2>'))
        self.assertLess(page.index('<h2>GPX Files</h2>'), page.index('map-set-developer-bundles'))
        collection = render_set_page(MAP_SETS_BY_SLUG['kungsleden'], self.countries)
        self.assertNotIn('GPX Files', collection)
        self.assertLess(collection.index('Download the complete map set'),
                        collection.index('map-set-developer-bundles'))

        route_collection = render_set_page(
            MAP_SETS_BY_SLUG['new-zealand-great-walks'], self.countries,
            {**record, 'title': 'New Zealand Great Walks'},
        )
        self.assertIn('<h2>GPX Files</h2>', route_collection)
        self.assertIn('Combined route collection.', route_collection)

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

    def test_published_website_has_a_main_page_for_every_set(self):
        source = ROOT / 'work/release-2.0.2/AppsByOnzy-Website/openbaremap/index.html'
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary)
            (site / 'index.html').write_text(source.read_text())
            render_map_set_pages(site, REGIONS, self.countries)
            sets = site / 'sets'
            self.assertTrue((sets / 'index.html').is_file())
            for item in MAP_SETS:
                page = sets / item['slug'] / 'index.html'
                self.assertTrue(page.is_file(), item['slug'])
                self.assertIn(f'<h1>{escape(item["title"])}</h1>', page.read_text())


if __name__ == '__main__':
    unittest.main()
