#!/usr/bin/env python3
"""Stage and publish GPX downloads for every OpenBareMap route edition."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from catalogue_presentation import website_countries
from collection_delivery import (deploy_sites, git, preflight, publish_download_stats,
                                 remote_main, undo_cloudflare_email_protection)
from map_sets import (MAP_SETS, MAP_SET_URLS, member_set_links, render_map_set_pages,
                      update_member_set_links)
from openbaremap import ROOT, write
from regions import REGIONS, profile
from route_gpx import ROUTE_REGIONS, ROUTE_SETS, build, validate_gpx
from stage_map_collection import SITE_URL, area_page, source_note
from stage_us_national_parks import PUBLIC, stage_website_archive, upload_release_assets


MANIFEST = ROOT / 'distribution/route-gpx-v1.json'
ROOT_PATHS = (
    'README.md',
    'assets/natural-earth-admin-0-boundaries.geojson',
    'distribution/route-gpx-v1.json', 'distribution/r2-assets.json',
    'maintenance/permanent-ice-audit-2026-12-21.json',
    'scripts/acquire_country_boundaries.py', 'scripts/detailed_coverage_maps.py',
    'scripts/refresh_coverage_graphics.py', 'scripts/route_gpx.py',
    'scripts/publish_route_gpx.py', 'scripts/stage_map_collection.py',
    'scripts/map_sets.py', 'scripts/route_narratives.py', 'scripts/stage_us_national_parks.py',
    'tests/test_route_gpx.py', 'tests/test_collection_publication.py', 'tests/test_map_sets.py',
    'tests/test_coverage_graphics.py', 'tests/test_route_narratives.py',
    'tests/test_next_route_programme.py',
)


def update_readme_inventory(manifest):
    path = ROOT / 'README.md'
    text = path.read_text()
    replacements = (
        (r'(?<=publishes )\d+(?= individual route GPX files)',
         str(len(manifest['routes']))),
        (r'(?<=and )\d+(?= combined route-set or route-collection GPX files)',
         str(len(manifest['routeSets']))),
    )
    for pattern, value in replacements:
        text, changes = re.subn(pattern, value, text)
        if changes != 1:
            raise ValueError(f'Expected one README inventory count matching {pattern}')
    path.write_text(text)


def load_downloads(region, catalogue, garmin_manifests=None):
    garmin_manifests = garmin_manifests or ROOT / 'distribution/app-bundles-v1/garmin'
    garmin_path = garmin_manifests / region / 'manifest.json'
    if not garmin_path.is_file():
        garmin_path = ROOT / f'distribution/app-bundles-v1/garmin/{region}/manifest.json'
    if not garmin_path.is_file():
        raise ValueError(f'{region}: missing published Garmin manifest')
    return {**catalogue['regions'][region], 'garmin': json.loads(garmin_path.read_text())}


def update_sitemap(path, urls, modified=None):
    modified = modified or date.today().isoformat()
    tree = ET.parse(path)
    root = tree.getroot()
    namespace = root.tag.removesuffix('urlset')
    entries = {item.findtext(namespace + 'loc'): item for item in root}
    for url in urls:
        if url not in entries:
            entries[url] = ET.SubElement(root, namespace + 'url')
            ET.SubElement(entries[url], namespace + 'loc').text = url
        lastmod = entries[url].find(namespace + 'lastmod')
        if lastmod is None:
            lastmod = ET.SubElement(entries[url], namespace + 'lastmod')
        lastmod.text = modified
    if namespace:
        ET.register_namespace('', namespace[1:-1])
    ET.indent(tree, space='  ')
    tree.write(path, encoding='utf-8', xml_declaration=True)


def stage(output, website, worldwide, *, catalog=None, garmin_manifests=None):
    output.mkdir(parents=True, exist_ok=True)
    manifest, assets = build(output)
    write(MANIFEST, manifest)
    update_readme_inventory(manifest)
    write(output / 'release-plan.json', {'regions': {}, 'assets': assets})
    catalog = catalog or ROOT / 'distribution/app-bundles-v1/catalog.json'
    garmin_manifests = garmin_manifests or ROOT / 'distribution/app-bundles-v1/garmin'
    shutil.copyfile(catalog, output / 'app-bundles-catalog.json')
    shutil.copyfile(worldwide / 'Distribution/worldwide-catalog-v1.json', output / 'worldwide-catalog-v1.json')
    shutil.copyfile(ROOT / 'config/preview-regions.json', output / 'preview-regions.json')

    site = website / 'openbaremap'
    maps = site / 'maps'
    countries = website_countries(maps)
    catalogue = json.loads((output / 'app-bundles-catalog.json').read_text())
    for region in ROUTE_REGIONS:
        page = maps / region / 'index.html'
        page.write_text(area_page(
            region, load_downloads(region, catalogue, garmin_manifests), countries, source_note(region),
            route_gpx=manifest['routes'][region],
        ))
    set_members = {member for item in MAP_SETS for member in item['members']}
    for region in sorted(set_members):
        page = maps / region / 'index.html'
        if not page.is_file():
            raise ValueError(f'Map-set member page is missing: {region}')
        update_member_set_links(page, region)
    render_map_set_pages(site, REGIONS, countries, manifest['routeSets'])
    changed_urls = {
        f'{SITE_URL}/maps/{region}/' for region in ROUTE_REGIONS
    } | {SITE_URL + route for route in MAP_SET_URLS}
    update_sitemap(site / 'sitemap.xml', sorted(changed_urls))

    stage_website_archive(site / 'index.html', site / 'index.html', output / 'openbaremap-pages.zip')
    app_site = website / 'site/index.html'
    stage_website_archive(app_site, app_site, output / 'appsbyonzy-pages.zip')
    validate(output, website)
    print(f'Staged {len(manifest["routes"])} route GPX files and '
          f'{len(manifest["routeSets"])} complete-route GPX files.', flush=True)


def validate(output, website):
    manifest = json.loads(MANIFEST.read_text())
    plan = json.loads((output / 'release-plan.json').read_text())
    if set(manifest['routes']) != set(ROUTE_REGIONS):
        raise ValueError('Route GPX manifest differs from canonical route editions')
    if set(manifest['routeSets']) != {item['slug'] for item in ROUTE_SETS}:
        raise ValueError('Route-set GPX manifest differs from canonical route sets')
    if len(plan['assets']) != len(ROUTE_REGIONS) + len(ROUTE_SETS):
        raise ValueError('Release plan does not contain every GPX asset')
    planned = {item['key']: item for item in plan['assets']}
    for group in ('routes', 'routeSets'):
        for record in manifest[group].values():
            asset = record['asset']
            if asset['key'] not in planned or asset['url'] != PUBLIC + asset['key']:
                raise ValueError(f'GPX asset is absent from the release plan: {asset["key"]}')
            path = ROOT / planned[asset['key']]['path']
            validate_gpx(path, record)

    site = website / 'openbaremap'
    route_sections = {
        member for item in ROUTE_SETS if item['kind'] == 'Route set' and len(item['members']) > 1
        for member in item['members']
    }
    for path in (site / 'maps').glob('*/index.html'):
        page = path.read_text()
        if ('Glaciers are shown in blue' in page
                or 'permanent snow' in page.lower()
                or 'map key distinguishes glaciers from mapped permanent snowfields' in page):
            raise ValueError(f'{path.parent.name}: map page contains retired ice wording')
    for region, record in manifest['routes'].items():
        page = (site / 'maps' / region / 'index.html').read_text()
        required = ('<div class="route-narrative">', '<h3>GPX Files</h3>',
                    record['asset']['url'], 'Route information and updates',
                    'Total route length is ')
        if any(value not in page for value in required):
            raise ValueError(f'{region}: route page is missing GPX details')
        narrative = page[page.index('<div class="route-narrative">'):
                         page.index('</div>', page.index('<div class="route-narrative">'))]
        if narrative.index('Route information and updates') > narrative.index('Total route length is '):
            raise ValueError(f'{region}: route length must be the final narrative line')
        if 'Glaciers are shown' in narrative or 'permanent snow' in narrative.lower():
            raise ValueError(f'{region}: route narrative contains retired ice wording')
        section_note = 'This file contains this map section only.'
        if (section_note in page) != (region in route_sections):
            raise ValueError(f'{region}: route-section GPX wording is incorrect')
    for item in MAP_SETS:
        main_page = site / 'sets' / item['slug'] / 'index.html'
        if not main_page.is_file():
            raise ValueError(f'{item["slug"]}: map set main page is missing')
        page = main_page.read_text()
        for member in item['members']:
            member_page = site / 'maps' / member / 'index.html'
            if not member_page.is_file():
                raise ValueError(f'{item["slug"]}: member page is missing: {member}')
            expected_navigation = member_set_links(member)
            if expected_navigation not in member_page.read_text():
                raise ValueError(f'{member}: map-set navigation is missing or out of date')
        if item['slug'] in manifest['routeSets']:
            record = manifest['routeSets'][item['slug']]
            if (record['asset']['url'] not in page or '<section class="map-set-overview"' not in page
                    or 'Route information and updates' not in page or 'Total route length is ' not in page):
                raise ValueError(f'{item["slug"]}: route page is missing its combined GPX')
            overview = page[page.index('<section class="map-set-overview"'):
                            page.index('</section>', page.index('<section class="map-set-overview"'))]
            if overview.index('Route information and updates') > overview.index('Total route length is '):
                raise ValueError(f'{item["slug"]}: route-set length must end its overview')
            expected = round(sum(manifest['routes'][member]['lengthKm'] for member in item['members']), 3)
            if abs(record['lengthKm'] - expected) > .05:
                raise ValueError(f'{item["slug"]}: combined route length differs from its maps')
        elif '.gpx' in page.lower() or '<h2>GPX Files</h2>' in page:
            raise ValueError(f'{item["slug"]}: area collection must not claim a route GPX')

    sitemap = {item.text for item in ET.parse(site / 'sitemap.xml').findall('.//{*}loc')}
    expected_urls = {f'{SITE_URL}/maps/{region}/' for region in ROUTE_REGIONS}
    expected_urls |= {SITE_URL + route for route in MAP_SET_URLS}
    if not expected_urls <= sitemap:
        raise ValueError('Sitemap omits GPX page URLs')
    for archive_name, root in (('openbaremap-pages.zip', 'openbaremap'), ('appsbyonzy-pages.zip', 'site')):
        if not (output / archive_name).is_file() or not (website / root / 'index.html').is_file():
            raise ValueError(f'Missing staged Pages archive: {archive_name}')


def update_inventory(output):
    plan = json.loads((output / 'release-plan.json').read_text())
    inventory = json.loads((ROOT / 'distribution/r2-assets.json').read_text())
    assets = {item['url']: item for item in inventory['assets']}
    for item in plan['assets']:
        url = PUBLIC + item['key']
        assets[url] = {
            'path': item['path'], 'bytes': item['bytes'], 'sha256': item['sha256'], 'url': url,
        }
    inventory['assets'] = sorted(assets.values(), key=lambda item: item['url'])
    write(ROOT / 'distribution/r2-assets.json', inventory)


def verify_public(output, website):
    manifest = json.loads(MANIFEST.read_text())
    sample = [ROUTE_REGIONS[0], 'west-highland-way', ROUTE_REGIONS[-1]]
    for region in dict.fromkeys(sample):
        url = f'https://openbaremap.com/maps/{region}/?gpx-release={manifest["routes"][region]["asset"]["sha256"][:12]}'
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=45) as response:
            live = undo_cloudflare_email_protection(response.read())
        local = (website / f'openbaremap/maps/{region}/index.html').read_bytes()
        if live != local:
            raise ValueError(f'Live route page differs from staged source: {region}')
    def verify_asset(record):
        request = Request(record['asset']['url'], method='HEAD', headers={'User-Agent': 'Mozilla/5.0'})
        with urlopen(request, timeout=45) as response:
            kind = response.headers.get_content_type()
            length = int(response.headers['Content-Length'])
            disposition = response.headers.get('Content-Disposition', '')
        if kind != 'application/gpx+xml' or length != record['asset']['bytes'] or 'attachment' not in disposition:
            raise ValueError(f'Public GPX headers differ: {record["asset"]["url"]}')
    records = [*manifest['routes'].values(), *manifest['routeSets'].values()]
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(verify_asset, records))
    print('Verified public GPX files, headers and representative production pages.', flush=True)


def commit_and_push(repository, message, paths):
    git(repository, 'add', '--', *paths)
    changed = git(repository, 'diff', '--cached', '--name-only', '--', *paths)
    if changed:
        git(repository, 'commit', '--only', '-m', message, '--', *paths)
    git(repository, 'push', 'origin', 'HEAD:refs/heads/main')
    head = git(repository, 'rev-parse', 'HEAD')
    if remote_main(repository) != head:
        raise ValueError(f'{repository}: GitHub main does not match {head}')
    return head


def publish(output, website, worldwide):
    validate(output, website)
    wrangler, projects = preflight(website, worldwide, sources=False)
    upload_release_assets(output, upload_workers=8)
    update_inventory(output)
    publish_download_stats(website)
    deploy_sites(output, website, wrangler, projects)
    verify_public(output, website)

    website_paths = [
        'cloudflare/download-stats/build-catalog.py', 'cloudflare/download-stats/catalog.json',
        'cloudflare/download-stats/packages.mjs', 'cloudflare/download-stats/dashboard.mjs',
        'cloudflare/download-stats/worker.test.mjs', 'openbaremap/maps/area.css',
        'openbaremap/explore.css', 'openbaremap/index.html', 'openbaremap/sitemap.xml',
        'openbaremap/sets/index.html',
        *(f'openbaremap/maps/{region}/index.html' for region in REGIONS),
        *(f'openbaremap/maps/{region}/coverage.svg' for region in REGIONS),
        *(f'openbaremap/sets/{item["slug"]}/index.html' for item in MAP_SETS),
    ]
    message = 'Expand route GPX catalogue'
    root_head = commit_and_push(ROOT, message, ROOT_PATHS)
    site_head = commit_and_push(website, message, website_paths)
    if git(ROOT, 'status', '--short') or git(website, 'status', '--short') or git(worldwide, 'status', '--short'):
        raise ValueError('A release checkout is not clean after publication')
    print(f'Published and pushed OpenBareMap {root_head} and website {site_head}.', flush=True)


def publish_assets_only(output, website):
    """Publish GPX payloads for a coordinated map-and-website release."""
    validate(output, website)
    upload_release_assets(output, upload_workers=8)
    update_inventory(output)
    print('Published and verified route GPX assets; Pages and Git remain staged.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--website-repo', type=Path, required=True)
    parser.add_argument('--worldwide-repo', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=ROOT / 'work/route-gpx-publication')
    parser.add_argument('--catalog', type=Path,
                        default=ROOT / 'distribution/app-bundles-v1/catalog.json')
    parser.add_argument('--garmin-manifests', type=Path,
                        default=ROOT / 'distribution/app-bundles-v1/garmin')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--publish', action='store_true')
    mode.add_argument('--publish-assets-only', action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    website = args.website_repo.resolve()
    worldwide = args.worldwide_repo.resolve()
    if not output.is_relative_to(ROOT):
        parser.error('--output must be inside OpenBareMap')
    if args.publish:
        publish(output, website, worldwide)
    elif args.publish_assets_only:
        publish_assets_only(output, website)
    else:
        stage(output, website, worldwide, catalog=args.catalog.resolve(),
              garmin_manifests=args.garmin_manifests.resolve())


if __name__ == '__main__':
    main()
