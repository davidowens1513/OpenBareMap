import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shapely.geometry import shape


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from area_groups import groups_by_region
from catalogue_presentation import COUNTRY_PRESENTATION, classification_for
from explore_pages import TOPICS, topic_region_ids
from openbaremap import digest
from prepare_global_gap_maps import EDITIONS
from regions import (GLOBAL_GAP_MAPS, GLOBAL_GAP_SUMMIT_REQUIRED, REGIONS,
                     profile, region_path)
from stage_global_gap_maps import verify_release_audits


ROUTES = GLOBAL_GAP_MAPS[:5]
AREAS = GLOBAL_GAP_MAPS[5:]


class GlobalGapMapsTest(unittest.TestCase):
    def test_collection_contains_eight_registered_editions(self):
        self.assertEqual(tuple(EDITIONS), GLOBAL_GAP_MAPS)
        self.assertEqual(len(GLOBAL_GAP_MAPS), 8)
        self.assertLessEqual(set(GLOBAL_GAP_MAPS), set(REGIONS))

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId'] for region in GLOBAL_GAP_MAPS]
        self.assertEqual(families, list(range(5276, 5284)))
        self.assertEqual(len(families), len(set(families)))

    def test_routes_have_pinned_corridors_without_invented_connectors(self):
        for region in ROUTES:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            overlay = region_path(region, 'trail-route.geojson')
            self.assertTrue(overlay.is_file(), region)
            provenance = json.loads(
                region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 25, region)
            self.assertTrue(provenance['routeSources'], region)
            self.assertEqual(provenance['routeSHA256'], digest(overlay))
            self.assertIn('No ', provenance['note'])

    def test_camino_records_its_official_boat_transfer(self):
        overlay = json.loads(
            region_path('camino-de-costa-rica', 'trail-route.geojson').read_text())
        feature = overlay['features'][0]
        self.assertTrue(feature['properties']['boatTransferIncluded'])
        self.assertEqual(feature['geometry']['type'], 'MultiLineString')
        provenance = json.loads(
            region_path('camino-de-costa-rica', 'boundary-source.json').read_text())
        self.assertIn('boat transfer', provenance['note'])

    def test_area_maps_have_auditable_focus_and_coverage_shapes(self):
        for region in AREAS:
            edition = profile(region)
            self.assertFalse(edition.get('routeCorridor', False), region)
            for name in ('park-boundary.geojson', 'coverage.geojson',
                         'coverage-mask.geojson', 'boundary-source.json'):
                self.assertTrue(region_path(region, name).is_file(),
                                f'{region}: {name}')
            provenance = json.loads(
                region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['coverageSquareKilometres'], 500)

    def test_ice_and_named_summits_are_mandatory_release_gates(self):
        self.assertEqual(GLOBAL_GAP_SUMMIT_REQUIRED, set(GLOBAL_GAP_MAPS))
        for region in GLOBAL_GAP_MAPS:
            edition = profile(region)
            self.assertTrue(edition['permanentIce'], region)
            self.assertIn('audit', edition['permanentIceSourceNote'].lower())
            self.assertTrue(edition['requireSummitFeatures'], region)

    def test_named_summit_audits_are_coverage_scoped(self):
        for region in GLOBAL_GAP_MAPS:
            audit = json.loads(
                region_path(region, 'named-summits-audit.json').read_text())
            self.assertTrue(audit['insideCoverageOnly'], region)
            self.assertEqual(
                audit['coverageSHA256'],
                digest(region_path(region, 'coverage.geojson')), region)
            self.assertGreater(sum(audit['namedCounts'].values()), 0, region)

    def test_scientific_glacier_inventories_are_locked_and_valid(self):
        expected = {
            'rwenzori-mountains': (53, '2021/2022'),
            'cordillera-real-condoriri-huayna-potosi': (198, '2024'),
        }
        for region, (count, year) in expected.items():
            lock = json.loads(region_path(region, 'sources.lock.json').read_text())
            ice = lock['permanentIce']
            self.assertEqual(ice['featureCount'], count, region)
            self.assertEqual(ice['inventoryYear'], year, region)
            self.assertEqual(ice['license'], 'CC BY 4.0', region)
            collection = json.loads(
                region_path(region, 'official-permanent-ice.geojson').read_text())
            self.assertEqual(len(collection['features']), count, region)
            for feature in collection['features']:
                geometry = shape(feature['geometry'])
                self.assertFalse(geometry.is_empty, region)
                self.assertTrue(geometry.is_valid, region)

    def test_simien_has_locked_offline_ethiopic_glyphs(self):
        root = region_path('simien-mountains', 'fonts')
        lock = json.loads((root / 'ethiopic-glyphs.lock.json').read_text())
        self.assertEqual(len(lock['assets']), 6)
        for asset in lock['assets']:
            self.assertEqual(digest(root / asset['path']), asset['sha256'])
        self.assertEqual(
            {Path(asset['path']).name for asset in lock['assets']},
            {'4608-4863.pbf', '4864-5119.pbf'})

    def test_garmin_background_validator_knows_every_new_edition(self):
        source = (ROOT / 'garmin/CheckRegionalBackgrounds.java').read_text()
        for region in GLOBAL_GAP_MAPS:
            self.assertIn(f'case "{region}"', source, region)

    def test_geographical_groups_and_primary_classifications(self):
        groups = groups_by_region()
        expected_groups = {
            'camino-de-costa-rica': 'North America',
            'shikoku-henro': 'Asia & Africa',
            'otter-trail': 'Asia & Africa',
            'dientes-de-navarino': 'South America',
            'hebridean-way': 'Ireland & British Isles',
            'simien-mountains': 'Asia & Africa',
            'rwenzori-mountains': 'Asia & Africa',
            'cordillera-real-condoriri-huayna-potosi': 'South America',
        }
        for region, title in expected_groups.items():
            self.assertEqual(groups[region]['title'], title, region)
        for region in ROUTES:
            self.assertEqual(classification_for(region),
                             'Long-distance trail', region)
        for region in ('simien-mountains', 'rwenzori-mountains'):
            self.assertEqual(classification_for(region), 'National park')
        self.assertEqual(
            classification_for('cordillera-real-condoriri-huayna-potosi'),
            'Mountain area')

    def test_explore_and_country_metadata_cover_new_maps(self):
        caminos = topic_region_ids(TOPICS['caminos'])
        walks = topic_region_ids(TOPICS['long-distance-walks'])
        pilgrimage_routes = {'camino-de-costa-rica', 'shikoku-henro'}
        self.assertLessEqual(
            pilgrimage_routes, caminos)
        self.assertFalse(pilgrimage_routes & walks)
        self.assertLessEqual(set(ROUTES) - pilgrimage_routes, walks)
        self.assertLessEqual({'simien-mountains', 'rwenzori-mountains'},
                             topic_region_ids(TOPICS['national-parks']))
        for region in GLOBAL_GAP_MAPS:
            self.assertIn(profile(region)['country'], COUNTRY_PRESENTATION,
                          region)

    def test_staging_rejects_missing_release_audits(self):
        with mock.patch('stage_global_gap_maps.REGIONS', ('shikoku-henro',)):
            with tempfile.TemporaryDirectory() as directory:
                with mock.patch('stage_global_gap_maps.ROOT', Path(directory)):
                    with self.assertRaisesRegex(
                            ValueError, 'Missing permanent-ice audit'):
                        verify_release_audits()


if __name__ == '__main__':
    unittest.main()
