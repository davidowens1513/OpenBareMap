#!/usr/bin/env python3
"""Extract pinned Noto Sans CJK JP glyph ranges used by an edition."""

import argparse
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import tarfile

from audit import fields
from build_cartography_2 import layers
from openbaremap import ROOT, digest, write
from regions import active_map, profile, region_path


REGION = 'northern-japan-alps'
FONT_ARCHIVE = 'https://codeload.github.com/hfu/noto-jp/tar.gz/refs/heads/master'
LICENSE_URL = 'https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE'
STACKS = {
    'NotoSansCJKjp-Regular': 'Open Sans Regular',
    'NotoSansCJKjp-Medium': 'Open Sans Semibold',
    'NotoSansCJKjp-Bold': 'Open Sans Bold',
}


def tile_label_codes(region):
    database = ROOT / active_map(region)['datasets']['basemap']['path']
    codes = set()
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as db:
        for payload, in db.execute('SELECT tile_data FROM tiles'):
            for _, layer in layers(payload):
                for number, wire, value in fields(layer):
                    if number == 4 and wire == 2:
                        for key, kind, label in fields(value):
                            if key == 1 and kind == 2:
                                codes.update(map(ord, label.decode()))
    return codes


def cjk_ranges(codes):
    return {f'{base}-{base + 255}.pbf' for base in {code // 256 * 256 for code in codes}
            if 0x3000 <= base <= 0x9f00 or 0xf900 <= base <= 0xff00}


def prepare(archive, license_path, region=REGION, all_japanese=False,
            allow_non_japanese=False):
    if profile(region).get('nativeLanguage') != 'ja' and not allow_non_japanese:
        raise ValueError(f'{region} does not use Japanese labels')
    destination = region_path(region, 'fonts')
    codes = set(map(ord, profile(region)['labelGlyphs']))
    if not all_japanese:
        codes.update(tile_label_codes(region))
    expected = {(source, name) for source in STACKS for name in cjk_ranges(codes)}
    japanese = cjk_ranges(range(0x3000, 0x10000, 256))
    destination.mkdir()
    assets = []
    with tarfile.open(archive, 'r|gz') as source:
        for member in source:
            path = PurePosixPath(member.name)
            key = (path.parent.name, path.name)
            match = key in expected or all_japanese and key[0] in STACKS and key[1] in japanese
            if member.isfile() and match:
                target = destination / STACKS[key[0]] / key[1]
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(source.extractfile(member).read())
                assets.append({'path': str(target.relative_to(destination)),
                               'sourcePath': str(path), 'sha256': digest(target)})
                expected.discard(key)
    if expected:
        raise ValueError(f'Glyph archive is missing {sorted(expected)}')
    license_target = destination / 'LICENSE-OFL-NOTO-CJK.txt'
    shutil.copyfile(license_path, license_target)
    write(destination / 'japanese-glyphs.lock.json', {
        'archiveURL': FONT_ARCHIVE, 'archiveSHA256': digest(archive),
        'licenseURL': LICENSE_URL, 'licenseSHA256': digest(license_target),
        'assets': sorted(assets, key=lambda item: item['path']),
    })
    print(f'Pinned {len(assets)} regional Japanese glyph files.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('license', type=Path)
    parser.add_argument('--region', default=REGION)
    parser.add_argument('--all-japanese', action='store_true',
                        help='Package the available Japanese glyph ranges before basemap construction')
    parser.add_argument('--allow-non-japanese', action='store_true',
                        help='Use the pinned CJK fallback for explicitly listed non-Japanese glyphs')
    args = parser.parse_args()
    prepare(args.archive, args.license, region=args.region, all_japanese=args.all_japanese,
            allow_non_japanese=args.allow_non_japanese)
