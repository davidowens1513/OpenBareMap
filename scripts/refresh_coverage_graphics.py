#!/usr/bin/env python3
"""Bring every published map-page coverage graphic up to the current card standard."""

import argparse
from pathlib import Path
import re

from detailed_coverage_maps import modernize_coverage_svg


def refresh(website):
    maps = website / 'openbaremap/maps'
    graphics = sorted(maps.glob('*/coverage.svg'))
    if not graphics:
        raise ValueError(f'No coverage graphics found below {maps}')
    changed = 0
    with_boundaries = 0
    for path in graphics:
        source = path.read_text()
        updated = modernize_coverage_svg(path.parent.name, source)
        match = re.search(r'class="map-scale" d="M([0-9.]+) 467v12h([0-9.]+)v-12"', updated)
        if not match or float(match.group(1)) < 620 or float(match.group(2)) > 105.1:
            raise ValueError(f'{path.parent.name}: scale escaped its reserved footer column')
        if 'class="country-border"' in updated or '#71657b' in updated:
            with_boundaries += 1
        if updated != source:
            path.write_text(updated)
            changed += 1
    print(f'Refreshed {changed} of {len(graphics)} coverage graphics; '
          f'{with_boundaries} show country-boundary linework.')
    return changed, len(graphics), with_boundaries


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--website-repo', type=Path, required=True)
    args = parser.parse_args()
    refresh(args.website_repo)
