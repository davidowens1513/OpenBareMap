import re
import sys
from pathlib import Path
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from detailed_coverage_maps import (country_boundary_geometries, fitted_scale,
                                    modernize_coverage_svg)


class CoverageGraphicTests(unittest.TestCase):
    def test_country_boundary_source_is_pinned_and_complete(self):
        boundaries = country_boundary_geometries()
        self.assertEqual(len(boundaries), 494)
        self.assertTrue(all(item.geom_type in ('LineString', 'MultiLineString')
                            for item in boundaries))

    def test_oversized_scale_is_reduced_to_fit_reserved_column(self):
        scale_km, pixels, start, label_x, label = fitted_scale(35.7, 740, 30)
        self.assertEqual((scale_km, label), (5, '5 km'))
        self.assertLessEqual(pixels, 105)
        self.assertGreaterEqual(start, 620)
        self.assertLessEqual(label_x, 826)

    def test_legacy_graphic_receives_border_layer_and_safe_scale(self):
        source = '''<svg><g clip-path="url(#map)">
<g fill="#1c3026" stroke="#fffefa"></g>
<g fill="#1c3026" font-family="Arial,sans-serif" font-size="23" font-weight="700" text-anchor="middle"></g></g>
<g><path d="M120 467v12h630v-12" fill="none" stroke="#1c3026" stroke-width="2.5"/><text x="764" y="483">100 km</text></g></svg>'''
        updated = modernize_coverage_svg('alps-west', source)
        self.assertIn('class="country-border"', updated)
        self.assertIn('class="country-border-key"', updated)
        self.assertIn('class="country-border-lines"', updated)
        match = re.search(r'class="map-scale" d="M([0-9.]+) 467v12h([0-9.]+)v-12"', updated)
        self.assertIsNotNone(match)
        self.assertGreaterEqual(float(match.group(1)), 620)
        self.assertLessEqual(float(match.group(2)), 105.1)


if __name__ == '__main__':
    unittest.main()
