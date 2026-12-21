import re
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from explore_pages import (SUBSTANTIAL_NATIONAL_PARK_ROUTES, TOPICS,
                           render_explore_pages, render_topic, topic_region_ids)
from catalogue_presentation import website_countries
from national_park_routes import ROUTE_NATIONAL_PARKS
from regions import (EUROPE_COMPACT_ROUTES, IRELAND_UK_TRAIL_TRANCHE, UK_IRELAND_NEXT_TRAILS,
                     UK_IRELAND_ROUTE_EXPANSION, REGIONS, WESTERN_WAY,
                     has_route_overlay, profile, region_path, route_overlay_id)


class ExplorePagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.countries = website_countries(
            ROOT / 'work/release-2.0.2/AppsByOnzy-Website/openbaremap/maps'
        )

    def test_every_topic_link_targets_a_published_map(self):
        published = set(REGIONS)
        for topic in TOPICS.values():
            self.assertLessEqual(topic_region_ids(topic), published)

    def test_multi_map_walks_are_described_once(self):
        caminos = render_topic('caminos', set(REGIONS), self.countries)
        self.assertEqual(caminos.count('<h3>Vía de la Plata</h3>'), 1)
        self.assertEqual(caminos.count('<h3>Camino Mozárabe</h3>'), 1)
        self.assertEqual(caminos.count('<h3>Via Francigena</h3>'), 1)
        self.assertIn('href="/sets/via-de-la-plata/"', caminos)
        self.assertIn('href="/sets/camino-mozarabe/"', caminos)
        self.assertIn('href="/sets/via-francigena/"', caminos)
        self.assertNotIn('href="/maps/via-de-la-plata-', caminos)
        self.assertNotIn('href="/maps/camino-mozarabe-', caminos)
        self.assertNotIn('href="/maps/via-francigena-', caminos)
        for region in ('via-podiensis', 'via-tolosana-camino-aragones',
                       'via-di-francesco', 'camino-ignaciano', 'fatima-ways'):
            self.assertIn(f'href="/maps/{region}/"', caminos)
        self.assertIn('href="/maps/rota-vicentina/"', caminos)
        for region in ('kumano-kodo', 'st-cuthberts-way',
                       'national-famine-way', 'gr131-7-el-hierro'):
            self.assertIn(f'href="/maps/{region}/"', caminos)
        for slug in ('st-olav-ways', 'st-paul-trail'):
            self.assertIn(f'href="/sets/{slug}/"', caminos)

        walks = render_topic('long-distance-walks', set(REGIONS), self.countries)
        self.assertEqual(walks.count('<h3>Appalachian Trail</h3>'), 1)
        self.assertEqual(walks.count('<h3>Pacific Crest Trail</h3>'), 1)
        self.assertEqual(walks.count('<h3>Sentiero Italia</h3>'), 1)
        self.assertIn('<h3>Via Francigena</h3>', walks)
        self.assertIn('href="/sets/appalachian-trail/"', walks)
        self.assertIn('href="/sets/pacific-crest-trail/"', walks)
        self.assertIn('View all 21 maps in this set', walks)
        self.assertNotIn('href="/maps/appalachian-trail-', walks)
        self.assertNotIn('href="/maps/pacific-crest-trail-', walks)
        self.assertIn('href="/sets/via-francigena/"', walks)
        self.assertIn('href="/maps/rota-vicentina/"', walks)
        self.assertIn('href="/maps/camino-de-costa-rica/"', walks)
        self.assertIn('href="/maps/shikoku-henro/"', walks)
        self.assertEqual(walks.count('<h3>Western Way</h3>'), 1)
        self.assertIn('href="/sets/western-way/"', walks)
        for region in IRELAND_UK_TRAIL_TRANCHE:
            if region not in WESTERN_WAY:
                self.assertIn(f'href="/maps/{region}/"', walks)

    def test_long_distance_walks_have_dedicated_route_outlines(self):
        topic = TOPICS['long-distance-walks']
        entries = [entry for _heading, group in topic['groups'] for entry in group]
        self.assertEqual(len(entries), 182)
        self.assertEqual(sum(len(entry['regions']) for entry in entries), 427)
        self.assertLessEqual(set(UK_IRELAND_NEXT_TRAILS),
                             topic_region_ids(topic))
        self.assertLessEqual(set(UK_IRELAND_ROUTE_EXPANSION),
                             topic_region_ids(topic))
        self.assertLessEqual(set(EUROPE_COMPACT_ROUTES),
                             topic_region_ids(topic))
        legacy_camino_overlays = {'camino-frances', 'kumano-kodo'}
        for entry in entries:
            for region in entry['regions']:
                metadata = profile(region)
                if region in legacy_camino_overlays:
                    continue
                self.assertTrue(has_route_overlay(metadata), region)
                self.assertTrue(metadata.get('routeOverlayLabel'), region)
                overlay = region_path(region, route_overlay_id(metadata) + '.geojson')
                self.assertTrue(overlay.is_file(), region)

    def test_map_sets_are_not_split_across_explore_cards(self):
        for route, topic in TOPICS.items():
            slugs = [
                entry['set']
                for _heading, group in topic['groups']
                for entry in group if entry.get('set')
            ]
            self.assertEqual(len(slugs), len(set(slugs)), route)

    def test_islands_contains_only_curated_atlantic_and_mediterranean_maps(self):
        islands = render_topic('islands', set(REGIONS), self.countries)
        excluded = {
            'ireland', 'scotland', 'greenland-arctic-circle-trail',
            'iceland-southern-highlands', 'hornstrandir',
            'east-iceland-viknaslodir', 'trollaskagi',
            'reunion', 'vancouver-island-west-coast-trail', 'us-isle-royale',
            'cradle-mountain-overland-track', 'tasman-peninsula-three-capes',
            'rakiura-stewart-island',
        }
        for region in excluded:
            self.assertNotIn(f'href="/maps/{region}/"', islands)
        self.assertNotIn('Islands further afield', islands)
        for region in ('gr20', 'gr221-ruta-pedra-en-sec',
                       'gr223-cami-de-cavalls', 'gr130-la-palma',
                       'gr132-la-gomera'):
            self.assertIn(f'href="/maps/{region}/"', islands)
        self.assertIn('href="/sets/gr131/"', islands)
        self.assertNotIn('href="/maps/gr131-', islands)
        linked = set(re.findall(r'href="/maps/([a-z0-9-]+)/"', islands))
        self.assertEqual(len(linked), 29)

    def test_every_camino_route_is_also_a_long_distance_walk(self):
        caminos = topic_region_ids(TOPICS['caminos'])
        walks = topic_region_ids(TOPICS['long-distance-walks'])
        self.assertIn('camino-del-mayab', caminos)
        self.assertLessEqual(caminos, walks)

    def test_non_route_national_park_maps_are_in_the_park_collection(self):
        parks = topic_region_ids(TOPICS['national-parks'])
        for region in REGIONS:
            metadata = profile(region)
            description = (metadata.get('label', '') + ' '
                           + metadata.get('coverage', '')).lower()
            if ('national park' in description
                    and not metadata.get('routeCorridor')):
                self.assertIn(region, parks, region)

    def test_national_parks_are_grouped_as_a_curated_worldwide_collection(self):
        parks = render_topic('national-parks', set(REGIONS), self.countries)
        for region in ('gros-morne', 'sierra-nevada',
                       'patagonia-torres-del-paine', 'mount-kenya', 'tongariro'):
            self.assertIn(f'href="/maps/{region}/"', parks)
        for slug in ('uk-national-parks', 'ireland-national-parks',
                     'us-national-parks', 'wales-coast-path', 'pennine-way',
                     'appalachian-trail', 'pacific-crest-trail',
                     'continental-divide-trail', 'pacific-northwest-trail',
                     'great-divide-trail', 'gr5', 'sentiero-italia',
                     'nordkalottleden', 'via-alpina-red-trail',
                     'alpe-adria-trail', 'via-adriatica', 'gr131',
                     'skaneleden',
                     'bibbulmun-track', 'australian-alps-walking-track',
                     'te-araroa', 'heysen-trail'):
            self.assertIn(f'href="/sets/{slug}/"', parks)
        self.assertIn('View all 19 maps in this set', parks)
        self.assertNotIn('href="/maps/mount-rainier/"', parks)
        self.assertNotIn('href="/maps/lake-waikaremoana-track/"', parks)
        for region in ('west-highland-way', 'wicklow-way',
                       'coast-to-coast-path', 'gr10-gr11-pyrenees',
                       'gr50-peneda-geres', 'gr52-traversee-du-mercantour',
                       'gr54-oisans-ecrins', 'camino-lebaniego-vadiniense',
                       'john-muir-trail', 'otter-trail', 'great-ocean-walk',
                       'cape-to-cape-track', 'great-north-walk',
                       'tongariro-northern-circuit', 'hump-ridge-track'):
            self.assertIn(f'href="/maps/{region}/"', parks)
        for region in ('south-west-coast-path', 'kerry-way',
                       'offas-dyke-path-1-chepstow-knighton',
                       'gr240-sulayr', 'arizona-trail-1-mexico-border-oracle',
                       'bruce-trail-1-niagara-toronto',
                       'tokai-nature-trail-1-minoo-nabari',
                       'st-paul-trail-1-antalya-sutculer',
                       'pekoe-trail-1-hantana-udaweriya'):
            self.assertNotIn(f'href="/maps/{region}/"', parks)
        linked = set(re.findall(r'href="/maps/([a-z0-9-]+)/"', parks))
        self.assertEqual(len(linked), 93)

    def test_national_park_route_cards_name_the_parks_the_route_crosses(self):
        entries = {
            entry.get('set') or entry['regions'][0]: entry
            for entry in SUBSTANTIAL_NATIONAL_PARK_ROUTES
        }
        self.assertEqual(set(entries), set(ROUTE_NATIONAL_PARKS) - {
            'abel-tasman-coast-track', 'paparoa-track',
            'rakiura-stewart-island',
        })
        for route, entry in entries.items():
            description = entry['description']
            for park in ROUTE_NATIONAL_PARKS[route]:
                self.assertIn(park, description, route)

        parks_page = render_topic('national-parks', set(REGIONS), self.countries)
        for route in ('abel-tasman-coast-track', 'paparoa-track',
                      'rakiura-stewart-island'):
            for park in ROUTE_NATIONAL_PARKS[route]:
                self.assertIn(park, parks_page, route)

    def test_renderer_writes_every_topic_page_with_valid_map_links(self):
        with tempfile.TemporaryDirectory() as temporary:
            paths = render_explore_pages(Path(temporary), REGIONS, self.countries)
            self.assertEqual(len(paths), 4)
            for path in paths:
                page = path.read_text()
                self.assertIn('<main class="wrap explore-page"', page)
                linked = set(re.findall(r'href="/maps/([a-z0-9-]+)/"', page))
                self.assertTrue(linked)
                self.assertLessEqual(linked, set(REGIONS))

    def test_every_explore_card_shows_flags_and_country(self):
        for route in TOPICS:
            page = render_topic(route, set(REGIONS), self.countries)
            cards = re.findall(r'<article class="explore-card">(.*?)</article>', page, re.S)
            self.assertTrue(cards, route)
            for card in cards:
                self.assertEqual(card.count('class="explore-country"'), 1, route)
                self.assertEqual(card.count('class="country-flags"'), 1, route)


if __name__ == '__main__':
    unittest.main()
