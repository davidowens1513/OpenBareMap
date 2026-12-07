import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from catalogue_limits import MAXIMUM_CATALOGUE_BYTES, MAXIMUM_CATALOGUE_REGIONS
from worldwide_catalogue_groups import grouped_catalogue


class CatalogueLimitsTest(unittest.TestCase):
    def catalogue(self, count):
        return {
            'schemaVersion': 1,
            'regions': [{'id': f'map-{index}'} for index in range(count)],
        }

    def groups(self, count):
        return [{
            'id': 'test-area',
            'title': 'Test area',
            'order': 1,
            'regions': [f'map-{index}' for index in range(count)],
        }]

    def test_grouping_accepts_1024_unique_maps(self):
        with patch('worldwide_catalogue_groups.area_groups', return_value=self.groups(MAXIMUM_CATALOGUE_REGIONS)):
            document = json.loads(grouped_catalogue(self.catalogue(MAXIMUM_CATALOGUE_REGIONS)))
        self.assertEqual(len(document['regions']), 1_024)
        self.assertLess(len(json.dumps(document).encode()), MAXIMUM_CATALOGUE_BYTES)

    def test_grouping_rejects_more_than_1024_maps(self):
        count = MAXIMUM_CATALOGUE_REGIONS + 1
        with patch('worldwide_catalogue_groups.area_groups', return_value=self.groups(count)):
            with self.assertRaisesRegex(ValueError, '1–1,024'):
                grouped_catalogue(self.catalogue(count))

    def test_grouping_rejects_documents_larger_than_20_mb(self):
        catalogue = self.catalogue(1)
        catalogue['regions'][0]['padding'] = 'x' * MAXIMUM_CATALOGUE_BYTES
        with patch('worldwide_catalogue_groups.area_groups', return_value=self.groups(1)):
            with self.assertRaisesRegex(ValueError, '20 MB'):
                grouped_catalogue(catalogue)


if __name__ == '__main__':
    unittest.main()
