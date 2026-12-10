#!/usr/bin/env python3
"""Pin the Ethiopic glyph ranges used by the Simien Mountains edition."""

import shutil

from fetch_region import download
from openbaremap import ROOT, digest, write


REGION = 'simien-mountains'
RANGES = {
    'Open Sans Regular': ('Noto Sans Regular', {
        '4608-4863': '0238b46c53798367facebb2e38e9a8454ded2edfb6c3a9e2db8242f9750011d6',
        '4864-5119': '46fdc7f4c20b5260a140a0b3a391968f3e4eaecda06e9075f05ab1e0dcd08569',
    }),
    'Open Sans Semibold': ('Noto Sans Regular', {
        '4608-4863': '0238b46c53798367facebb2e38e9a8454ded2edfb6c3a9e2db8242f9750011d6',
        '4864-5119': '46fdc7f4c20b5260a140a0b3a391968f3e4eaecda06e9075f05ab1e0dcd08569',
    }),
    'Open Sans Bold': ('Noto Sans Bold', {
        '4608-4863': '031fb63730ba574e0b3f22b5391da04703af4b72818c789ccc99086db329dba2',
        '4864-5119': 'd274852473386a9e4b66fb32a5696fe34a36a02d59d102655cbe58f2330460b3',
    }),
}
LICENSE_SHA256 = (
    '8c02263c5d73d40544f9ed91e30c4e947407057a3cc430d7b786189aeceff6df')


def main():
    license_path = ROOT / 'viewer/fonts/LICENSE-OFL-NOTO.txt'
    if digest(license_path) != LICENSE_SHA256:
        raise ValueError('Pinned Noto Sans licence changed')
    cache = ROOT / 'data/regions/simien-mountains/ethiopic-glyphs'
    destination = ROOT / 'regions' / REGION / 'fonts'
    assets = []
    for stack, (source_stack, ranges) in RANGES.items():
        quoted = source_stack.replace(' ', '%20')
        for glyph_range, expected in ranges.items():
            url = (f'https://demotiles.maplibre.org/font/{quoted}/'
                   f'{glyph_range}.pbf')
            source = cache / source_stack / f'{glyph_range}.pbf'
            item = download(url, source)
            if item['sha256'] != expected:
                raise ValueError(
                    f'Ethiopic glyph source changed: {stack}/{glyph_range}')
            target = destination / stack / f'{glyph_range}.pbf'
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            assets.append({
                'path': str(target.relative_to(destination)),
                'sourceURL': url, 'sha256': expected,
            })
    write(destination / 'ethiopic-glyphs.lock.json', {
        'licensePath': str(license_path.relative_to(ROOT)),
        'licenseSHA256': LICENSE_SHA256, 'assets': assets,
    })
    print('Pinned both Noto Sans Ethiopic fallback glyph ranges.')


if __name__ == '__main__':
    main()
