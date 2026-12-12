import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from area_groups import area_groups, collection_groups, groups_by_region
from catalogue_presentation import classification_for
from explore_pages import TOPICS, topic_region_ids
from map_sets import MAP_SETS, alphabetical_regions
from regions import REGIONS


class AreaGroupsTest(unittest.TestCase):
    def test_all_maps_have_one_canonical_large_area(self):
        groups = area_groups()
        self.assertEqual(
            [(group['title'], len(group['regions'])) for group in groups],
            [
                ('Ireland & British Isles', 68),
                ('Western Europe', 157),
                ('European Alps', 36),
                ('Eastern Europe', 24),
                ('Caucasus', 13),
                ('Mediterranean Islands', 22),
                ('Atlantic Islands', 14),
                ('Asia & Africa', 40),
                ('North America', 93),
                ('South America', 15),
                ('Oceania', 50),
            ],
        )
        assigned = [region for group in groups for region in group['regions']]
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertEqual(set(assigned), set(REGIONS))

    def test_upper_svaneti_is_caucasus(self):
        self.assertEqual(groups_by_region()['upper-svaneti']['title'], 'Caucasus')

    def test_gr20_is_a_long_distance_trail_in_mediterranean_islands(self):
        self.assertEqual(classification_for('gr20'), 'Long-distance trail')
        self.assertEqual(groups_by_region()['gr20']['title'], 'Mediterranean Islands')
        self.assertIn('gr20', topic_region_ids(TOPICS['long-distance-walks']))

    def test_collections_use_only_canonical_groups(self):
        grouped = collection_groups(('upper-svaneti', 'mount-kenya', 'dolomites'))
        self.assertEqual(list(grouped), ['european-alps', 'caucasus', 'asia-africa'])

    def test_route_sets_are_never_split_between_large_areas(self):
        assignments = groups_by_region()
        for map_set in MAP_SETS:
            if map_set['kind'] != 'Route set':
                continue
            groups = {assignments[region]['title'] for region in map_set['members']}
            self.assertEqual(len(groups), 1, f'{map_set["slug"]}: {sorted(groups)}')

    def test_map_directory_is_alphabetical_with_sets_kept_together(self):
        assignments = groups_by_region()
        for group in area_groups(include_empty=False):
            ordered = alphabetical_regions(group['regions'])
            self.assertEqual(set(ordered), set(group['regions']))
            self.assertEqual(len(ordered), len(group['regions']))
            for map_set in MAP_SETS:
                members = tuple(
                    region for region in map_set['members']
                    if assignments[region]['id'] == group['id']
                )
                if not members:
                    continue
                positions = sorted(ordered.index(region) for region in members)
                self.assertEqual(
                    positions,
                    list(range(positions[0], positions[0] + len(members))),
                    map_set['slug'],
                )

    def test_every_explore_page_uses_canonical_area_headings(self):
        canonical = {group['title']: group for group in area_groups()}
        assignments = groups_by_region()
        for topic in TOPICS.values():
            for heading, entries in topic['groups']:
                self.assertIn(heading, canonical)
                for entry in entries:
                    self.assertEqual(
                        {assignments[region]['title'] for region in entry['regions']},
                        {heading},
                    )

    def test_map_directory_has_shortcuts_to_every_canonical_area(self):
        page = (ROOT / 'work/release-2.0.2/AppsByOnzy-Website/openbaremap/maps/index.html').read_text()
        self.assertIn('class="directory-jumps"', page)
        for group in area_groups(include_empty=False):
            self.assertEqual(page.count(f'href="#{group["id"]}"'), 1)
            self.assertEqual(page.count(f'<section class="card" id="{group["id"]}">'), 1)


if __name__ == '__main__':
    unittest.main()
