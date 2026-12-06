import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from prepare_uk_ireland_national_parks import EDITIONS
from regions import REGIONS, UK_IRELAND_NATIONAL_PARKS, profile


class UKIrelandNationalParksTest(unittest.TestCase):
    def test_collection_contains_15_uk_and_8_irish_editions(self):
        self.assertEqual(len(UK_IRELAND_NATIONAL_PARKS), 23)
        self.assertEqual(sum(slug.startswith('uk-') for slug in UK_IRELAND_NATIONAL_PARKS), 15)
        self.assertEqual(sum(slug.startswith('ie-') for slug in UK_IRELAND_NATIONAL_PARKS), 8)
        self.assertEqual(tuple(EDITIONS), UK_IRELAND_NATIONAL_PARKS)

    def test_profiles_have_unique_garmin_identities_and_park_coverage(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = []
        for slug in UK_IRELAND_NATIONAL_PARKS:
            self.assertIn(slug, REGIONS)
            edition = profile(slug)
            self.assertTrue(edition['coverageBoundary'])
            self.assertTrue((ROOT / 'regions' / slug / 'park-boundary.geojson').is_file())
            self.assertTrue((ROOT / 'regions' / slug / 'coverage.geojson').is_file())
            self.assertEqual(identities[slug]['familyId'], edition['garminFamilyId'])
            families.append(edition['garminFamilyId'])
        self.assertEqual(len(families), len(set(families)))


if __name__ == '__main__':
    unittest.main()
