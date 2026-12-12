#!/usr/bin/env python3
"""Regroup the existing OpenBareMap website using the canonical large areas."""

import argparse
from datetime import date
from html import escape
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from area_groups import area_groups
from explore_pages import render_explore_pages
from map_sets import MAP_SET_URLS, alphabetical_regions, render_map_set_pages
from catalogue_presentation import website_countries
from regions import REGIONS


REPOSITORY_LINK = (
    '<div class="region-actions map-group-repo"><a class="map-github" '
    'href="https://github.com/davidowens1513/OpenBareMap">OpenBareMap on GitHub '
    '<span aria-hidden="true">↗</span></a></div>'
)


def matching_div_end(page, opening):
    depth = 0
    for match in re.finditer(r'</?div\b[^>]*>', page[opening:], flags=re.I):
        if match.group().startswith('</'):
            depth -= 1
            if depth == 0:
                return opening + match.end()
        else:
            depth += 1
    raise ValueError('Unclosed div while regrouping the website')


def map_id(markup):
    match = re.search(r'class="map-area-link" href="/maps/([a-z0-9-]+)/"', markup)
    if not match:
        raise ValueError('Map card or directory item lacks its area-page link')
    return match.group(1)


def regroup_homepage(path):
    page = path.read_text()
    starts = list(re.finditer(r'<div id="[a-z0-9-]+" class="map-group">', page))
    if not starts:
        raise ValueError('Homepage has no map groups')
    cards = {}
    spans = []
    for start in starts:
        end = matching_div_end(page, start.start())
        spans.append((start.start(), end))
        for article in re.findall(r'<article\b.*?</article>', page[start.start():end], flags=re.S):
            region = map_id(article)
            if region in cards:
                raise ValueError(f'Duplicate homepage card: {region}')
            cards[region] = article
    if set(cards) != set(REGIONS):
        raise ValueError(f'Homepage cards differ from published maps: {set(REGIONS) ^ set(cards)}')

    groups = area_groups(include_empty=False)
    options = '\n'.join(
        f'  <option value="{group["id"]}">{escape(group["title"])}</option>'
        for group in groups
    )
    select_start = page.index('<select name="group" id="map-group">')
    select_open = page.index('>', select_start) + 1
    select_close = page.index('</select>', select_open)
    page = page[:select_open] + '\n  <option value="">Choose a map group</option>\n' + options + '\n' + page[select_close:]

    # The select replacement changes offsets, so locate the group range again.
    starts = list(re.finditer(r'<div id="[a-z0-9-]+" class="map-group">', page))
    first = starts[0].start()
    last = matching_div_end(page, starts[-1].start())
    blocks = []
    for group in groups:
        articles = ''.join(cards[region] for region in group['regions'])
        blocks.append(
            f'<div id="{group["id"]}" class="map-group"><h3>{escape(group["title"])}</h3>\n'
            f'{REPOSITORY_LINK}\n<div class="map-regions">\n{articles}</div>\n</div>'
        )
    page = page[:first] + '\n'.join(blocks) + page[last:]
    path.write_text(page)


def regroup_directory(path):
    page = path.read_text()
    page = re.sub(r'\s*<nav class="directory-jumps".*?</nav>', '', page, flags=re.S)
    start = page.index('<div class="directory">')
    end = matching_div_end(page, start)
    directory = page[start:end]
    items = {}
    for item in re.findall(r'<li><a href="[a-z0-9-]+/">.*?</a></li>', directory, flags=re.S):
        region = re.search(r'href="([a-z0-9-]+)/"', item).group(1)
        if region in items:
            raise ValueError(f'Duplicate map-directory item: {region}')
        items[region] = item
    if set(items) != set(REGIONS):
        raise ValueError(f'Map directory differs from published maps: {set(REGIONS) ^ set(items)}')
    groups = area_groups(include_empty=False)
    sections = []
    for group in groups:
        links = ''.join(
            f'\n          {items[region]}'
            for region in alphabetical_regions(group['regions'])
        )
        sections.append(
            f'      <section class="card" id="{group["id"]}"><h2>{escape(group["title"])}</h2><ul>'
            f'{links}\n      </ul></section>'
        )
    jump_links = ''.join(
        f'<a href="#{group["id"]}">{escape(group["title"])}</a>'
        for group in groups
    )
    jumps = (
        '<nav class="directory-jumps" aria-label="Jump to a map region">'
        f'<span>Jump to a region</span>{jump_links}</nav>\n    '
    )
    replacement = jumps + '<div class="directory">\n' + '\n'.join(sections) + '\n    </div>'
    path.write_text(page[:start] + replacement + page[end:])


def update_website(site):
    site = Path(site)
    regroup_homepage(site / 'index.html')
    regroup_directory(site / 'maps/index.html')
    countries = website_countries(site / 'maps')
    pages = render_explore_pages(site, REGIONS, countries)
    pages += render_map_set_pages(site, REGIONS, countries)
    sitemap = site / 'sitemap.xml'
    tree = ET.parse(sitemap)
    root = tree.getroot()
    namespace = root.tag.removesuffix('urlset')
    changed = {
        'https://openbaremap.com/',
        'https://openbaremap.com/garmin-compatibility/',
        'https://openbaremap.com/maps/',
        *(f'https://openbaremap.com/explore/{route}/' for route in (
            'caminos', 'islands', 'long-distance-walks', 'national-parks')),
        *(f'https://openbaremap.com{route}' for route in MAP_SET_URLS),
    }
    existing = {item.findtext(namespace + 'loc'): item for item in root}
    for url in changed - existing.keys():
        item = ET.SubElement(root, namespace + 'url')
        ET.SubElement(item, namespace + 'loc').text = url
        existing[url] = item
    for item in root:
        if item.findtext(namespace + 'loc') in changed:
            modified = item.find(namespace + 'lastmod')
            if modified is None:
                modified = ET.SubElement(item, namespace + 'lastmod')
            modified.text = date.today().isoformat()
    if namespace:
        ET.register_namespace('', namespace[1:-1])
    ET.indent(tree, space='  ')
    tree.write(sitemap, encoding='utf-8', xml_declaration=True)
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path, help='AppsByOnzy-Website/openbaremap directory')
    args = parser.parse_args()
    pages = update_website(args.site)
    print(f'Applied canonical area groups to the homepage, map directory and {len(pages)} Explore pages.')


if __name__ == '__main__':
    main()
