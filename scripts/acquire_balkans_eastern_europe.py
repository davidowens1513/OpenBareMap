#!/usr/bin/env python3
"""Check the publishing shell and acquire the shared Romania and Bosnia extracts."""

from concurrent.futures import ThreadPoolExecutor
import hashlib

from collection_delivery import check_cloudflare, check_geofabrik
from download_ranges import fetch
from fetch_region import download
from openbaremap import ROOT


SOURCE_CACHE = 'balkans-eastern-europe-inputs'
SNAPSHOT = '2026-11-29'
NEW_SOURCES = ('bosnia-herzegovina', 'romania')
GEOFABRIK = 'https://download.geofabrik.de/europe/'


def acquire(slug):
    directory = ROOT / 'data/regions' / SOURCE_CACHE
    directory.mkdir(parents=True, exist_ok=True)
    stamp = SNAPSHOT.removeprefix('20').replace('-', '')
    name = f'{slug}-{stamp}.osm.pbf'
    url = f'{GEOFABRIK}{slug}/{name}'
    source = directory / name
    if not source.is_file():
        fetch(url, source, workers=4)
    checksum = directory / (name + '.md5')
    download(url + '.md5', checksum)
    with source.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'md5').hexdigest()
    if actual != checksum.read_text().split()[0]:
        raise ValueError(f'{slug} extract does not match Geofabrik’s MD5')
    download(f'{GEOFABRIK}{slug}/{slug}.poly', directory / (slug + '.poly'))
    print(f'{slug}: verified extract and source outline ready.', flush=True)


def main():
    check_geofabrik()
    check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(acquire, NEW_SOURCES))


if __name__ == '__main__':
    main()
