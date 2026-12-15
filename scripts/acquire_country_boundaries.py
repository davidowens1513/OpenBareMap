#!/usr/bin/env python3
"""Acquire the pinned Natural Earth country-boundary linework used by coverage cards."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from openbaremap import ROOT


SOURCE_URL = (
    'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/'
    'ca96624a56bd078437bca8184e78163e5039ad19/geojson/'
    'ne_10m_admin_0_boundary_lines_land.geojson'
)
SOURCE_SHA256 = '74d9c16229c095fde65943a9919e337682f044bcebccb120764f38edf3b70f4a'
OUTPUT = ROOT / 'assets/natural-earth-admin-0-boundaries.geojson'


def acquire(output=OUTPUT):
    with TemporaryDirectory(prefix='natural-earth-') as directory:
        source = Path(directory) / 'boundaries.geojson'
        request = Request(SOURCE_URL, headers={'User-Agent': 'OpenBareMap country-boundary acquisition'})
        source.write_bytes(urlopen(request, timeout=60).read())
        if sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
            raise ValueError('Natural Earth country-boundary source changed')
        data = json.loads(source.read_text())

    features = [
        {
            'type': 'Feature',
            'properties': {'featureClass': feature['properties']['FEATURECLA']},
            'geometry': feature['geometry'],
        }
        for feature in data['features']
        if feature['properties'].get('TYPE') == 'Land'
    ]
    if len(features) != 494:
        raise ValueError(f'Unexpected Natural Earth land-boundary count: {len(features)}')
    result = {
        'type': 'FeatureCollection',
        'source': 'Natural Earth 1:10m Admin 0 Boundary Lines Land v5.1.0',
        'sourceURL': (
            'https://www.naturalearthdata.com/downloads/10m-cultural-vectors/'
            '10m-admin-0-boundary-lines/'
        ),
        'sourceSHA256': SOURCE_SHA256,
        'features': features,
    }
    output.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')) + '\n')
    return output


if __name__ == '__main__':
    print(acquire())
