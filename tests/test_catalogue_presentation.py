import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from catalogue_presentation import (
    CLASSIFICATIONS, apply_catalogue_presentation, catalogue_title,
    classification_for, presented_location, validate_classifications,
    website_countries,
)
from catalogue_limits import MAXIMUM_CATALOGUE_BYTES
from regions import DEFERRED_APP_CATALOGUE_REGIONS, REGIONS


class CataloguePresentationTest(unittest.TestCase):
    def test_every_map_has_one_controlled_primary_classification(self):
        assignments = validate_classifications()
        self.assertEqual(set(assignments), set(REGIONS))
        self.assertEqual(set(assignments.values()), set(CLASSIFICATIONS))

    def test_size_and_purpose_rules(self):
        expected = {
            'camino-frances': 'Long-distance trail',
            'ie-burren': 'National park',
            'dolomites': 'Mountain area',
            'azores': 'Islands',
            'amalfi-bay-of-naples': 'Walking area',
            'chianti-via-romea-sanese': 'Walking area',
            'ireland': 'Geographical region',
            'norway-south': 'Geographical region',
            'tiger-leaping-gorge': 'Mountain area',
        }
        self.assertEqual({region: classification_for(region) for region in expected}, expected)

    def test_titles_match_the_no_app_update_layout(self):
        self.assertEqual(
            catalogue_title('ie-burren', 'Ireland'),
            'Burren National Park\n🇮🇪 Ireland · National park',
        )
        self.assertEqual(
            catalogue_title('camino-frances', 'France & Spain'),
            'Camino Francés\n🇫🇷 🇪🇸 France / Spain · Long-distance trail',
        )
        self.assertEqual(
            catalogue_title('gr107-cami-dels-bons-homes', 'Spain & France'),
            'GR107 Camí dels Bons Homes\n🇪🇸 🇫🇷 Spain / France · Long-distance trail',
        )
        self.assertEqual(
            catalogue_title('grp-volta-andorra', 'Andorra'),
            'GRP Volta a Andorra\n🇦🇩 Andorra · Long-distance trail',
        )
        self.assertEqual(
            catalogue_title('amalfi-bay-of-naples', 'Italy'),
            'Sorrento, Amalfi & Bay of Naples\n🇮🇹 Italy · Walking area',
        )
        self.assertEqual(
            catalogue_title('acatenango-trail', 'Guatemala'),
            'Acatenango Trail\n🇬🇹 Guatemala · Long-distance trail',
        )
        self.assertEqual(
            presented_location('Azores\n🇵🇹 Portugal · Islands'),
            '🇵🇹 Portugal',
        )
        self.assertEqual(
            presented_location('Azores · 🇵🇹 Portugal · Islands'),
            '🇵🇹 Portugal',
        )

    def test_current_catalogue_can_be_fully_presented(self):
        source = ROOT / 'work/release-2.0.2/BareGPS-Worldwide/Distribution/worldwide-catalog-v1.json'
        pages = ROOT / 'work/release-2.0.2/AppsByOnzy-Website/openbaremap/maps'
        if not source.is_file() or not pages.is_dir():
            self.skipTest('Release checkouts are not available')
        expected_regions = len(json.loads(source.read_text())['regions'])
        countries = website_countries(pages)
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / source.name
            target.write_bytes(source.read_bytes())
            document = apply_catalogue_presentation(target, countries, require_all=True)
            self.assertEqual(len(document['regions']), expected_regions)
            self.assertLessEqual(
                {entry['id'] for entry in document['regions']},
                set(REGIONS) - set(DEFERRED_APP_CATALOGUE_REGIONS),
            )
            self.assertTrue(all(entry['title'].count('\n') == 1 for entry in document['regions']))
            self.assertTrue(all(entry['country'] for entry in document['regions']))
            self.assertTrue(all(entry['countryCodes'] for entry in document['regions']))
            self.assertTrue(all(entry['classification'] in CLASSIFICATIONS for entry in document['regions']))
            self.assertLess(target.stat().st_size, MAXIMUM_CATALOGUE_BYTES)


if __name__ == '__main__':
    unittest.main()
