import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from area_groups import area_groups
from catalogue_presentation import COUNTRY_PRESENTATION
from map_sets import MAP_SETS_BY_SLUG
from openbaremap import digest
from prepare_next_european_routes import EDITIONS
from stage_next_european_routes import verify_permanent_ice_audits
from regions import (GR4, GR6, GR7_FRANCE, GR9, GR99, MAIN_BESKID_TRAIL,
                     NEXT_EUROPEAN_ROUTES, NEXT_EUROPEAN_SUMMIT_REQUIRED,
                     PIETERPAD, REGIONS,
                     SLOVENIAN_MOUNTAIN_TRAIL, profile, region_path)


SETS = {
    'pieterpad': PIETERPAD,
    'slovenian-mountain-trail': SLOVENIAN_MOUNTAIN_TRAIL,
    'main-beskid-trail': MAIN_BESKID_TRAIL,
    'gr99': GR99,
    'gr4': GR4,
    'gr6': GR6,
    'gr7-france': GR7_FRANCE,
    'gr9': GR9,
}


class NextEuropeanRoutesTest(unittest.TestCase):
    def test_collection_contains_42_registered_editions(self):
        self.assertEqual(tuple(EDITIONS), NEXT_EUROPEAN_ROUTES)
        self.assertEqual(len(NEXT_EUROPEAN_ROUTES), 42)
        self.assertLessEqual(set(NEXT_EUROPEAN_ROUTES), set(REGIONS))

    def test_numbered_titles_are_sortable(self):
        for members in SETS.values():
            total = len(members)
            for index, slug in enumerate(members, 1):
                label = profile(slug)['label']
                self.assertRegex(label, rf' {index}/{total} .+–.+$')
                self.assertNotRegex(label, r'\[\d+/\d+\]')

    def test_route_sets_are_complete_and_downloadable(self):
        for slug, members in SETS.items():
            item = MAP_SETS_BY_SLUG[slug]
            self.assertEqual(item['kind'], 'Route set')
            self.assertEqual(item['members'], members)
            self.assertEqual(set(item['packages']), {'iOS', 'Android', 'Garmin'})

    def test_all_editions_are_formal_route_corridors_with_ice_enabled(self):
        for region in NEXT_EUROPEAN_ROUTES:
            edition = profile(region)
            self.assertTrue(edition['routeCorridor'], region)
            self.assertEqual(edition['routeBufferMetres'], 10_000)
            self.assertEqual(edition['routeOverlayId'], 'trail-route')
            self.assertTrue(edition['permanentIce'], region)
            self.assertIn('audit', edition['permanentIceSourceNote'].lower())
            overlay = region_path(region, 'trail-route.geojson')
            self.assertTrue(overlay.is_file(), region)
            provenance = json.loads(
                region_path(region, 'boundary-source.json').read_text())
            self.assertGreater(provenance['routeLengthKilometres'], 25, region)
            self.assertTrue(provenance['routeRelations'], region)
            self.assertTrue(provenance['routeSources'], region)
            self.assertEqual(provenance['routeSHA256'], digest(overlay))
            self.assertIn('No straight route connectors', provenance['note'])

    def test_staging_requires_a_recorded_permanent_ice_audit(self):
        with mock.patch(
                'stage_next_european_routes.REGIONS', ('gr53-vosges-du-nord',)):
            with tempfile.TemporaryDirectory() as directory:
                with mock.patch(
                        'stage_next_european_routes.ROOT', Path(directory)):
                    with self.assertRaisesRegex(
                            ValueError, 'Missing permanent-ice audit'):
                        verify_permanent_ice_audits()

    def test_staging_requires_summits_for_mountain_routes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            region = 'gr53-vosges-du-nord'
            audit = root / 'regions' / region / 'permanent-ice-audit.json'
            audit.parent.mkdir(parents=True)
            audit.write_text(json.dumps({
                'status': 'reviewed', 'enabled': True,
                'deliveredCounts': {'glacier': 0, 'permanent_snow': 0},
            }))
            with mock.patch('stage_next_european_routes.REGIONS', (region,)):
                with mock.patch('stage_next_european_routes.ROOT', root):
                    with self.assertRaisesRegex(
                            ValueError, 'Missing Garmin build report'):
                        verify_permanent_ice_audits()

    def test_garmin_families_are_consecutive_and_unique(self):
        identities = json.loads((ROOT / 'garmin/map-identities.json').read_text())
        families = [identities[region]['familyId']
                    for region in NEXT_EUROPEAN_ROUTES]
        self.assertEqual(families, list(range(5234, 5276)))
        self.assertEqual(len(families), len(set(families)))

    def test_garmin_background_validator_knows_every_edition(self):
        validator = (ROOT / 'garmin/CheckRegionalBackgrounds.java').read_text()
        for region in NEXT_EUROPEAN_ROUTES:
            self.assertIn(f'case "{region}"', validator, region)

    def test_geographical_groups_are_canonical(self):
        groups = {group['title']: set(group['regions'])
                  for group in area_groups()}
        british = {'beara-way', 'cotswold-way', 'cleveland-way',
                   'thames-path', 'ridgeway', 'south-downs-way'}
        self.assertLessEqual(british, groups['Ireland & British Isles'])
        self.assertLessEqual(set(SLOVENIAN_MOUNTAIN_TRAIL) |
                             {'gr91-traversee-du-vercors', 'lechweg'},
                             groups['European Alps'])
        self.assertLessEqual(set(MAIN_BESKID_TRAIL),
                             groups['Eastern Europe'])
        western = (set(NEXT_EUROPEAN_ROUTES) - british
                   - set(SLOVENIAN_MOUNTAIN_TRAIL)
                   - set(MAIN_BESKID_TRAIL)
                   - {'gr91-traversee-du-vercors', 'lechweg'})
        self.assertLessEqual(western, groups['Western Europe'])

    def test_every_country_has_an_app_flag_presentation(self):
        for region in NEXT_EUROPEAN_ROUTES:
            self.assertIn(profile(region)['country'], COUNTRY_PRESENTATION,
                          region)

    def test_mountain_routes_keep_the_garmin_summit_gate(self):
        required = {
            'gr53-vosges-du-nord', 'gr68-tour-du-mont-lozere',
            'gr91-traversee-du-vercors', 'lechweg', 'beara-way',
            *SLOVENIAN_MOUNTAIN_TRAIL, *MAIN_BESKID_TRAIL,
            *GR4[1:], *GR6[2:], *GR7_FRANCE, *GR9,
        }
        self.assertEqual(NEXT_EUROPEAN_SUMMIT_REQUIRED, required)
        for region in NEXT_EUROPEAN_ROUTES:
            self.assertEqual(
                profile(region)['requireSummitFeatures'], region in required,
                region)

    def test_only_flat_pieterpad_relaxes_index_contours(self):
        for region in NEXT_EUROPEAN_ROUTES:
            self.assertEqual(
                profile(region).get('requireIndexContours', True),
                region not in PIETERPAD, region)

    def test_slovenian_editions_exclude_the_vanished_triglav_polygon(self):
        for region in SLOVENIAN_MOUNTAIN_TRAIL[1:]:
            edition = profile(region)
            self.assertEqual(edition['requiredPermanentIce'], ['glacier'])
            self.assertEqual(
                edition['permanentIceExcludedOSMIds'], [454008114])
            self.assertIn('October 2026', edition['permanentIceSourceNote'])


if __name__ == '__main__':
    unittest.main()
