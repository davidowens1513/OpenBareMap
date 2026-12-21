import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from map_sets import MAP_SETS
from regions import REGIONS, has_route_overlay, profile
from route_gpx import (GPX_NAMESPACE, ROUTE_DOWNLOAD_SETS, ROUTE_REGIONS, ROUTE_SETS,
                       build, route_tracks, segment_length_km, validate_gpx)


class RouteGpxTests(unittest.TestCase):
    def test_route_inventory_matches_every_canonical_overlay(self):
        expected = tuple(region for region in REGIONS if has_route_overlay(profile(region)))
        self.assertEqual(ROUTE_REGIONS, expected)
        self.assertEqual(len(ROUTE_REGIONS), 459)
        self.assertEqual(len(ROUTE_DOWNLOAD_SETS), 62)
        self.assertEqual(ROUTE_SETS, ROUTE_DOWNLOAD_SETS)
        self.assertTrue(all(
            all(member in ROUTE_REGIONS for member in item['members'])
            for item in ROUTE_DOWNLOAD_SETS
        ))

    def test_length_never_bridges_separate_segments(self):
        first = [(0.0, 0.0), (0.0, 1.0)]
        second = [(40.0, 40.0), (40.0, 41.0)]
        separate = segment_length_km(first) + segment_length_km(second)
        bridged = segment_length_km(first + second)
        self.assertGreater(bridged, separate + 1_000)

    def test_generated_gpx_preserves_track_segment_and_point_counts(self):
        with TemporaryDirectory(dir=ROOT / 'work') as temporary:
            manifest, assets = build(Path(temporary))
            self.assertEqual(len(assets), len(ROUTE_REGIONS) + len(ROUTE_SETS))
            for group in ('routes', 'routeSets'):
                for record in manifest[group].values():
                    item = next(asset for asset in assets if asset['key'] == record['asset']['key'])
                    validate_gpx(ROOT / item['path'], record)

            west = manifest['routes']['west-highland-way']
            source_points = sum(len(segment) for _name, segments in route_tracks('west-highland-way') for segment in segments)
            self.assertEqual(west['points'], source_points)
            self.assertGreater(west['lengthKm'], 100)
            self.assertLess(west['lengthKm'], 200)
            path = ROOT / next(item['path'] for item in assets if item['key'] == west['asset']['key'])
            root = ET.parse(path).getroot()
            self.assertEqual(root.tag, f'{{{GPX_NAMESPACE}}}gpx')

            for item in MAP_SETS:
                if all(member in ROUTE_REGIONS for member in item['members']):
                    record = manifest['routeSets'][item['slug']]
                    expected = round(sum(manifest['routes'][member]['lengthKm'] for member in item['members']), 3)
                    self.assertAlmostEqual(record['lengthKm'], expected, places=1, msg=item['slug'])
                else:
                    self.assertNotIn(item['slug'], manifest['routeSets'])


if __name__ == '__main__':
    unittest.main()
