#!/usr/bin/env python3
"""Apply the sortable route-stage naming rule to published map profiles."""

import json
import re
import unicodedata

from map_sets import MAP_SETS_BY_SLUG
from openbaremap import ROOT, write


ROUTE_SETS = (
    'transcaucasian-trail',
    'continental-divide-trail',
    'via-alpina-red-trail',
    'wales-coast-path',
    'arizona-trail',
    'pacific-northwest-trail',
    'heysen-trail',
)
COLLECTION = 'new-zealand-great-walks'

ST_OLAV_GROUPS = (
    ('Gudbrandsdalsleden', (0, 1, 2)),
    ('St. Olavsleden', (3, 4, 5)),
    ('Østerdalsleden', (8, 9)),
)


def stage_detail(set_title, label, index, total):
    desired = f'{set_title} {index}/{total}'
    if label.startswith(desired):
        return label[len(desired):].strip()
    label = re.sub(rf'^({re.escape(set_title)}|TCT) \[?{index}/{total}\]?\s*', '', label)
    label = re.sub(rf'\s*\[{index}/{total}\]$', '', label)
    if set_title == 'Heysen Trail':
        label = re.sub(r'^Heysen Trail\s+', '', label)
    return label.strip()


def bundle_name(label):
    label = label.translate(str.maketrans({'Ø': 'O', 'ø': 'o', '–': '-'}))
    ascii_label = unicodedata.normalize('NFKD', label).encode('ascii', 'ignore').decode()
    ascii_label = ascii_label.replace('/', '-of-').replace('&', 'and')
    return re.sub(r'[^A-Za-z0-9]+', '-', ascii_label).strip('-')


def update_profile(region, label, *, bundle_filename=None, revise_garmin=False):
    path = ROOT / 'regions' / region / 'region.json'
    metadata = json.loads(path.read_text())
    old_label = metadata['label']
    metadata['label'] = label
    metadata['name'] = f'OpenBareMap {label}'
    if metadata.get('routeOverlayLabel') == old_label:
        metadata['routeOverlayLabel'] = label
    if 'island' in metadata.get('destinationLabels', {}):
        metadata['destinationLabels']['island'] = label
    if bundle_filename:
        metadata['appBundleName'] = bundle_filename
    if revise_garmin:
        filename_name = bundle_filename or bundle_name(label)
        metadata['garminName'] = f'OpenBareMap {label}'[:50]
        metadata['garminFilename'] = f'OpenBareMap-{filename_name}.img'
        revision = metadata['garminPackageRevision']
        if revision.endswith('-r1'):
            metadata['garminPackageRevision'] = revision[:-1] + '2'
    write(path, metadata)


def main():
    labels = {}
    for slug in ROUTE_SETS:
        item = MAP_SETS_BY_SLUG[slug]
        total = len(item['members'])
        for index, region in enumerate(item['members'], 1):
            metadata = json.loads((ROOT / 'regions' / region / 'region.json').read_text())
            detail = stage_detail(item['title'], metadata['label'], index, total)
            label = f'{item["title"]} {index}/{total}' + (f' {detail}' if detail else '')
            update_profile(region, label)
            labels[region] = label

    st_olav = MAP_SETS_BY_SLUG['st-olav-ways']
    grouped = {member: (title, offset + 1, len(indexes))
               for title, indexes in ST_OLAV_GROUPS
               for offset, member in enumerate(indexes)}
    for member, region in enumerate(st_olav['members']):
        metadata = json.loads((ROOT / 'regions' / region / 'region.json').read_text())
        base = re.sub(r'\s*\[\d+/13\]$', '', metadata['label']).strip()
        if member in grouped:
            title, index, total = grouped[member]
            detail = base.removeprefix(title).strip()
            detail = re.sub(rf'^(?:{index}/{total}\s+)+', '', detail)
            label = f'{title} {index}/{total} {detail}'
        else:
            label = base
        update_profile(region, label, bundle_filename=bundle_name(label), revise_garmin=True)
        labels[region] = label

    collection = MAP_SETS_BY_SLUG[COLLECTION]
    total = len(collection['members'])
    for index, region in enumerate(collection['members'], 1):
        metadata = json.loads((ROOT / 'regions' / region / 'region.json').read_text())
        label = re.sub(rf'\s*\[{index}/{total}\]$', '', metadata['label']).strip()
        update_profile(region, label, bundle_filename=bundle_name(label), revise_garmin=True)
        labels[region] = label

    preview_path = ROOT / 'config/preview-regions.json'
    previews = json.loads(preview_path.read_text())
    for entry in previews:
        if entry['id'] in labels:
            entry['label'] = labels[entry['id']]
    write(preview_path, previews)

    plan_path = ROOT / 'work/pending-polyline-trails/release-plan.json'
    if plan_path.is_file():
        plan = json.loads(plan_path.read_text())
        for entry in plan.get('editions', []):
            if entry['region'] in labels:
                entry['label'] = labels[entry['region']]
        for project in plan.get('projects', []):
            for entry in project.get('retainedExistingMembers', []):
                if entry['region'] in labels:
                    entry['futureLabel'] = labels[entry['region']]
        write(plan_path, plan)

    print(f'Corrected {len(labels)} published map names.')


if __name__ == '__main__':
    main()
