#!/usr/bin/env python3
"""Stage and validate collection releases for the standalone OpenBareMap website."""

import argparse
from collections import Counter
from datetime import date
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from area_groups import collection_groups
from catalogue_limits import (
    CATALOGUE_SIZE_LABEL,
    MAXIMUM_CATALOGUE_BYTES,
    MAXIMUM_CATALOGUE_REGIONS,
)
from detailed_coverage_maps import SPECS, coverage_svg
from catalogue_presentation import apply_catalogue_presentation, website_countries
from explore_pages import EXPLORE_ROUTES, render_explore_pages
from map_sets import (MAP_SETS, MAP_SET_URLS, alphabetical_regions, member_set_links,
                      render_map_set_pages, sets_for_member)
from openbaremap import ROOT
from package_preview_ui import grouped_options
from regions import REGIONS, profile
from route_narratives import route_link, route_narrative
from site_rails import openbaremap_footer, openbaremap_header
from stage_mountain_editions import PUBLIC, download_row, publish, stage, stage_website_archive
from stage_worldwide_trekking import merge_worldwide_catalogue


SITE_URL = 'https://openbaremap.com'
SITE_ROOTS = ('openbaremap', 'site')
PUBLIC_MAP_TOTAL = 'over 500'
APP_COUNT_PATTERNS = (
    r'(?<=Explore )(?:\d+|over (?:350|500))(?= offline hiking maps with)',
)


def preview_url(region):
    return f'{PUBLIC}OpenBareMap/{region}/{profile(region)["mapVersion"]}/preview/{region}/index.html'


def ice_note(region):
    metadata = profile(region)
    if not metadata.get('permanentIce'):
        return ''
    validation = ROOT / 'releases' / region / metadata['mapVersion'] / 'validation.json'
    if validation.is_file():
        counts = json.loads(validation.read_text()).get('permanentIceSourceCounts')
        if counts and not any(counts.values()):
            return ''
    return '<p>Glaciers are shown in blue. The map key includes a separate symbol for permanent snowfields.</p>'


def card(region, entries, countries):
    metadata = profile(region)
    links = ''.join(
        download_row(label, entries[platform]['url'], entries[platform]['instructionsURL'])
        for platform, label in (('ios', 'iOS'), ('android', 'Android'), ('garmin', 'Garmin'))
    )
    return (
        f'<article id="map-{region}"><h3>{escape(metadata["label"])} · {escape(countries[region])}</h3>'
        f'<p>{escape(metadata["coverage"])}</p>{ice_note(region)}'
        f'<p class="tool-subtitle">Version {metadata["mapVersion"]} · mobile build r3 / '
        f'Garmin build {metadata["garminPackageRevision"]}</p>'
        f'<div class="region-actions"><div class="preview-action"><a href="{preview_url(region)}">'
        f'Preview <span aria-hidden="true">↗</span></a> <span aria-hidden="true">|</span> '
        f'<a class="map-area-link" href="/maps/{region}/">{escape(metadata["label"])} map details</a>'
        f'</div>{links}</div></article>'
    )


def matching_div_close(page, opening):
    depth = 0
    for match in re.finditer(r'</?div\b[^>]*>', page[opening:], flags=re.I):
        if match.group().startswith('</'):
            depth -= 1
            if depth == 0:
                return opening + match.start()
        else:
            depth += 1
    raise ValueError('Unclosed map region grid')


def render_homepage(website, entries, countries, groups, count):
    page = website.read_text()
    for region in entries:
        page = re.sub(rf'<article id="map-{re.escape(region)}">.*?</article>', '', page, flags=re.S)
    for group, (_label, regions) in groups.items():
        start = page.index(f'<div id="{group}"')
        group_end = matching_div_close(page, start)
        grid_start = page.find('<div class="map-regions">', start, group_end)
        if grid_start == -1:
            raise ValueError(f'Missing map card grid: {group}')
        grid_end = matching_div_close(page, grid_start)
        cards = ''.join(card(region, entries[region], countries) for region in regions)
        page = page[:grid_end] + cards + page[grid_end:]
    return update_counts(
        page, PUBLIC_MAP_TOTAL,
        r'(?<=Explore )(?:\d+|over (?:350|500))(?= maps with)',
    )


