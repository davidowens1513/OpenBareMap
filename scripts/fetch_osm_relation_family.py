#!/usr/bin/env python3
"""Pin a recursively expanded OpenStreetMap relation family using the main API."""

import argparse
from pathlib import Path
import time
import xml.etree.ElementTree as ET

import requests


API = 'https://api.openstreetmap.org/api/0.6/relation/{identifier}/full'
USER_AGENT = 'OpenBareMap route build (https://appsbyonzy.dev)'


def fetch(root, output):
    session = requests.Session()
    session.headers['User-Agent'] = USER_AGENT
    pending = [root]
    seen = set()
    elements = {kind: {} for kind in ('node', 'way', 'relation')}
    while pending:
        identifier = pending.pop(0)
        if identifier in seen:
            continue
        response = session.get(API.format(identifier=identifier), timeout=120)
        response.raise_for_status()
        document = ET.fromstring(response.content)
        for kind in elements:
            for element in document.findall(kind):
                elements[kind][int(element.attrib['id'])] = element
        relation = elements['relation'].get(identifier)
        if relation is None:
            raise ValueError(f'OSM response omits requested relation {identifier}')
        pending.extend(
            int(member.attrib['ref'])
            for member in relation.findall('member')
            if member.attrib['type'] == 'relation'
        )
        seen.add(identifier)
        print(f'{identifier}: {len(seen)} relations fetched; {len(set(pending) - seen)} pending',
              flush=True)
        time.sleep(.08)
    root_element = ET.Element('osm', {'version': '0.6', 'generator': 'OpenBareMap'})
    for kind in ('node', 'way', 'relation'):
        root_element.extend(elements[kind][identifier] for identifier in sorted(elements[kind]))
    ET.indent(root_element, space='  ')
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root_element).write(output, encoding='utf-8', xml_declaration=True)
    print(f'Pinned {len(elements["relation"])} relations, {len(elements["way"])} ways and '
          f'{len(elements["node"])} nodes in {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('relation', type=int)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    fetch(args.relation, args.output)


if __name__ == '__main__':
    main()
