#!/usr/bin/env python3
"""Pin the official complete Via Francigena walking-track feed."""

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import urllib.request

from pyproj import Transformer
from shapely import force_2d, transform
from shapely.geometry import shape

from openbaremap import ROOT, digest, write


DIRECTORY = ROOT / 'data/regions/via-francigena-inputs'
LOCK = DIRECTORY / 'sources.lock.json'
TRACKS_URL = 'https://backend.viefrancigene.org/api/website/map/tracks?trackType=1&language=en'
SWAGGER_URL = 'https://backend.viefrancigene.org/swagger/v1/swagger.json'
CORE_SECTIONS = ('England', 'France', 'Switzerland', 'Italy')
VARIANT_SECTIONS = (
    'Italy - Variant of Val di Susa',
    'Italy - Variant Monte S.Angelo',
    'Italy - Variant Litoranea',
    'Italy - Variant Bradanica',
)


def source_record(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + '.part')
    request = urllib.request.Request(url, headers={
        'User-Agent': 'OpenBareMap/2.0 (+https://openbaremap.com)',
        'Accept': 'application/json',
    })
    with urllib.request.urlopen(request, timeout=120) as source, part.open('wb') as output:
        shutil.copyfileobj(source, output)
    part.replace(path)
    return {'path': str(path.relative_to(ROOT)), 'url': url,
            'bytes': path.stat().st_size, 'sha256': digest(path)}


def validate_tracks(record):
    collection = json.loads((ROOT / record['path']).read_text())
    if collection.get('type') != 'FeatureCollection':
        raise ValueError('Official Via Francigena feed is not a FeatureCollection')
    features = collection.get('features', ())
    counts = Counter(feature.get('properties', {}).get('sectionName') for feature in features)
    expected = {
        'England - Francigena Britannica': 7, 'England': 2, 'France': 48,
        'Switzerland': 11, 'Italy': 113, 'Italy - Variant of Val di Susa': 18,
        'Italy - Variant Monte S.Angelo': 5, 'Italy - Variant Litoranea': 10,
        'Italy - Variant Bradanica': 10,
    }
    if counts != expected:
        raise ValueError(f'Official Via Francigena section inventory changed: {dict(counts)}')
    stages = {}
    transformer = Transformer.from_crs(4326, 3035, always_xy=True).transform
    length = 0.0
    for feature in features:
        properties = feature.get('properties', {})
        name, section = properties.get('trackName', ''), properties.get('sectionName')
        geometry = force_2d(shape(feature['geometry']))
        if geometry.geom_type != 'LineString' or len(geometry.coords) < 2:
            raise ValueError(f'Unexpected official track geometry: {name}')
        match = re.match(r'^VF[EFIS]-(\d{3})\s+-', name)
        if section in CORE_SECTIONS and match:
            number = int(match.group(1))
            if number in stages:
                raise ValueError(f'Duplicate principal Via Francigena stage {number}')
            stages[number] = name
            length += transform(geometry, transformer, interleaved=False).length
    if set(stages) != set(range(1, 150)):
        raise ValueError('Official principal Via Francigena stages are no longer 001–149')
    if not 3_190_000 <= length <= 3_225_000:
        raise ValueError(f'Unexpected principal Via Francigena length: {length / 1000:.1f} km')
    return counts, length


def verify_lock(lock):
    for record in (lock['walkingTracks'], lock['apiDefinition']):
        path = ROOT / record['path']
        if not path.is_file() or digest(path) != record['sha256']:
            raise ValueError(f'Pinned Via Francigena source changed: {path}')
    validate_tracks(lock['walkingTracks'])


def main():
    if LOCK.exists():
        lock = json.loads(LOCK.read_text())
        verify_lock(lock)
        print('Pinned official Via Francigena walking tracks verified.')
        return
    tracks = source_record(TRACKS_URL, DIRECTORY / 'official-walking-tracks.geojson')
    swagger = source_record(SWAGGER_URL, DIRECTORY / 'official-api-swagger.json')
    counts, length = validate_tracks(tracks)
    write(LOCK, {
        'format': 'openbaremap-via-francigena-source-lock-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'walkingTracks': {
            **tracks,
            'attribution': 'European Association of the Via Francigena Ways (EAVF)',
            'travelMode': 'Foot',
            'principalStageCount': 149,
            'principalTrackLengthKilometres': round(length / 1000, 3),
            'sectionTrackCounts': dict(counts),
        },
        'apiDefinition': swagger,
        'licenseAndUse': {
            'officialWebsite': 'https://www.viefrancigene.org/en/',
            'routePage': 'https://www.viefrancigene.org/en/about',
            'note': 'The EAVF website provides its maps and GPS tracks as free downloads. '
                    'OpenBareMap credits EAVF beside the derived route overlay and retains '
                    'the pinned source and checksum in release provenance.',
        },
        'scope': {
            'includedCoreSections': list(CORE_SECTIONS),
            'includedVariantSections': list(VARIANT_SECTIONS),
            'excludedSection': 'England - Francigena Britannica',
            'exclusionReason': 'The agreed collection begins at Canterbury; Francigena '
                               'Britannica is a separate extension ending at Canterbury.',
        },
    })
    print(f'Pinned 149 principal Via Francigena stages ({length / 1000:,.1f} km) and '
          'all four official variant sections.')


if __name__ == '__main__':
    main()
