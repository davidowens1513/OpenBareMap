import json
import re
import unittest

from openbaremap import ROOT
from map_sets import map_set
from regions import SENTIERO_ITALIA, profile


class SentieroItaliaTests(unittest.TestCase):
    def test_complete_ordered_set(self):
        self.assertEqual(len(SENTIERO_ITALIA), 21)
        self.assertEqual(map_set('sentiero-italia')['members'], SENTIERO_ITALIA)
        for index, region in enumerate(SENTIERO_ITALIA, 1):
            metadata = profile(region)
            self.assertRegex(metadata['label'], rf'^Sentiero Italia {index}/21 .+–.+$')
            self.assertTrue(metadata['routeCorridor'])
            self.assertEqual(metadata['routeOverlayLabel'], 'Sentiero Italia')
            self.assertEqual(metadata['country'], 'Italy')
            self.assertTrue((ROOT / 'regions' / region / 'trail-route.geojson').is_file())

    def test_every_official_stage_is_assigned_once(self):
        sources = []
        for region in SENTIERO_ITALIA:
            record = json.loads((ROOT / 'regions' / region / 'boundary-source.json').read_text())
            sources.extend(item['url'] for item in record['routeSources'])
        self.assertEqual(len(sources), 499)
        self.assertEqual(len(set(sources)), 499)

    def test_numbering_precedes_endpoints_for_app_sorting(self):
        labels = [profile(region)['label'] for region in SENTIERO_ITALIA]
        self.assertFalse(any('[' in label or ']' in label for label in labels))
        self.assertEqual([int(re.search(r' (\d+)/21 ', label).group(1))
                          for label in labels], list(range(1, 22)))


if __name__ == '__main__':
    unittest.main()
