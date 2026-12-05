#!/usr/bin/env python3
"""Pin the OpenStreetMap relation graphs used by the Appalachian Trail collection."""

from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

from openbaremap import ROOT, digest, write


SUPERROUTE = 156553
RELATIONS = (
    2007643, 18319351, 18321044, 19123292, 18330829, 18326382,
    2007688, 3352289, 2991960, 392991, 18319298, 2007932,
)
DIRECTORY = ROOT / 'data/regions/appalachian-trail-inputs/osm-relations'
LOCK = DIRECTORY / 'relations.lock.json'
API = 'https://api.openstreetmap.org/api/0.6'


def download(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(path.suffix + '.part')
        request = urllib.request.Request(
            url, headers={'User-Agent': 'OpenBareMap/2.0 (+https://openbaremap.org)'})
        with urllib.request.urlopen(request, timeout=180) as source, part.open('wb') as output:
            while block := source.read(1024 * 1024):
                output.write(block)
        part.rename(path)
    return path


def relation_record(identifier, full):
    suffix = 'full' if full else 'relation'
    path = download(f'{API}/relation/{identifier}' + ('/full' if full else ''),
                    DIRECTORY / f'{identifier}-{suffix}.osm')
    root = ET.parse(path).getroot()
    relation = next((row for row in root.findall('relation')
                     if int(row.attrib['id']) == identifier), None)
    if relation is None:
        raise ValueError(f'OSM response is missing relation {identifier}')
    return {
        'id': identifier,
        'version': int(relation.attrib['version']),
        'timestamp': relation.attrib['timestamp'],
        'url': f'https://www.openstreetmap.org/relation/{identifier}',
        'apiURL': f'{API}/relation/{identifier}' + ('/full' if full else ''),
        'path': str(path.relative_to(ROOT)),
        'bytes': path.stat().st_size,
        'sha256': digest(path),
    }


def validate_superroute(record, children):
    root = ET.parse(ROOT / record['path']).getroot()
    relation = next(row for row in root.findall('relation')
                    if int(row.attrib['id']) == SUPERROUTE)
    actual = tuple(int(member.attrib['ref']) for member in relation.findall('member')
                   if member.attrib['type'] == 'relation')
    if actual != children:
        raise ValueError(f'Appalachian Trail superroute order changed: {actual}')


def main():
    if LOCK.exists():
        lock = json.loads(LOCK.read_text())
        for record in [lock['superroute'], *lock['relations']]:
            path = ROOT / record['path']
            if not path.exists() or digest(path) != record['sha256']:
                raise ValueError(f'Pinned relation source changed: {path}')
        validate_superroute(lock['superroute'], tuple(row['id'] for row in lock['relations']))
        print('Pinned Appalachian Trail relation graphs verified.')
        return

    superroute = relation_record(SUPERROUTE, False)
    relations = [relation_record(identifier, True) for identifier in RELATIONS]
    validate_superroute(superroute, RELATIONS)
    write(LOCK, {
        'format': 'openbaremap-osm-route-lock-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'attribution': 'OpenStreetMap contributors, ODbL',
        'superroute': superroute,
        'relations': relations,
    })
    print(f'Pinned Appalachian Trail superroute and {len(relations)} child relations.')


if __name__ == '__main__':
    main()
