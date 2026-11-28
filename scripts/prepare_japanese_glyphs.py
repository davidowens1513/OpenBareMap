#!/usr/bin/env python3
"""Extract Noto Sans CJK JP glyph ranges used by the Northern Japan Alps."""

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


def japanese_ranges():
    database = ROOT / active_map(REGION)['datasets']['basemap']['path']
    codes = {ord(char) for char in profile(REGION)['labelGlyphs']}
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as db:
        for payload, in db.execute('SELECT tile_data FROM tiles'):
            for _, layer in layers(payload):
                for number, wire, value in fields(layer):
                    if number == 4 and wire == 2:
                        for key, kind, label in fields(value):
                            if key == 1 and kind == 2:
                                codes.update(map(ord, label.decode()))
    # The common stacks already cover Latin. CJK glyphs use these Unicode blocks.
    return {f'{base}-{base + 255}.pbf' for base in {code // 256 * 256 for code in codes}
            if 0x3000 <= base <= 0x9f00 or 0xf900 <= base <= 0xff00}


def prepare(archive, license_path):
    destination = region_path(REGION, 'fonts')
    expected = {(source, name) for source in STACKS for name in japanese_ranges()}
    destination.mkdir()
    assets = []
    with tarfile.open(archive, 'r|gz') as source:
        for member in source:
            path = PurePosixPath(member.name)
            key = (path.parent.name, path.name)
            if member.isfile() and key in expected:
                target = destination / STACKS[key[0]] / key[1]
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(source.extractfile(member).read())
                assets.append({'path': str(target.relative_to(destination)),
                               'sourcePath': str(path), 'sha256': digest(target)})
                expected.remove(key)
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
    args = parser.parse_args()
    prepare(args.archive, args.license)
