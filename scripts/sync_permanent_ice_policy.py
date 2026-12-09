#!/usr/bin/env python3
"""Persist catalogue permanent-ice policy into edition profiles."""

import argparse
import json

from openbaremap import write
from regions import PERMANENT_ICE_POLICIES, REGIONS, region_path


def sync(region):
    path = region_path(region, 'region.json')
    edition = json.loads(path.read_text())
    policy = PERMANENT_ICE_POLICIES.get(region)
    if not policy:
        return False
    changed = any(edition.get(key) != value for key, value in policy.items())
    edition.update(policy)
    if changed:
        write(path, edition)
    return changed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--regions', nargs='*', choices=REGIONS)
    args = parser.parse_args()
    selected = args.regions or sorted(PERMANENT_ICE_POLICIES)
    for region in selected:
        print(f'{region}: {"updated" if sync(region) else "unchanged"}')


if __name__ == '__main__':
    main()