def update_counts(page, count, *patterns):
    for pattern in patterns:
        page, changes = re.subn(pattern, str(count), page)
        if changes != 1:
            raise ValueError(f'Expected one edition count matching {pattern}')
    return page


def format_megabytes(value):
    return f'{value / 1_000_000:,.0f} MB'


def area_page(region, entries, countries, attribution, *, catalogue_deferred=False, route_gpx=None):
    metadata = profile(region)
    label = escape(metadata['label'])
    country = escape(countries[region])
    coverage = escape(metadata['coverage'])
    preview = preview_url(region)
    garmin = entries['garmin']
    ios = entries['ios']
    android = entries['android']
    app_download = (
        '<article class="card"><h3>BareGPS Worldwide catalogue</h3>'
        '<p><strong>In-app listing pending.</strong> This new map is available for Garmin and as '
        'developer bundles now, but it is not yet present in the live BareGPS Worldwide catalogue. '
        'It will appear after the compatible iPhone, iPad and Android releases are live.</p>'
        '<p><a href="https://baregps.com/apps/worldwide/">Find BareGPS Worldwide</a> · '
        '<a href="https://baregps.com/apps/worldwide/setup/#iphone">iPhone setup guide</a> · '
        '<a href="https://baregps.com/apps/worldwide/setup/#android">Android setup guide</a></p></article>'
        if catalogue_deferred else
        f'<article class="card"><h3>BareGPS Worldwide for iPhone and Android.</h3><ol>'
        f'<li>Open <strong>Settings</strong> in BareGPS Worldwide.</li>'
        f'<li>Open <strong>OpenBareMap Downloads</strong> and select <strong>{label}</strong> · '
        f'{format_megabytes(ios["bytes"])}.</li><li>Download the region in the app over Wi-Fi.</li>'
        f'</ol><p><a href="https://baregps.com/apps/worldwide/">Find BareGPS Worldwide</a> · '
        f'<a href="https://baregps.com/apps/worldwide/setup/#iphone">iPhone setup guide</a> · '
        f'<a href="https://baregps.com/apps/worldwide/setup/#android">Android setup guide</a></p></article>'
    )
    memberships = member_set_links(region)
    memberships_line = f'\n        {memberships}' if memberships else ''
    route_length = ''
    route_copy = f'<p class="extra">{coverage}</p>{ice_note(region)}'
    gpx_card = ''
    if route_gpx:
        from route_gpx import display_length, format_size
        memberships = sets_for_member(region)
        family = memberships[0].get('slug') if memberships else None
        is_section = any(item['kind'] == 'Route set' and len(item['members']) > 1
                         for item in memberships)
        narrative = escape(route_narrative(
            region, family=family, section=is_section, metadata=metadata,
        ))
        source = route_link(region, family)
        source_link = (
            f'<p class="route-source"><a href="{escape(source, quote=True)}">'
            'Route information and updates</a></p>' if source else ''
        )
        route_length = (
            f'<p class="route-length">Total route length is '
            f'{display_length(route_gpx["lengthKm"])} km.</p>'
        )
        route_copy = f'<div class="route-narrative"><p class="extra">{narrative}</p>{source_link}{route_length}</div>'
        asset = route_gpx['asset']
        section_note = (
            ' This file contains this map section only.'
            if any(item['kind'] == 'Route set' and len(item['members']) > 1
                   for item in sets_for_member(region)) else ''
        )
        gpx_card = (
            '<article class="card gpx-card"><h3>GPX Files</h3>'
            f'<p><a href="{escape(asset["url"], quote=True)}">Download bare .gpx file for '
            f'{escape(route_gpx["title"])}</a> · {format_size(asset["bytes"])}</p>'
            f'<p class="gpx-note">Route line only; no offline map data.{section_note}</p></article>'
        )
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Free offline OpenBareMap for {label}. {coverage}">
  <meta name="theme-color" content="#f7f8f2">
  <link rel="canonical" href="{SITE_URL}/maps/{region}/">
  <link rel="stylesheet" href="../area.css?v=20261214-route-narratives">
  <title>{label} Offline Hiking Map for Garmin &amp; BareGPS | OpenBareMap</title>
