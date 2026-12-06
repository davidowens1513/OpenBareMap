#!/usr/bin/env python3
"""Refresh the Ireland 2.0.2 links and cache revision in both map websites."""
import argparse
import json
from pathlib import Path


VERSION = '2.0.2'
WEBSITE_BUILD = '20261206-ireland-202'
PREVIEW_BUILD = '20261206-ireland-v3'


def replacements(text):
    return (text
            .replace('Version 2.0.0 · mobile build r3 / Garmin build 2.0.1-trail-detail-r1',
                     'Version 2.0.2 · mobile build r4 / Garmin build 2.0.2')
            .replace('OpenBareMap/ireland/2.0.0/', 'OpenBareMap/ireland/2.0.2/')
            .replace('OpenBareMap-Ireland.img?v=2.0.1-trail-detail-r1',
                     'OpenBareMap-Ireland.img?v=2.0.2')
            .replace('ui=20261106-regions-v2', 'ui=' + PREVIEW_BUILD))


def update_card(path):
    text = path.read_text()
    marker = '<h3>Ireland</h3>'
    if marker not in text:
        return
    middle = text.index(marker)
    start = text.rfind('<article', 0, middle)
    end = text.index('</article>', middle) + len('</article>')
    card = replacements(text[start:end])
    card = card.replace(
        'The whole island, including Northern Ireland and offshore islands.',
        'The whole island, including Northern Ireland and offshore islands, with 55 National Trails and Ways outlined.')
    path.write_text(text[:start] + card + text[end:])


def main(website):
    update_card(website / 'openbaremap/index.html')
    update_card(website / 'site/index.html')

    details = website / 'openbaremap/maps/ireland/index.html'
    text = replacements(details.read_text())
    text = text.replace(
        'Free offline topographic mapping for compatible Garmin devices and BareGPS Worldwide.',
        'Free offline topographic mapping with 55 National Trails and Ways for compatible Garmin devices and BareGPS Worldwide.')
    details.write_text(text)

    openbaremap = website / 'openbaremap/index.html'
    text = openbaremap.read_text().replace(
        '/home.css?v=20261206-explore-four', '/home.css?v=' + WEBSITE_BUILD)
    openbaremap.write_text(text)
    apps = website / 'site/index.html'
    text = apps.read_text().replace(
        '/assets/projects.css?v=20261203-green-actions',
        '/assets/projects.css?v=' + WEBSITE_BUILD)
    apps.write_text(text)

    stats = website / 'cloudflare/download-stats/catalog.json'
    catalogue = json.loads(stats.read_text())
    ireland = catalogue['ireland']['packages']
    catalogue['ireland']['packages'] = [
        item.replace('/OpenBareMap/ireland/2.0.0/', '/OpenBareMap/ireland/2.0.2/')
        for item in ireland
    ]
    stats.write_text(json.dumps(catalogue, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('website', type=Path)
    args = parser.parse_args()
    main(args.website.resolve())
