import json
import unittest

from explore_pages import TOPICS, topic_region_ids
from map_sets import map_set, sets_for_member
from openbaremap import ROOT, digest
from prepare_next_route_wave import BALTIC, FAMILIES, STANDALONE
from regions import (BALTIC_COASTAL_TRAIL, BOHUSLEDEN, MAIN_SUDETES_TRAIL,
                     NEXT_ROUTE_WAVE, REGIONS, TORRES_DEL_PAINE_TREKS,
                     VIA_CZECHIA_NORTH, VIA_DINARICA_WHITE, profile)


class NextRouteWaveTest(unittest.TestCase):
    def test_registry_and_family_ids_are_exact(self):
        expected = (
            *BALTIC_COASTAL_TRAIL, *VIA_CZECHIA_NORTH, *MAIN_SUDETES_TRAIL,
            *BOHUSLEDEN, 'sormlandsleden', 'rothaarsteig',
            'camino-del-salvador', *VIA_DINARICA_WHITE,
            *TORRES_DEL_PAINE_TREKS,
        )
        self.assertEqual(NEXT_ROUTE_WAVE, expected)
        self.assertEqual(len(expected), 24)
        self.assertLessEqual(set(expected), set(REGIONS))
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        for offset, region in enumerate(expected):
            self.assertEqual(identities[region]['familyId'], 5425 + offset)
            self.assertEqual(profile(region)['garminFamilyId'], 5425 + offset)

    def test_pinned_relation_roots_are_exact(self):
        self.assertEqual(tuple(spec['root'] for spec in BALTIC),
                         (12635615, 9645842, 9645763))
        self.assertEqual(tuple(spec['root'] for spec in FAMILIES.values()),
                         (16828381, 951694, 280016, 7388026))
        self.assertEqual(tuple(spec['root'] for spec in STANDALONE),
                         (197845, 2018275, 2661682, 2203617, 7705906))

    def test_every_map_is_a_separate_ten_kilometre_corridor(self):
        for region in NEXT_ROUTE_WAVE:
            edition = profile(region)
            directory = ROOT / 'regions' / region
            provenance = json.loads((directory / 'boundary-source.json').read_text())
            self.assertTrue(edition['routeCorridor'])
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertTrue(edition['permanentIce'])
            self.assertEqual(provenance['routeSHA256'],
                             digest(directory / 'trail-route.geojson'))
            self.assertEqual(provenance['coverageSHA256'],
                             digest(directory / 'coverage.geojson'))
            self.assertGreater(provenance['routeLengthKilometres'], 25)

    def test_ordered_routes_have_main_pages_and_numbered_names(self):
        routes = {
            'baltic-coastal-hiking': BALTIC_COASTAL_TRAIL,
            'via-czechia-north': VIA_CZECHIA_NORTH,
            'main-sudetes-trail': MAIN_SUDETES_TRAIL,
            'bohusleden': BOHUSLEDEN,
            'via-dinarica-white-trail': VIA_DINARICA_WHITE,
        }
        for slug, members in routes.items():
            route_set = map_set(slug)
            self.assertEqual(route_set['kind'], 'Route set')
            self.assertEqual(route_set['members'], members)
            for index, member in enumerate(members, 1):
                self.assertIn(f'{index}/{len(members)}', profile(member)['label'])
                self.assertEqual(sets_for_member(member), (route_set,))

    def test_w_and_o_are_independent_maps_in_one_downloadable_collection(self):
        collection = map_set('torres-del-paine-treks')
        self.assertEqual(collection['kind'], 'Map collection')
        self.assertEqual(collection['members'], TORRES_DEL_PAINE_TREKS)
        for member in TORRES_DEL_PAINE_TREKS:
            self.assertNotRegex(profile(member)['label'], r'\d+/\d+')
            self.assertEqual(sets_for_member(member), (collection,))
        self.assertNotIn('patagonia-torres-del-paine', collection['members'])

    def test_explore_topics_include_routes(self):
        walks = topic_region_ids(TOPICS['long-distance-walks'])
        self.assertLessEqual(set(NEXT_ROUTE_WAVE), walks)
        caminos = topic_region_ids(TOPICS['caminos'])
        self.assertIn('camino-del-salvador', caminos)
        parks = topic_region_ids(TOPICS['national-parks'])
        self.assertLessEqual(set(TORRES_DEL_PAINE_TREKS), parks)

    def test_w_and_o_use_southern_utm(self):
        for member in TORRES_DEL_PAINE_TREKS:
            self.assertEqual(profile(member)['projectedCRS'], 'EPSG:32719')

    def test_camino_del_salvador_uses_real_geofabrik_regions(self):
        self.assertEqual(
            profile('camino-del-salvador')['sourceSlugs'],
            ['castilla-y-leon', 'asturias'],
        )


if __name__ == '__main__':
    unittest.main()
