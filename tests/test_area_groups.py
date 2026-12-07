import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from area_groups import area_groups, collection_groups, groups_by_region
from explore_pages import TOPICS
from regions import REGIONS


class AreaGroupsTest(unittest.TestCase):
    def test_all_maps_have_one_canonical_large_area(self):
        groups = area_groups()
        self.assertEqual(
            [(group['title'], len(group['regions'])) for group in groups],
            [
                ('Ireland & British Isles', 31),
                ('Western Europe', 53),
                ('European Alps', 5),
                ('Eastern Europe', 17),
                ('Caucasus', 1),
                ('Mediterranean Islands', 19),
                ('Atlantic Islands', 5),
                ('Asia & Africa', 14),
                ('North America', 46),
                ('South America', 10),
                ('Oceania', 10),
            ],
        )
        assigned = [region for group in groups for region in group['regions']]
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertEqual(set(assigned), set(REGIONS))

    def test_upper_svaneti_is_caucasus(self):
        self.assertEqual(groups_by_region()['upper-svaneti']['title'], 'Caucasus')

    def test_collections_use_only_canonical_groups(self):
        grouped = collection_groups(('upper-svaneti', 'mount-kenya', 'dolomites'))
        self.assertEqual(list(grouped), ['european-alps', 'caucasus', 'asia-africa'])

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


if __name__ == '__main__':
    unittest.main()