</head>
<body>
{openbaremap_header('maps')}
  <main class="wrap" id="main">
    <div class="hero">
      <section aria-labelledby="page-title">
        <p class="eyebrow">OpenBareMap · {country}</p>
        <h1 id="page-title">{label} offline hiking map</h1>
        <p class="lede">Free offline topographic mapping for BareGPS Worldwide and compatible <strong>Garmin</strong> devices. <a class="garmin-compatibility-link" href="/garmin-compatibility/">Garmin device compatibility</a></p>
        <p class="version">Version {metadata['mapVersion']} · mobile build r3 / Garmin build {metadata['garminPackageRevision']}</p>
        <div class="hero-actions"><a class="button" href="#download">Get the offline map</a><a href="{preview}">Explore this map online</a></div>{memberships_line}
      </section>
      <section class="hero-coverage" aria-labelledby="coverage-title">
        <h2 id="coverage-title">Map coverage and detail</h2>
        <figure class="map-frame"><a href="{preview}" aria-label="Open the interactive {label} map" class="coverage-preview-link"><img src="coverage.svg" width="840" height="498" alt="Published OpenBareMap coverage for {label} · {country}"><span class="preview-prompt">Open full map preview</span></a><figcaption>Published mobile map footprint · {escape(attribution)}</figcaption></figure>
        {route_copy}
      </section>
    </div>
    <section class="section" id="download" aria-labelledby="download-title">
      <h2 id="download-title">Get the offline map</h2>
      <div class="platforms">
        <article class="card"><h3>Garmin</h3><p><a href="{escape(garmin['url'], quote=True)}">Download Garmin map</a> · {format_megabytes(garmin['bytes'])} (.img)</p><ol><li>Check that your Garmin accepts custom <code>.img</code> maps.</li><li>Copy the downloaded file to the Garmin map folder specified for your device.</li><li>Safely disconnect the device, then enable the region in its map settings.</li></ol><p><a href="{escape(garmin['instructionsURL'], quote=True)}">Full Garmin installation instructions</a> · <a href="/install/#garmin">Garmin setup guide</a></p></article>
        {app_download}
      </div>
      {gpx_card}
      <details class="card developers"><summary>iOS and Android bundles for app developers</summary><ul><li><a href="{escape(ios['url'], quote=True)}">Download iOS bundle</a> · {format_megabytes(ios['bytes'])} · <a href="{escape(ios['instructionsURL'], quote=True)}">iOS bundle instructions</a></li><li><a href="{escape(android['url'], quote=True)}">Download Android bundle</a> · {format_megabytes(android['bytes'])} · <a href="{escape(android['instructionsURL'], quote=True)}">Android bundle instructions</a></li></ul></details>
    </section>
  </main>
{openbaremap_footer('map')}
</body>
</html>
'''


def update_directory(path, countries, groups):
    page = path.read_text()
    page = re.sub(r'\s*<nav class="directory-jumps".*?</nav>', '', page, flags=re.S)
    directory_start = page.index('<div class="directory">')
    jump_links = ''.join(
        f'<a href="#{group}">{escape(label)}</a>'
        for group, (label, _regions) in groups.items()
    )
    jumps = (
        '<nav class="directory-jumps" aria-label="Jump to a map region">'
        f'<span>Jump to a region</span>{jump_links}</nav>\n    '
    )
    page = page[:directory_start] + jumps + page[directory_start:]
    for group, (label, regions) in groups.items():
        regions = alphabetical_regions(regions)
        for region in regions:
            page = re.sub(rf'\s*<li><a href="{re.escape(region)}/">.*?</a></li>', '', page)
        pattern = re.compile(
            rf'(<section class="card")(?: id="[^"]+")?(><h2>{re.escape(escape(label))}</h2><ul>)'
            rf'(.*?)(\s*</ul></section>)', re.S
        )
        match = pattern.search(page)
        if not match:
            raise ValueError(f'Missing map directory group: {group}')
        links = ''.join(
            f'\n          <li><a href="{region}/">{escape(profile(region)["label"])} · {escape(countries[region])}</a></li>'
            for region in regions
        )
        page = (
            page[:match.start()] + match.group(1) + f' id="{group}"' + match.group(2)
            + match.group(3) + links + match.group(4) + page[match.end():]
        )
    path.write_text(page)


def source_note(region):
    lock = ROOT / 'regions' / region / 'sources.lock.json'
    record = json.loads(lock.read_text()) if lock.exists() else {}
    notes = ['© OpenStreetMap contributors']
    ice = record.get('permanentIce')
    if ice and ice.get('attribution'):
        notes.append(ice['attribution'])
    boundary = ROOT / 'regions' / region / 'boundary-source.json'
    if boundary.exists():
        for source in json.loads(boundary.read_text()).get('sources', []):
            attribution = source.get('attribution')
            if attribution == 'OpenStreetMap contributors, ODbL':
                notes[0] = '© OpenStreetMap contributors, ODbL'
            elif attribution and attribution not in notes:
                notes.append(attribution)
    return ' · '.join(notes)


def update_sitemap(path, regions, lastmod=None):
    tree = ET.parse(path)
    root = tree.getroot()
    namespace = root.tag.removesuffix('urlset')
    existing = {item.findtext(namespace + 'loc'): item for item in root}
    modified = lastmod or date.today().isoformat()
    for route in EXPLORE_ROUTES:
        url = f'{SITE_URL}/explore/{route}/'
        if url not in existing:
            existing[url] = ET.SubElement(root, namespace + 'url')
            ET.SubElement(existing[url], namespace + 'loc').text = url
        item = existing[url].find(namespace + 'lastmod')
        if item is None:
            item = ET.SubElement(existing[url], namespace + 'lastmod')
        item.text = modified
    for route in MAP_SET_URLS:
        url = SITE_URL + route
        if url not in existing:
            existing[url] = ET.SubElement(root, namespace + 'url')
            ET.SubElement(existing[url], namespace + 'loc').text = url
        item = existing[url].find(namespace + 'lastmod')
        if item is None:
            item = ET.SubElement(existing[url], namespace + 'lastmod')
        item.text = modified
    for region in regions:
        url = f'{SITE_URL}/maps/{region}/'
        if url not in existing:
            existing[url] = ET.SubElement(root, namespace + 'url')
            ET.SubElement(existing[url], namespace + 'loc').text = url
        item = existing[url].find(namespace + 'lastmod')
        if item is None:
            item = ET.SubElement(existing[url], namespace + 'lastmod')
        item.text = modified
    if namespace:
        ET.register_namespace('', namespace[1:-1])
    ET.indent(tree, space='  ')
    tree.write(path, encoding='utf-8', xml_declaration=True)


class PageLinks(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.anchor = None
        self.coverage_previews = []
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('a', 'link', 'img', 'script'):
            self.links.append(attrs)
        if tag == 'a':
            self.anchor = attrs.get('href')
        if tag == 'img' and attrs.get('src') == 'coverage.svg':
            self.coverage_previews.append(self.anchor)

    def handle_endtag(self, tag):
        if tag == 'a':
            self.anchor = None


def validate_coverage_graphic(path):
    graphic = ET.parse(path).getroot()
    if graphic.tag.rsplit('}', 1)[-1] != 'svg':
        raise ValueError(f'{path}: expected an SVG coverage graphic')
    labels = {''.join(node.itertext()).strip() for node in graphic.findall('.//{*}text')}
    context = {label for label in labels if label and label not in {'N', 'Map coverage'}
               and not label.startswith('Published map coverage') and not label.endswith(' km')}
    if len(context) < 2:
        raise ValueError(f'{path.parent.name}: coverage graphic needs at least two geographic labels')


def require_ids(label, actual, expected):
    counts = Counter(actual)
    missing = sorted(expected - counts.keys())
    extra = sorted(counts.keys() - expected)
    duplicates = sorted(region for region, count in counts.items() if count > 1)
    if missing or extra or duplicates:
        raise ValueError(f'{label} differs: missing={missing}, extra={extra}, duplicates={duplicates}')


def validate_release(output, website):
    app = json.loads((output / 'app-bundles-catalog.json').read_text())['regions']
    worldwide_path = output / 'worldwide-catalog-v1.json'
    worldwide = json.loads(worldwide_path.read_text())
    previews = json.loads((output / 'preview-regions.json').read_text())
    plan = json.loads((output / 'release-plan.json').read_text())
    staged = plan['regions']
    expected = set(app)
    if not expected or not staged.keys() <= expected:
        raise ValueError('The app-bundle catalogue omits planned map editions')
    if worldwide_path.stat().st_size > MAXIMUM_CATALOGUE_BYTES:
        raise ValueError(f'Worldwide catalogue exceeds the {CATALOGUE_SIZE_LABEL} limit')
    if worldwide.get('schemaVersion') != 1 or len(expected) > MAXIMUM_CATALOGUE_REGIONS:
        raise ValueError(
            f'Worldwide catalogue requires schema version 1 and at most '
            f'{MAXIMUM_CATALOGUE_REGIONS:,} editions'
        )
    require_ids('Worldwide catalogue', (entry['id'] for entry in worldwide['regions']), expected)
    require_ids('Preview selector', (entry['id'] for entry in previews), expected)
    grouped_options(previews, None)
    site = website / 'openbaremap'
    directory = site / 'maps'
    homepage_links = PageLinks(site / 'index.html').links
    require_ids('Map cards', (link['href'].removeprefix('/maps/').rstrip('/') for link in homepage_links
                             if 'map-area-link' in link.get('class', '').split()), expected)
    directory_links = PageLinks(directory / 'index.html').links
    require_ids('Map directory', (link['href'].rstrip('/') for link in directory_links
                                 if re.fullmatch(r'[a-z0-9-]+/', link.get('href', ''))), expected)
    require_ids('Area pages', (p.parent.name for p in directory.glob('*/index.html')), expected)
    sitemap = [item.text for item in ET.parse(site / 'sitemap.xml').findall('.//{*}loc')]
    require_ids('OpenBareMap sitemap', sitemap, {
        f'{SITE_URL}/', f'{SITE_URL}/maps/', f'{SITE_URL}/install/',
        f'{SITE_URL}/garmin-compatibility/',
        *(f'{SITE_URL}/explore/{route}/' for route in EXPLORE_ROUTES),
        *(SITE_URL + route for route in MAP_SET_URLS),
        *(f'{SITE_URL}/maps/{region}/' for region in expected),
    })
    old_sitemap = ET.parse(website / 'site/sitemap.xml')
    if any(urlsplit(item.text).path.startswith('/maps') for item in old_sitemap.findall('.//{*}loc')):
        raise ValueError('Map entries still appear in the Apps by Onzy sitemap')
    preview_urls = {entry['id']: entry['url'] for entry in previews}
    asset_urls = {PUBLIC + asset['key'] for asset in plan['assets']}
    for page in [*site.rglob('*.html'), website / 'site/index.html']:
        root = site if page.is_relative_to(site) else website / 'site'
        for link in PageLinks(page).links:
            value = link.get('href') or link.get('src')
            if not value:
                continue
            url = urlsplit(value)
            if url.scheme or url.netloc or not url.path:
                continue
            target = root / url.path.lstrip('/') if url.path.startswith('/') else page.parent / url.path
            if target.is_dir():
                target /= 'index.html'
            if not target.is_file():
                raise ValueError(f'{page.relative_to(website)}: missing local link {value}')
    for region in sorted(expected):
        path = directory / region
        page = PageLinks(path / 'index.html')
        links = page.links
        canonical = [link['href'] for link in links if link.get('rel') == 'canonical']
        if canonical != [f'{SITE_URL}/maps/{region}/']:
            raise ValueError(f'{region}: wrong canonical URL')
        if not (path / 'coverage.svg').is_file():
            raise ValueError(f'{region}: coverage.svg is missing')
        if region not in staged:
            continue
        validate_coverage_graphic(path / 'coverage.svg')
        if page.coverage_previews != [preview_urls[region]]:
            raise ValueError(f'{region}: coverage graphic must link to the interactive preview')
        hrefs = {link.get('href') for link in links}
        required = {preview_urls[region]}
        for platform in ('ios', 'android', 'garmin'):
            required.update(staged[region][platform][field] for field in ('url', 'instructionsURL'))
        if not required <= asset_urls:
            raise ValueError(f'{region}: release plan omits download or preview assets')
        if not required <= hrefs:
            raise ValueError(f'{region}: area page omits release download or preview links')
    return len(expected)


def stage_websites(output, website, entries, countries, groups, count, *, refresh_coverage=(),
                   defer_app_catalogues=False):
    countries = {**website_countries(website / 'openbaremap/maps'), **countries}
    with TemporaryDirectory(prefix='website-', dir=output) as directory:
        prepared = Path(directory)
        # Use tracked files so Finder duplicates and unrelated local files cannot enter either ZIP.
        tracked = subprocess.check_output(['git', '-C', str(website), 'ls-files', '-z', '--', *SITE_ROOTS])
        for name in tracked.split(b'\0'):
            if name:
                relative = Path(name.decode())
                source = website / relative
                target = prepared / relative
                if source.is_symlink() or not source.is_file():
                    raise ValueError(f'Missing or unsupported website source: {source}')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)

        standalone = prepared / 'openbaremap'
        homepage = standalone / 'index.html'
        apps = prepared / 'site/index.html'
        homepage.write_text(render_homepage(homepage, entries, countries, groups, count))
        apps.write_text(update_counts(apps.read_text(), PUBLIC_MAP_TOTAL, *APP_COUNT_PATTERNS))
        maps = standalone / 'maps'
        changed = [homepage, apps, maps / 'index.html', standalone / 'sitemap.xml']
        for region, downloads in entries.items():
            destination = maps / region
            destination.mkdir(parents=True, exist_ok=True)
            page = destination / 'index.html'
            page.write_text(area_page(
                region, downloads, countries, source_note(region),
                catalogue_deferred=defer_app_catalogues,
            ))
            coverage = destination / 'coverage.svg'
            if region in refresh_coverage:
                coverage.write_text(coverage_svg(region))
            elif not coverage.exists():
                supplied = website / coverage.relative_to(prepared)
                if supplied.is_file() and not supplied.is_symlink():
                    shutil.copyfile(supplied, coverage)
                elif region in SPECS:
                    coverage.write_text(coverage_svg(region))
                else:
                    raise ValueError(f'{region}: add a contextual coverage graphic or a renderer specification')
            changed += [page, coverage]
        # Existing set-member pages retain their published download metadata,
        # but receive the same generated backlink as newly released pages.
        set_members = {region for item in MAP_SETS for region in item['members']}
        for region in sorted(set_members):
            page = maps / region / 'index.html'
            if not page.is_file():
                raise ValueError(f'Map-set member page is missing: {region}')
            source = page.read_text()
            source = re.sub(
                r'\s*<!-- map-memberships:start -->.*?<!-- map-memberships:end -->',
                '', source, flags=re.S,
            )
            source = re.sub(
                r'href="\.\./area\.css(?:\?[^\"]*)?"',
                'href="../area.css?v=20261208-map-set-links"', source,
            )
            marker = '</div>'
            hero = source.find('<div class="hero-actions">')
            if hero == -1:
                raise ValueError(f'Map-set member page lacks hero actions: {region}')
            closing = source.find(marker, hero)
            if closing == -1:
                raise ValueError(f'Map-set member page has unclosed hero actions: {region}')
            closing += len(marker)
            source = source[:closing] + '\n        ' + member_set_links(region) + source[closing:]
            page.write_text(source)
            changed.append(page)
        update_directory(maps / 'index.html', countries, collection_groups(REGIONS))
        changed += render_explore_pages(standalone, REGIONS, countries)
        changed += render_map_set_pages(standalone, REGIONS, countries)
        update_sitemap(standalone / 'sitemap.xml', entries)
        validate_release(output, prepared)
        archives = [('openbaremap', 'openbaremap-pages.zip'), ('site', 'appsbyonzy-pages.zip')]
        for root, name in archives:
            index = prepared / root / 'index.html'
            stage_website_archive(index, index, prepared / name)
        for _, name in archives:
            (prepared / name).replace(output / name)
        for path in changed:
            target = website / path.relative_to(prepared)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)


def validate_pages_archives(output, website, regions):
    pages = [
        'index.html', 'maps/index.html', 'sitemap.xml',
        *(f'explore/{route}/index.html' for route in EXPLORE_ROUTES),
        *(route.lstrip('/') + 'index.html' for route in MAP_SET_URLS),
        *(f'maps/{region}/{filename}' for region in regions for filename in ('index.html', 'coverage.svg')),
    ]
    for name, root, paths in (('openbaremap', 'openbaremap', pages), ('appsbyonzy', 'site', ['index.html'])):
        archive_path = output / f'{name}-pages.zip'
        with ZipFile(archive_path) as archive:
            listed = set(archive.namelist())
            for path in paths:
                if path not in listed or archive.read(path) != (website / root / path).read_bytes():
                    raise ValueError(f'{archive_path}: {path} differs from the reviewed site. Rerun staging.')


def collection_cli(description, output, regions, countries, groups, *, refresh_coverage=(),
                   record_project=None, record_staged_project=False):
    # Historical release scripts supplied partial grouping dictionaries. The
    # canonical configuration is now authoritative for every publication.
    groups = collection_groups(regions)
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--website-repo', type=Path, required=True,
                        help='AppsByOnzy-Website checkout containing openbaremap/ and site/')
    parser.add_argument('--worldwide', type=Path, help='Existing Worldwide catalogue or a staging copy')
    parser.add_argument('--worldwide-repo', type=Path, help='BareGPS Worldwide release checkout')
    parser.add_argument('--git-with-desktop', action='store_true',
                        help='With --publish-release, prepare all Git changes for GitHub Desktop')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--preflight', action='store_true', help='Check network and credentials before acquiring inputs')
    mode.add_argument('--publish-assets', action='store_true', help='Publish downloads and catalogues only')
    mode.add_argument('--publish-release', action='store_true', help='Publish the reviewed collection, deploy Pages and push Git')
    mode.add_argument('--publish-web-only', action='store_true',
                      help='Publish downloads and Pages while leaving both live app catalogues unchanged')
    parser.add_argument('--defer-app-catalogues', action='store_true',
                        help='Mark staged area pages as unavailable in the live BareGPS catalogue')
    args = parser.parse_args()
    if args.git_with_desktop and not args.publish_release:
        parser.error('--git-with-desktop requires --publish-release')
    website = args.website_repo.resolve()
    worldwide_repo = args.worldwide_repo.resolve() if args.worldwide_repo else None
    if (args.preflight or args.publish_release or args.publish_web_only) and not worldwide_repo:
        parser.error('--preflight and publication modes require --worldwide-repo')
    worldwide_catalogue = args.worldwide
    if worldwide_catalogue is None and worldwide_repo:
        worldwide_catalogue = worldwide_repo / 'Distribution/worldwide-catalog-v1.json'
    if worldwide_catalogue is None or not worldwide_catalogue.is_file():
        parser.error('Provide an existing Worldwide catalogue with --worldwide or --worldwide-repo')
    if not all((website / root / 'index.html').is_file() for root in SITE_ROOTS):
        parser.error('--website-repo must contain openbaremap/index.html and site/index.html')

    def prepare(plan, count):
        apply_catalogue_presentation(output / 'worldwide-catalog-v1.json', countries)
        stage_websites(output, website, plan['regions'], countries, groups, count,
                       refresh_coverage=refresh_coverage,
                       defer_app_catalogues=args.defer_app_catalogues or args.publish_web_only)

    def publish_assets(*, publish_catalogues=True):
        manifests = {f'../{region}-release/preview/manifest.json': f'{region}-manifest.json'
                     for region in regions}
        publish(output, None, regions=regions, render_homepage=None, prepare_release=prepare,
                preview_manifests=manifests, upload_workers=6,
                publish_catalogues=publish_catalogues)

    if args.preflight or args.publish_release or args.publish_web_only:
        from collection_delivery import (assets_already_published, deploy_sites, phase, preflight,
                                         publish_download_stats, record_and_push, record_and_push_web_only,
                                         record_worldwide, verify_catalogues, verify_catalogues_unchanged,
                                         web_assets_already_published)
        if args.publish_release or args.publish_web_only:
            plan = json.loads((output / 'release-plan.json').read_text())
            require_ids('Staged collection', plan['regions'].keys(), set(regions))
            validate_release(output, website)
            validate_pages_archives(output, website, regions)
        wrangler, projects = preflight(website, worldwide_repo, sources=args.preflight)
        if args.preflight:
            return
        if args.publish_web_only:
            if not web_assets_already_published(output):
                phase('Publish Cloudflare R2 map assets with app catalogues deferred',
                      lambda: publish_assets(publish_catalogues=False))
            phase('Verify live app catalogues remained unchanged',
                  verify_catalogues_unchanged, output)
        else:
            if not assets_already_published(output):
                phase('Publish Cloudflare R2 assets and catalogues', publish_assets)
            phase('Verify live download catalogues', verify_catalogues, output)
        phase('Refresh download statistics and website snapshots', publish_download_stats, website)
        phase('Deploy and verify production Pages', deploy_sites, output, website, wrangler, projects)
        project_paths = phase('Update the OpenBareMap README and release records', record_project, output) if record_project else []
        if args.publish_web_only:
            phase('Record and push the website-only map release', record_and_push_web_only,
                  output, website, regions, project_paths)
        elif args.git_with_desktop:
            phase('Prepare the published Worldwide catalogue for GitHub Desktop', record_worldwide, output, worldwide_repo)
            print('Commit and push the release changes in the three checkouts using GitHub Desktop.')
        else:
            phase('Record and push the published release', record_and_push, output, website, worldwide_repo, regions, project_paths)
    elif args.publish_assets:
        publish_assets()
    else:
        output.mkdir(parents=True, exist_ok=True)
        stage(output, None, regions=regions, render=None,
              archive='appsbyonzy-pages.zip', version_garmin=True)
        merge_worldwide_catalogue(output / 'worldwide-catalog-v1.json', worldwide_catalogue, regions=regions)
        plan = json.loads((output / 'release-plan.json').read_text())
        count = len(json.loads((output / 'app-bundles-catalog.json').read_text())['regions'])
        prepare(plan, count)
        if record_staged_project:
            record_project(output)
    if args.worldwide and not args.publish_release:
        shutil.copyfile(output / 'worldwide-catalog-v1.json', args.worldwide)
    print(f'Verified Pages archives: {output / "openbaremap-pages.zip"} and {output / "appsbyonzy-pages.zip"}')
