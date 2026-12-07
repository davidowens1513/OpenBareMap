#!/usr/bin/env python3
"""Pin regional Noto Sans fallback glyphs for Caucasus editions."""

import shutil

from fetch_region import download
from openbaremap import ROOT, digest, write
from regions import TRANSCAUCASIAN_TRAIL


STACKS = {
    'Open Sans Regular': ('Noto Sans Regular', {
        '256-511': '992557f9e2574cfb9a75e16c7b52832578849772b7c9a6e480d6213fb008fe5d',
        '512-767': 'a4c5cdf9623cb0bf7e9c6b0e8be4bf38b524bc29819dd2276c8ca63d5e43dd21',
        '1280-1535': '0f4f3f76dd76836efbcdf3c35219449aa46defb1d3e8e0f9b51153a539e64454',
    }),
    'Open Sans Semibold': ('Noto Sans Regular', {
        '256-511': '992557f9e2574cfb9a75e16c7b52832578849772b7c9a6e480d6213fb008fe5d',
        '512-767': 'a4c5cdf9623cb0bf7e9c6b0e8be4bf38b524bc29819dd2276c8ca63d5e43dd21',
        '1280-1535': '0f4f3f76dd76836efbcdf3c35219449aa46defb1d3e8e0f9b51153a539e64454',
    }),
    'Open Sans Bold': ('Noto Sans Bold', {
        '256-511': '77c830f114b84a58f8829ca1eac4627a6a688bbce4bdb6a04de00f98fa74bb52',
        '512-767': 'c0f1fee1a46851224f1c962c6f3d35bd450122125ed18870f39e82d0b962a545',
        '1280-1535': '4e509159894445662d970e1769facbeb68e8aa56bbf19f62a43096f6fdb5627e',
    }),
}
ARMENIA = TRANSCAUCASIAN_TRAIL[:3]
AZERBAIJAN = TRANSCAUCASIAN_TRAIL[6:]
LICENSE_SHA256 = '8c02263c5d73d40544f9ed91e30c4e947407057a3cc430d7b786189aeceff6df'


def main():
    license_path = ROOT / 'viewer/fonts/LICENSE-OFL-NOTO.txt'
    if digest(license_path) != LICENSE_SHA256:
        raise ValueError('Pinned Noto Sans licence changed')
    cache = ROOT / 'data/regions/transcaucasian-trail-inputs/glyphs'
    source_assets = {}
    for stack, (source_stack, ranges) in STACKS.items():
        quoted = source_stack.replace(' ', '%20')
        for glyph_range, expected in ranges.items():
            url = f'https://demotiles.maplibre.org/font/{quoted}/{glyph_range}.pbf'
            source = cache / source_stack / f'{glyph_range}.pbf'
            item = download(url, source)
            if item['sha256'] != expected:
                raise ValueError(f'Caucasus glyph source changed: {stack}/{glyph_range}')
            source_assets[(stack, glyph_range)] = (source, url, expected)
    plans = {
        **dict.fromkeys(ARMENIA, ('1280-1535',)),
        **dict.fromkeys(AZERBAIJAN, ('256-511', '512-767')),
    }
    for region, ranges in plans.items():
        destination = ROOT / 'regions' / region / 'fonts'
        assets = []
        for stack in STACKS:
            for glyph_range in ranges:
                source, url, expected = source_assets[(stack, glyph_range)]
                target = destination / stack / f'{glyph_range}.pbf'
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                assets.append({'path': str(target.relative_to(destination)),
                               'sourceURL': url, 'sha256': expected})
        write(destination / 'caucasus-glyphs.lock.json', {
            'licensePath': str(license_path.relative_to(ROOT)),
            'licenseSHA256': LICENSE_SHA256, 'assets': assets,
        })
    print('Pinned regional Armenian and Azerbaijani fallback glyph ranges.')


if __name__ == '__main__':
    main()
