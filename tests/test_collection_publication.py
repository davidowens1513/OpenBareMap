import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import collection_delivery as delivery
from map_sets import MAP_SETS, MAP_SET_URLS
from stage_map_collection import (APP_COUNT_PATTERNS, PUBLIC_MAP_TOTAL, PageLinks, area_page, update_counts,
                                  update_sitemap, validate_coverage_graphic)
import stage_us_national_parks as publisher


class CollectionPublicationTests(unittest.TestCase):
    def test_release_commit_includes_every_generated_map_set_member_page(self):
        expected = {
            f'openbaremap/maps/{region}/index.html'
            for item in MAP_SETS for region in item['members']
        }
        self.assertEqual(set(delivery.MAP_SET_MEMBER_PAGES), expected)

    def test_sitemap_records_modified_date_for_new_and_existing_release_urls(self):
        with TemporaryDirectory() as temp:
            sitemap = Path(temp) / 'sitemap.xml'
            sitemap.write_text(
                '<?xml version="1.0" encoding="utf-8"?>'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                '<url><loc>https://openbaremap.com/explore/caminos/</loc>'
                '<lastmod>2026-01-01</lastmod></url></urlset>')
            update_sitemap(sitemap, ('new-map',), lastmod='2026-12-06')
            tree = ET.parse(sitemap)
            entries = {
                item.findtext('{*}loc'): item.findtext('{*}lastmod')
                for item in tree.findall('{*}url')
            }
            self.assertEqual(entries['https://openbaremap.com/explore/caminos/'], '2026-12-06')
            self.assertEqual(entries['https://openbaremap.com/maps/new-map/'], '2026-12-06')

    def test_generated_area_page_has_user_facing_android_guidance(self):
        entries = {
            platform: {
                'url': f'https://downloads.example/{platform}',
                'instructionsURL': f'https://downloads.example/{platform}/instructions',
                'bytes': 10_000_000,
            }
            for platform in ('ios', 'android', 'garmin')
        }
        metadata = {
            'label': 'Test Region', 'coverage': 'Complete test coverage.',
            'mapVersion': '2.0.0', 'garminPackageRevision': '2.0.0-r1',
        }
        with (patch('stage_map_collection.profile', return_value=metadata),
              patch('stage_map_collection.preview_url', return_value='https://preview.example'),
              patch('stage_map_collection.ice_note', return_value='')):
            page = area_page('test-region', entries, {'test-region': 'Test Country'},
                             '© OpenStreetMap contributors')
        self.assertIn('<h3>BareGPS Worldwide for iPhone and Android.</h3>', page)
        self.assertIn('href="https://baregps.com/apps/worldwide/setup/#iphone">iPhone setup guide</a>', page)
        self.assertIn('href="https://baregps.com/apps/worldwide/setup/#android">Android setup guide</a>', page)
        self.assertIn('Download Android bundle', page)
        self.assertNotIn('href="/sets/">Map sets</a>', page)
        self.assertIn('© 2026 Apps by Onzy', page)
        self.assertIn('OpenStreetMap data and licence', page)
        self.assertNotIn('OpenBareMap project and source', page)

    def test_generated_route_page_has_gpx_and_non_bridged_length_copy(self):
        entries = {
            platform: {
                'url': f'https://downloads.example/{platform}',
                'instructionsURL': f'https://downloads.example/{platform}/instructions',
                'bytes': 10_000_000,
            }
            for platform in ('ios', 'android', 'garmin')
        }
        metadata = {
            'label': 'Test Route', 'coverage': 'Complete test coverage.',
            'mapVersion': '2.0.0', 'garminPackageRevision': '2.0.0-r1',
        }
        route = {
            'title': 'Test Route', 'lengthKm': 123.6,
            'asset': {'url': 'https://downloads.example/Test-Route.gpx', 'bytes': 412_000},
        }
        with (patch('stage_map_collection.profile', return_value=metadata),
              patch('stage_map_collection.preview_url', return_value='https://preview.example'),
              patch('stage_map_collection.ice_note', return_value='')):
            page = area_page('test-route', entries, {'test-route': 'Test Country'},
                             '© OpenStreetMap contributors', route_gpx=route)
        self.assertIn('Total route length is 124 km.', page)
        self.assertIn('<h3>GPX Files</h3>', page)
        self.assertIn('Download bare .gpx file for Test Route</a> · 412 KB', page)
        self.assertNotIn('This file contains this map section only.', page)

        with (patch('stage_map_collection.profile', return_value=metadata),
              patch('stage_map_collection.preview_url', return_value='https://preview.example'),
              patch('stage_map_collection.ice_note', return_value=''),
              patch('stage_map_collection.sets_for_member', return_value=({'kind': 'Route set', 'members': ('one', 'two')},))):
            section = area_page('test-route', entries, {'test-route': 'Test Country'},
                                '© OpenStreetMap contributors', route_gpx=route)
        self.assertIn('This file contains this map section only.', section)

    def test_apps_homepage_uses_non_exact_map_count_wording(self):
        page = '<p>Explore 136 offline hiking maps with contours and hillshade.</p>'
        self.assertEqual(update_counts(page, PUBLIC_MAP_TOTAL, *APP_COUNT_PATTERNS),
                         '<p>Explore over 500 offline hiking maps with contours and hillshade.</p>')

    def test_pages_project_lookup_does_not_require_a_production_branch_column(self):
        rows = [
            {'Project Name': 'maps-production', 'Project Domains': 'maps-production.pages.dev, openbaremap.com'},
            {'Project Name': 'appsbyonzy', 'Project Domains': 'appsbyonzy.pages.dev'},
        ]
        self.assertEqual(delivery.pages_projects(rows), {
            'openbaremap': 'maps-production', 'appsbyonzy': 'appsbyonzy',
        })

    def test_staging_rejects_an_outline_only_graphic(self):
        with TemporaryDirectory() as temp:
            graphic = Path(temp) / 'coverage.svg'
            graphic.write_text('<svg><text>N</text><text>Published map coverage</text><text>20 km</text></svg>')
            with self.assertRaisesRegex(ValueError, 'geographic labels'):
                validate_coverage_graphic(graphic)
            graphic.write_text('<svg><text>N</text><text>River Derwent</text><text>Dove Lake</text></svg>')
            validate_coverage_graphic(graphic)

    def test_page_check_identifies_the_link_wrapping_the_graphic(self):
        with TemporaryDirectory() as temp:
            page = Path(temp) / 'index.html'
            page.write_text('<a href="expected-preview">Preview</a><a href="other"><img src="coverage.svg"></a>')
            self.assertEqual(PageLinks(page).coverage_previews, ['other'])

    def test_resume_skips_a_site_that_already_matches_publication(self):
        with TemporaryDirectory() as temp:
            output = Path(temp)
            (output / delivery.CATALOGUES[0][0]).write_text('{"regions":{"one":{}}}')
            with ZipFile(output / 'openbaremap-pages.zip', 'w') as archive:
                archive.writestr('index.html', 'staged site')
            with (patch.object(delivery, 'verify_site') as verify,
                  patch.object(delivery.subprocess, 'run') as deploy):
                delivery.deploy_sites(output, output, ['wrangler'], {'openbaremap': 'maps-production'})
                verify.assert_called_once()
                deploy.assert_not_called()

    def test_post_deploy_check_uses_a_fresh_cache_buster(self):
        with TemporaryDirectory() as temp:
            output = Path(temp)
            (output / delivery.CATALOGUES[0][0]).write_text('{"regions":{"one":{}}}')
            with ZipFile(output / 'openbaremap-pages.zip', 'w') as archive:
                archive.writestr('index.html', 'staged site')
            with (patch.object(delivery, 'verify_site', side_effect=[ValueError('old page'), None]) as verify,
                  patch.object(delivery.subprocess, 'run') as deploy):
                delivery.deploy_sites(output, output, ['wrangler'], {'openbaremap': 'maps-production'})
                deploy.assert_called_once()
                before = verify.call_args_list[0].args[-1]
                after = verify.call_args_list[1].args[-1]
                self.assertEqual(after, before + '-1')

    def test_apps_site_verification_uses_current_homepage_copy(self):
        with TemporaryDirectory() as temp:
            website = Path(temp)
            (website / 'site').mkdir()
            (website / 'site/index.html').write_text(
                '<p>Explore over 500 offline hiking maps with contours and hillshade.</p>')
            with patch.object(delivery, 'public_bytes', return_value=(website / 'site/index.html').read_bytes()):
                delivery.verify_site('appsbyonzy', website, website, 137, 'release')

    def test_cloudflare_email_protection_is_reversed_for_exact_page_checks(self):
        encoded = '2445545457465d4b4a5e5d644349454d480a474b49'
        transformed = (
            '<footer><a href="/cdn-cgi/l/email-protection#' + encoded + '">'
            '<span class="__cf_email__" data-cfemail="' + encoded + '">'
            '[email&#160;protected]</span></a></footer>'
            '<script data-cfasync="false" src="/cdn-cgi/scripts/5c5dd728/'
            'cloudflare-static/email-decode.min.js"></script>'
        ).encode()
        self.assertEqual(
            delivery.undo_cloudflare_email_protection(transformed),
            b'<footer><a href="mailto:appsbyonzy@gmail.com">appsbyonzy@gmail.com</a></footer>',
        )

    def test_openbaremap_site_verification_compares_generated_topic_pages(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            website = root / 'website'
            output = root / 'output'
            for route in ('caminos', 'islands', 'long-distance-walks', 'national-parks'):
                page = website / 'openbaremap/explore' / route / 'index.html'
                page.parent.mkdir(parents=True, exist_ok=True)
                page.write_text(route)
            for route in MAP_SET_URLS:
                page = website / 'openbaremap' / route.lstrip('/') / 'index.html'
                page.parent.mkdir(parents=True, exist_ok=True)
                page.write_text(route)
            sitemap = website / 'openbaremap/sitemap.xml'
            sitemap.write_text('<urlset/>')

            def public(url):
                if '/explore/islands/' in url:
                    return b'outdated islands page'
                if '/explore/' in url:
                    route = url.split('/explore/', 1)[1].split('/', 1)[0]
                    return (website / 'openbaremap/explore' / route / 'index.html').read_bytes()
                if '/sets/' in url:
                    route = url.split('openbaremap.com', 1)[-1].split('?', 1)[0]
                    return (website / 'openbaremap' / route.lstrip('/') / 'index.html').read_bytes()
                if '/sitemap.xml' in url:
                    return sitemap.read_bytes()
                return b'Explore over 500 maps with'

            with patch.object(delivery, 'public_bytes', side_effect=public):
                with self.assertRaisesRegex(ValueError, 'Public page differs'):
                    delivery.verify_site('openbaremap', website, output, 137, 'release')

    def test_failed_website_validation_preserves_both_public_catalogues(self):
        originals = {
            publisher.APP_CATALOGUE: b'{"regions": {"ireland": {}}, "mapVersions": {"ireland": "1"}}\n',
            publisher.WORLDWIDE_CATALOGUE: b'{"schemaVersion": 1, "regions": [{"id": "ireland"}]}\n',
        }
        with TemporaryDirectory() as temp:
            output = Path(temp)
            (output / 'app-bundles-catalog.json').write_text(json.dumps({
                'regions': {'cyclades': {}}, 'mapVersions': {'cyclades': '1'},
            }))
            (output / 'worldwide-catalog-v1.json').write_text(json.dumps({
                'schemaVersion': 1, 'regions': [{'id': 'cyclades'}],
            }))
            (output / 'release-plan.json').write_text(json.dumps({'assets': [], 'regions': {'cyclades': {}}}))

            def validate(_plan, count):
                self.assertEqual(count, 2)
                regions = json.loads((output / 'worldwide-catalog-v1.json').read_text())['regions']
                self.assertEqual([region['group']['id'] for region in regions],
                                 ['ireland-british-isles', 'mediterranean-islands'])
                raise ValueError('invalid website')

            with (
                patch.object(publisher, 'public_catalogue', side_effect=originals.__getitem__),
                patch.object(publisher, 'upload_release_assets') as upload,
                patch.object(publisher, 'publish_preview_ui') as publish_preview,
                patch.object(publisher, 'transfer_asset') as transfer,
            ):
                with self.assertRaisesRegex(ValueError, 'invalid website'):
                    publisher.publish(output, None, regions=('cyclades',), prepare_release=validate)
                upload.assert_not_called()
                publish_preview.assert_not_called()
                transfer.assert_not_called()

            backup = next((output / 'previous-catalogues').iterdir())
            for filename, key in publisher.CATALOGUES:
                self.assertEqual((backup / filename).read_bytes(), originals[key])


if __name__ == '__main__':
    unittest.main()
