import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_baregps_ireland_compatibility import MAP_FILES, MAP_VERSION, PACK_VERSION, prepare_routes


class BareGPSIrelandCompatibilityTests(unittest.TestCase):
    def test_release_identity_and_legacy_file_set(self):
        self.assertEqual(MAP_VERSION, "2.0.2")
        self.assertEqual(PACK_VERSION, "2.0.2-storage-r4")
        self.assertEqual(dict(MAP_FILES), {
            "basemap": "basemap.mbtiles",
            "topography": "topography.mbtiles",
            "hillshade": "hillshade.mbtiles",
            "irish-grid": "grid.mbtiles",
            "coast": "coast.mbtiles",
        })

    def test_all_55_routes_are_converted_to_the_existing_hiking_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "routes.geojson"
            names = prepare_routes(ROOT / "national-trails.geojson", target)
            result = json.loads(target.read_text())
        self.assertEqual(len(names), 55)
        self.assertEqual(len(result["features"]), 55)
        for feature in result["features"]:
            properties = feature["properties"]
            self.assertEqual(properties["network"], "nwn")
            self.assertEqual(properties["class"], "national_trail")
            self.assertTrue(properties["name"])


if __name__ == "__main__":
    unittest.main()
