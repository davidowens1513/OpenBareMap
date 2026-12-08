#!/usr/bin/env python3
"""Promote completed polyline trails for website publication with app catalogues deferred."""

import json

from openbaremap import ROOT, write
from regions import PENDING_POLYLINE_TRAILS, REGIONS


WORK = ROOT / 'work/pending-polyline-trails'


def update_numbered_existing(region, number):
    path = ROOT / 'regions' / region / 'region.json'
    metadata = json.loads(path.read_text())
    base = metadata['label'].split(' [', 1)[0]
    metadata['label'] = f'{base} {number}'
    metadata['name'] = f'OpenBareMap {metadata["label"]}'
    if 'island' in metadata.get('destinationLabels', {}):
        metadata['destinationLabels']['island'] = metadata['label']
    write(path, metadata)


def main():
    plan_path = WORK / 'release-plan.json'
    plan = json.loads(plan_path.read_text())
    planned = {item['region']: item for item in plan['editions']}
    if set(PENDING_POLYLINE_TRAILS) != set(planned) - {'jeju-olle'}:
        raise ValueError('Pending release plan and publishable region registry differ')

    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for region in PENDING_POLYLINE_TRAILS:
        path = ROOT / 'regions' / region / 'region.json'
        metadata = json.loads(path.read_text())
        metadata.pop('publicationHold', None)
        if region == 'abel-tasman-coast-track':
            metadata['mapVersion'] = '2.0.1'
            metadata['garminPackageRevision'] = '2.0.1-r1'
            metadata['styleRevision'] = '2.0.1-abel-tasman-coast-track-r1'
        write(path, metadata)

        boundary_path = ROOT / 'regions' / region / 'boundary-source.json'
        boundary = json.loads(boundary_path.read_text())
        boundary['status'] = 'approved for website publication; app catalogues deferred'
        write(boundary_path, boundary)

        family = metadata['garminFamilyId']
        identities[region] = {
            'familyId': family,
            'productId': 1,
            'tileStartId': family * 10000 + 1,
            'tileEndId': family * 10000 + 9999,
        }
    write(identities_path, dict(sorted(identities.items())))

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {item['id']: item for item in json.loads(previews_path.read_text())}
    for region in PENDING_POLYLINE_TRAILS:
        metadata = json.loads((ROOT / 'regions' / region / 'region.json').read_text())
        previews[region] = {
            'id': region,
            'label': metadata['label'],
            'url': ('https://downloads.appsbyonzy.dev/OpenBareMap/' + region + '/'
                    + metadata['mapVersion'] + '/preview/' + region + '/index.html'),
        }
    if set(previews) != set(REGIONS):
        raise ValueError('Preview selector and registered website maps differ')
    write(previews_path, [previews[region] for region in REGIONS])

    update_numbered_existing('lake-waikaremoana-track', '[1/10]')
    update_numbered_existing('paparoa-track', '[9/10]')

    plan['gate'] = 'Website-only release approved; live iOS and Android catalogues deferred'
    plan['status'] = ('approved for map-file and website publication; Jeju Olle remains held; '
                      'live app catalogues must remain unchanged')
    plan['buildStatus'] = 'publication build pending'
    plan['forbiddenUntilApproval'] = [
        'live Worldwide catalogue update', 'live app-bundle catalogue update',
        'Jeju Olle publication',
    ]
    plan['promotionChecklist'] = [
        item for item in plan['promotionChecklist']
        if not item.startswith('Confirm iOS 2.0.2')
        and not item.startswith('Complete Jeju Olle')
    ]
    plan['promotionChecklist'].insert(
        0, 'Keep the two live app catalogues byte-for-byte unchanged at 256 maps')
    write(plan_path, plan)
    print(f'Promoted {len(PENDING_POLYLINE_TRAILS)} editions for website-only publication; '
          'Jeju Olle remains held.')


if __name__ == '__main__':
    main()
