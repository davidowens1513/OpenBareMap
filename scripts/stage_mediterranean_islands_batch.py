#!/usr/bin/env python3
"""Stage or publish the twelve Mediterranean island map editions."""

from datetime import date
import json
import re

from openbaremap import ROOT
from prepare_mediterranean_islands_batch import COUNTRIES, GROUPS
from regions import MEDITERRANEAN_ISLANDS_BATCH, profile
from stage_map_collection import collection_cli
from stage_mountain_editions import preview_url


def add_rows(text, header, rows, identifiers=()):
    start = text.index(header)
    end = text.index('\n\n', start)
    table = text[start:end].splitlines()
    labels = {row.split('|')[1].strip() for row in rows}
    table = [
        line for line in table
        if line.split('|')[1].strip() not in labels
        and not any(identifier in line for identifier in identifiers)
    ]
    return text[:start] + '\n'.join([*table, *rows]) + text[end:]


def record_editions(output, regions):
    plan = json.loads((output / 'release-plan.json').read_text())
    catalogue = json.loads((output / 'app-bundles-catalog.json').read_text())
    count = len(catalogue['regions'])
    path = ROOT / 'README.md'
    text, changes = re.subn(r'(?<=available in \*\*)\d+(?= regional editions\*\*)',
                            str(count), path.read_text())
    if changes != 1:
        raise ValueError('Expected one README edition count')
    text, changes = re.subn(r'(?<=include all )\d+(?= editions\.)', str(count), text)
    if changes != 1:
        raise ValueError('Expected one README catalogue count')
    downloads, coverage, previews = [], [], []
    for region in regions:
        edition = profile(region)
        label = edition['label']
        entries = plan['regions'][region]
        links = [f'[Download]({entries[p]["url"]}) · [Instructions]({entries[p]["instructionsURL"]})'
                 for p in ('ios', 'android', 'garmin')]
        downloads.append('| ' + ' | '.join([label, *links]) + ' |')
        snapshot = date.fromisoformat(edition['sourceDate'])
        coverage.append(f'| {label} | {edition["coverage"]} | '
                        f'{snapshot.day} {snapshot:%B %Y} | {edition["gridName"]} | '
                        f'[{label}](regions/{region}/active-map.json) | {edition["garminFamilyId"]} |')
        preview = preview_url(region)
        previews.append(f'| {label} | [Open map preview]({preview}) | '
                        f'[Map key]({preview.removesuffix("index.html")}legend.html) |')
    for header, rows, identifiers in (
        ('| Region | iOS Bundle | Android Bundle | Garmin |', downloads,
         tuple(f'/OpenBareMap/{region}/' for region in regions)),
        ('| Region | Coverage |', coverage,
         tuple(f'(regions/{region}/active-map.json)' for region in regions)),
        ('| Region | Map preview | Zoomable key |', previews,
         tuple(f'/OpenBareMap/{region}/' for region in regions)),
    ):
        text = add_rows(text, header, rows, identifiers)
    path.write_text(text)
    return ['README.md']


def record_project(output):
    return record_editions(output, MEDITERRANEAN_ISLANDS_BATCH) + ['.gitignore', 'config/preview-region-groups.json',
            'garmin/map-identities.json', 'garmin/CheckRegionalBackgrounds.java',
            'scripts/regions.py', 'scripts/detailed_coverage_maps.py', 'scripts/stage_map_collection.py',
            'scripts/collection_delivery.py', 'scripts/prepare_mediterranean_islands_batch.py',
            'scripts/build_mediterranean_islands_batch.py', 'scripts/stage_mediterranean_islands_batch.py',
            *(f'regions/{region}' for region in MEDITERRANEAN_ISLANDS_BATCH),
            *(f'releases/{region}' for region in MEDITERRANEAN_ISLANDS_BATCH)]


if __name__ == '__main__':
    collection_cli(__doc__, ROOT / 'work/mediterranean-islands-publication',
                   MEDITERRANEAN_ISLANDS_BATCH, COUNTRIES, GROUPS, record_project=record_project)
