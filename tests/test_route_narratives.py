import sys
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from map_sets import MAP_SETS, sets_for_member
from national_park_routes import ROUTE_NATIONAL_PARKS, SECTION_NATIONAL_PARKS
from route_gpx import ROUTE_REGIONS
from route_narratives import (SECTION_CONTEXTS, SECTION_DETAILS, SECTION_NOTES,
                              route_link, route_narrative,
                              route_section_card_narrative,
                              route_set_narrative, word_count)


class RouteNarrativeTests(unittest.TestCase):
    def test_every_route_has_substantial_copy_and_a_route_link(self):
        for region in ROUTE_REGIONS:
            with self.subTest(region=region):
                memberships = sets_for_member(region)
                family = memberships[0]['slug'] if memberships else None
                section = any(item['kind'] == 'Route set' and len(item['members']) > 1
                              for item in memberships)
                copy = route_narrative(region, family=family, section=section)
                # Strong route-specific prose matters more than padding a short,
                # self-contained walk to an arbitrary length.
                self.assertGreaterEqual(word_count(copy), 50)
                self.assertLessEqual(word_count(copy), 165)
                self.assertIn('10 km', copy)
                self.assertNotIn('Glaciers are shown', copy)
                self.assertNotIn('permanent snow', copy.lower())
                self.assertNotIn('glaciated', copy.lower())
                self.assertNotIn('glacier travel', copy.lower())
                self.assertNotIn('general regional coverage', copy.lower())
                self.assertNotIn('source alignment', copy.lower())
                self.assertNotIn('linked route publisher', copy.lower())
                self.assertNotIn('this edition', copy.lower())
                self.assertNotIn('highlighted line', copy.lower())
                self.assertNotIn('places shown', copy.lower())
                self.assertNotIn('open the preview', copy.lower())
                self.assertNotIn('the surrounding detail helps', copy.lower())
                self.assertNotIn('this map follows', copy.lower())
                self.assertNotIn('route midpoint', copy.lower())
                self.assertNotRegex(copy, r'\bRoute [1-9]\b')
                self.assertTrue(route_link(region, family))
                parks = (SECTION_NATIONAL_PARKS.get(region, ()) if section
                         else ROUTE_NATIONAL_PARKS.get(region, ()))
                self.assertTrue(all(park in copy for park in parks))

    def test_route_set_overviews_are_broader_and_keep_route_parks(self):
        for item in MAP_SETS:
            if item['kind'] != 'Route set':
                continue
            with self.subTest(route_set=item['slug']):
                copy = route_set_narrative(item)
                self.assertGreaterEqual(word_count(copy), 85)
                self.assertLessEqual(word_count(copy), 225)
                self.assertIn('10 km', copy)
                self.assertNotIn('edition', copy.lower())
                self.assertNotIn('map boundaries', copy.lower())
                self.assertTrue(all(
                    park in copy for park in ROUTE_NATIONAL_PARKS.get(item['slug'], ())
                ))
                self.assertTrue(route_link(item['members'][0], item['slug']))

    def test_route_set_cards_are_local_unique_section_copy(self):
        cards = []
        for item in MAP_SETS:
            if item['kind'] != 'Route set':
                continue
            for region in item['members']:
                with self.subTest(route_set=item['slug'], region=region):
                    self.assertIn(region, SECTION_DETAILS)
                    copy = route_section_card_narrative(
                        region, family=item['slug'], route_title=item['title'],
                    )
                    cards.append(copy)
                    self.assertTrue(copy.startswith('This section of '))
                    self.assertGreaterEqual(word_count(copy), 25)
                    self.assertLessEqual(word_count(copy), 75)
                    self.assertNotIn('10 km', copy)
                    self.assertNotIn(SECTION_CONTEXTS[item['slug']], copy)
                    self.assertNotIn(SECTION_NOTES[item['slug']], copy)
                    self.assertTrue(all(
                        park in copy for park in SECTION_NATIONAL_PARKS.get(region, ())
                    ))
        self.assertEqual(len(cards), len(set(cards)))


if __name__ == '__main__':
    unittest.main()
