import json
import unittest

from detailed_coverage_maps import SPECS
from explore_pages import TOPICS, topic_region_ids
from openbaremap import ROOT, digest
from prepare_acatenango import (OFFICIAL_REFERENCE, ROUTE_WAYS, SLUG,
                                START_NODE, SUMMIT_PATH_NODE)
from regions import ACATENANGO_RELEASE, REGIONS, profile
from route_narratives import route_link, route_narrative


class AcatenangoTest(unittest.TestCase):
    def test_registry_identity_and_source_are_exact(self):
        self.assertEqual(ACATENANGO_RELEASE, ('acatenango-trail',))
        self.assertIn(SLUG, REGIONS)
        edition = profile(SLUG)
        self.assertEqual(edition['garminFamilyId'], 5449)
        self.assertEqual(edition['sourceSlugs'], ['guatemala'])
        self.assertEqual(edition['projectedCRS'], 'EPSG:32615')
        self.assertTrue(edition['requireSummitFeatures'])

    def test_route_is_the_short_official_corridor_without_fuego_extension(self):
        edition = profile(SLUG)
        source = ROOT / 'regions' / SLUG / 'boundary-source.json'
        provenance = json.loads(source.read_text())
        self.assertTrue(edition['routeCorridor'])
        self.assertEqual(edition['routeBufferMetres'], 10_000)
        self.assertGreaterEqual(provenance['routeLengthKilometres'], 6.8)
        self.assertLessEqual(provenance['routeLengthKilometres'], 7.3)
        self.assertEqual(provenance['reference']['url'], OFFICIAL_REFERENCE)
        self.assertEqual(set(provenance['routeRelations']), set(ROUTE_WAYS))
        self.assertEqual(provenance['routeSHA256'],
                         digest(ROOT / 'regions' / SLUG / 'trail-route.geojson'))
        self.assertIn('Fuego extension is deliberately excluded', provenance['note'])
        self.assertNotIn('Fuego', (ROOT / 'regions' / SLUG / 'trail-route.geojson').read_text())

    def test_source_pins_the_official_end_nodes(self):
        source = (ROOT / 'work/acatenango' / 'acatenango-official-route-20261221.osm').read_text()
        self.assertIn(f'id="{START_NODE}"', source)
        self.assertIn(f'id="{SUMMIT_PATH_NODE}"', source)

    def test_page_copy_has_status_warning_and_official_link(self):
        text = route_narrative(SLUG)
        self.assertIn('authorized entrance above La Soledad', text)
        self.assertIn('excludes the prohibited extension', text)
        self.assertIn('CONRED', text)
        self.assertEqual(route_link(SLUG), OFFICIAL_REFERENCE)

    def test_position_is_standalone_not_a_misclassified_topic(self):
        for topic in ('caminos', 'islands', 'long-distance-walks', 'national-parks'):
            self.assertNotIn(SLUG, topic_region_ids(TOPICS[topic]))
        groups = json.loads((ROOT / 'config/preview-region-groups.json').read_text())
        north_america = next(row['regions'] for row in groups
                             if row['label'] == 'North America')
        self.assertIn(SLUG, north_america)
        self.assertIn(SLUG, SPECS)


if __name__ == '__main__':
    unittest.main()
