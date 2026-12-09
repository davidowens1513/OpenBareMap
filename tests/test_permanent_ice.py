import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from build_region_geometry import permanent_ice_class
from garmin.prepare_inputs import features as garmin_features
from regions import (CANADIAN_ROCKIES_REGIONS, PERMANENT_ICE,
                     PERMANENT_ICE_POLICIES, profile, region_style)


class PermanentIceTests(unittest.TestCase):
    def test_garmin_reads_formatted_permanent_ice_geojson(self):
        polygons = [{
            'type': 'Feature',
            'geometry': {'type': 'Polygon', 'coordinates': [[[0, 0], [1, 0], [0, 1], [0, 0]]]},
            'properties': {'class': kind},
        } for kind in PERMANENT_ICE]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'permanent-ice.geojson.gz'
            with gzip.open(path, 'wt') as stream:
                json.dump({'type': 'FeatureCollection', 'features': polygons}, stream, indent=2, sort_keys=True)
            self.assertEqual(list(garmin_features(path)), polygons)

    def test_maps_only_permanent_glaciers_and_snowfields(self):
        for tags, expected in [
            ({'natural': 'glacier'}, 'glacier'),
            ({'natural': 'snowfield'}, 'permanent_snow'),
            ({'natural': 'glacier', 'glacier:type': 'snowfield'}, 'permanent_snow'),
            ({'natural': 'glacier', 'glacier:type': 'rock'}, None),
            ({'natural': 'snowfield', 'seasonal': 'yes'}, None),
            ({'natural': 'glacier', 'intermittent': 'yes'}, None),
            ({'surface': 'snow'}, None),
        ]:
            with self.subTest(tags=tags):
                self.assertEqual(permanent_ice_class(tags), expected)

    def test_ice_styles_are_opt_in_and_leave_contours_visible(self):
        for region in CANADIAN_ROCKIES_REGIONS:
            layers = region_style(region)['layers']
            ids = [layer['id'] for layer in layers]
            for kind, (_, color, outline, _) in PERMANENT_ICE.items():
                with self.subTest(region=region, kind=kind):
                    layer = layers[ids.index(kind)]
                    self.assertLess(ids.index('bare-rock-stipple'), ids.index(kind))
                    self.assertLess(ids.index(kind), ids.index('contours'))
                    self.assertEqual(layer['source-layer'], 'landcover')
                    self.assertEqual(layer['filter'], ['==', ['get', 'class'], kind])
                    self.assertEqual(layer['paint']['fill-color'], color)
                    self.assertEqual(layer['paint']['fill-outline-color'], outline)
        for region in ('ireland', 'picos-de-europa'):
            self.assertFalse(set(PERMANENT_ICE) & {layer['id'] for layer in region_style(region)['layers']})

    def test_high_tatras_shows_snowfields_and_excludes_glaciers(self):
        self.assertEqual(permanent_ice_class({'natural': 'glacier'}, glaciers_as_snowfields=True),
                         'permanent_snow')
        self.assertIsNone(permanent_ice_class({'natural': 'glacier', 'glacier:type': 'rock'},
                                             glaciers_as_snowfields=True))
        self.assertIsNone(permanent_ice_class({'natural': 'glacier', 'seasonal': 'yes'},
                                             glaciers_as_snowfields=True))
        layers = {layer['id']: layer for layer in region_style('high-tatras')['layers']}
        self.assertNotIn('glacier', layers)
        self.assertEqual(layers['permanent_snow']['source-layer'], 'permanent_ice')

    def test_catalogue_ice_policy_is_fail_closed(self):
        enabled = {
            region: policy for region, policy in PERMANENT_ICE_POLICIES.items()
            if policy.get('permanentIce')
        }
        self.assertGreaterEqual(len(enabled), 23)
        for region, policy in enabled.items():
            with self.subTest(region=region):
                edition = profile(region)
                self.assertTrue(edition['permanentIce'])
                self.assertEqual(edition['requiredPermanentIce'],
                                 policy['requiredPermanentIce'])
                self.assertTrue(edition['permanentIceSourceNote'])

    def test_reviewed_picos_false_positive_is_explicit(self):
        for region in ('picos-de-europa', 'camino-lebaniego-vadiniense'):
            with self.subTest(region=region):
                edition = profile(region)
                self.assertFalse(edition['permanentIce'])
                self.assertEqual(edition['permanentIceExcludedOSMIds'],
                                 [1201814787])
