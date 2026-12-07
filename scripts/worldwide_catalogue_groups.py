"""Apply map selector groups to the BareGPS Worldwide catalogue."""

import argparse
import json
from pathlib import Path
import subprocess

from area_groups import area_groups
from catalogue_limits import (
    CATALOGUE_SIZE_LABEL,
    MAXIMUM_CATALOGUE_BYTES,
    MAXIMUM_CATALOGUE_REGIONS,
)
from openbaremap import ROOT, digest


def grouped_catalogue(catalogue):
    by_region = {}
    for group in area_groups(include_empty=False):
        metadata = {key: group[key] for key in ('id', 'title', 'order')}
        for region_id in group['regions']:
            if region_id in by_region:
                raise ValueError(f'Duplicate selector group for {region_id}')
            by_region[region_id] = metadata

    regions = catalogue['regions']
    ids = {region['id'] for region in regions}
    if len(ids) != len(regions) or not 0 < len(ids) <= MAXIMUM_CATALOGUE_REGIONS:
        raise ValueError(f'Worldwide catalogue requires 1–{MAXIMUM_CATALOGUE_REGIONS:,} unique map IDs')
    missing = ids - by_region.keys()
    if missing:
        raise ValueError(f'Missing selector groups for: {", ".join(sorted(missing))}')
    document = {**catalogue, 'regions': [{**region, 'group': by_region[region['id']]} for region in regions]}
    data = json.dumps(document, separators=(',', ':'), ensure_ascii=False) + '\n'
    if len(data.encode('utf-8')) > MAXIMUM_CATALOGUE_BYTES:
        raise ValueError(f'The grouped Worldwide catalogue exceeds the {CATALOGUE_SIZE_LABEL} limit')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', nargs='?', type=Path,
                        help='Staged release directory for the repair and verification receipt')
    parser.add_argument('--catalogue', type=Path,
                        help='Regroup a local catalogue in place without publishing it')
    args = parser.parse_args()
    if args.catalogue:
        path = args.catalogue.resolve()
        path.write_text(grouped_catalogue(json.loads(path.read_text())))
        print(f'Applied canonical groups to {path}')
        return
    if args.release is None:
        parser.error('Provide a staged release directory or --catalogue')
    from stage_us_national_parks import (REMOTE, WORLDWIDE_CATALOGUE, public_catalogue,
                                         record_receipt, transfer_asset)
    output = args.release.resolve()
    path = output / 'worldwide-catalog-v1.json'
    receipt_path = output / 'public-verification.json'
    receipts = json.loads(receipt_path.read_text())
    remote = REMOTE + WORLDWIDE_CATALOGUE

    def read_origin():
        return subprocess.check_output(['rclone', 'cat', remote, '--s3-no-check-bucket'])

    previous = read_origin()
    data = grouped_catalogue(json.loads(previous)).encode('utf-8')
    if read_origin() != previous:
        raise ValueError('The R2 catalogue changed during preparation. Retry the repair.')
    path.write_bytes(data)
    item = {'key': WORLDWIDE_CATALOGUE, 'path': str(path.relative_to(ROOT)),
            'bytes': len(data), 'sha256': digest(path)}
    record_receipt(receipts, receipt_path, *transfer_asset(item, receipts))
    if read_origin() != data or public_catalogue(WORLDWIDE_CATALOGUE) != data:
        raise ValueError('The R2 origin or the app’s public URL differs from the repaired catalogue.')
    print(f'Verified groups for all {len(json.loads(data)["regions"])} maps at the app’s catalogue URL.')


if __name__ == '__main__':
    main()
