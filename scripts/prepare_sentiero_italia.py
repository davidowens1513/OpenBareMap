#!/usr/bin/env python3
"""Acquire the official CAI tracks and prepare the Sentiero Italia map set."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
from math import ceil, floor
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen

from pyproj import Transformer
from shapely import box, line_interpolate_point, transform, unary_union
from shapely.geometry import shape

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from regions import SENTIERO_ITALIA
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-08'
BUFFER_METRES = 10_000
CACHE = 'sentiero-italia-inputs'
DATA = ROOT / 'data/regions' / CACHE
STAGES = DATA / 'official-stages.json'
LISTING_URL = 'https://sentieroitalia.cai.it/en/the-trail/stage-sheets/'
REFERENCE_URL = 'https://sentieroitalia.cai.it/en/'
USER_AGENT = 'OpenBareMap/2.0 (+https://openbaremap.com)'
ITALY_BASE = 'https://download.geofabrik.de/europe/italy/'
OFFICIAL_ATTRIBUTION = 'Club Alpino Italiano (CAI), official Sentiero Italia stage tracks'


# The official catalogue is ordered Sardinia, Sicily, the Apennines and the
# Alpine arc. The two unusually large letter groups are split only at official
# stage boundaries so every published CAI geometry remains intact.
SECTIONS = (
    ('Z', None, 'sardinia', ('isole',), 'Mediterranean Islands'),
    ('V', None, 'sicily', ('isole',), 'Mediterranean Islands'),
    ('U', None, 'calabria', ('sud',), 'Western Europe'),
    ('T', None, 'basilicata', ('sud',), 'Western Europe'),
    ('S', None, 'campania', ('sud',), 'Western Europe'),
    ('R', None, 'apulia-molise', ('sud',), 'Western Europe'),
    ('Q', None, 'molise-abruzzo', ('sud', 'centro'), 'Western Europe'),
    ('P', None, 'abruzzo-lazio', ('sud', 'centro'), 'Western Europe'),
    ('O', None, 'lazio-abruzzo', ('sud', 'centro'), 'Western Europe'),
    ('N', None, 'umbria-marche', ('centro',), 'Western Europe'),
    ('L', None, 'tuscany-emilia', ('centro', 'nord-ovest', 'nord-est'), 'Western Europe'),
    ('G', None, 'liguria-piedmont', ('nord-ovest',), 'Western Europe'),
    ('F', None, 'aosta-piedmont', ('nord-ovest',), 'European Alps'),
    ('E', (0, 28), 'piedmont-west', ('nord-ovest',), 'European Alps'),
    ('E', (28, 55), 'piedmont-lombardy', ('nord-ovest',), 'European Alps'),
    ('E', (55, None), 'lombardy-west', ('nord-ovest',), 'European Alps'),
    ('D', (0, 30), 'lombardy-east', ('nord-ovest', 'nord-est'), 'European Alps'),
    ('D', (30, None), 'trentino', ('nord-ovest', 'nord-est'), 'European Alps'),
    ('C', None, 'trentino-veneto', ('nord-est',), 'European Alps'),
    ('B', None, 'veneto-friuli', ('nord-est',), 'European Alps'),
    ('A', None, 'friuli-julian', ('nord-est',), 'European Alps'),
)


def slug(index, short):
    return f'sentiero-italia-{index}-{short}'


def fetch(url, attempts=4):
    last = None
    for attempt in range(attempts):
        try:
            request = Request(url, headers={'User-Agent': USER_AGENT})
            with urlopen(request, timeout=90) as response:
                return response.read()
        except OSError as error:
            last = error
            time.sleep(1 + attempt * 2)
    raise last


def clean(text):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', unescape(text))).strip()


def listing():
    html = fetch(LISTING_URL).decode('utf-8', 'replace')
    pattern = re.compile(
        r'<span>\s*(SI\s+[A-Z]\d+[A-Z]*)\s*</span>.*?'
        r'wm_grid_track_footer_fromto[^>]*>(.*?)</div>.*?'
        r'<a href="([^"]+/track/si-[^"]+)"', re.S)
    rows = []
    for code, endpoints, url in pattern.findall(html):
        parts = re.split(r'\s*(?:&rarr;|→)\s*', endpoints)
        # A handful of CAI records are currently published with one place name
        # rather than a from/to pair. Keep the official geometry and label the
        # stage conservatively instead of inventing an endpoint.
        if len(parts) == 1:
            parts = (parts[0], parts[0])
        if len(parts) != 2:
            raise ValueError(f'Cannot parse official endpoints for {code}: {endpoints}')
        rows.append({'code': clean(code), 'from': clean(parts[0]),
                     'to': clean(parts[1]), 'url': unescape(url)})
    unique = {row['url']: row for row in rows}
    if len(unique) != 499:
        raise ValueError(f'Expected 499 distinct official stages, found {len(unique)}')
    return list(unique.values()), html


class TrackParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.features = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs).get('data-track-feature')
        if data:
            feature = json.loads(data)
            if feature.get('geometry', {}).get('type') in ('LineString', 'MultiLineString'):
                self.features.append(feature)


def acquire_stage(row):
    key = row['url'].rstrip('/').rsplit('/', 1)[-1]
    page = DATA / 'pages' / f'{key}.html'
    if not page.is_file():
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_bytes(fetch(row['url']))
    parser = TrackParser()
    parser.feed(page.read_text(errors='replace'))
    if len(parser.features) != 1:
        raise ValueError(f'{row["code"]}: expected one official line feature, found {len(parser.features)}')
    feature = parser.features[0]
    geometry = shape(feature['geometry'])
    if geometry.is_empty or geometry.length == 0:
        raise ValueError(f'{row["code"]}: empty official route geometry')
    return {
        **row, 'feature': feature,
        'pageSHA256': digest(page),
        'featureSHA256': hashlib.sha256(
            json.dumps(feature, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
    }


def acquire():
    if STAGES.is_file():
        record = json.loads(STAGES.read_text())
        if len(record.get('stages', ())) == 499:
            return record
    DATA.mkdir(parents=True, exist_ok=True)
    rows, listing_html = listing()
    results = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(acquire_stage, row): row['code'] for row in rows}
        for done, future in enumerate(as_completed(futures), 1):
            item = future.result()
            results[item['url']] = item
            if done % 25 == 0 or done == len(rows):
                print(f'Official CAI tracks: {done}/{len(rows)} acquired', flush=True)
    stages = [results[row['url']] for row in rows]
    record = {
        'format': 'openbaremap-sentiero-italia-official-stages-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'listingURL': LISTING_URL,
        'listingSHA256': hashlib.sha256(listing_html.encode()).hexdigest(),
        'attribution': OFFICIAL_ATTRIBUTION,
        'stages': stages,
    }
    write(STAGES, record)
    return record


def feature_collection(label, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': label},
        'geometry': geometry.__geo_interface__,
    }]}


def section_stages(all_stages, letter, slice_):
    rows = [row for row in all_stages if row['code'].split()[1].startswith(letter)]
    if slice_:
        rows = rows[slice(*slice_)]
    if not rows:
        raise ValueError(f'No official stages for {letter} {slice_}')
    return rows


def prepare(index, short, rows, sources, group):
    region = slug(index, short)
    pieces = [shape(row['feature']['geometry']) for row in rows]
    geometry = unary_union(pieces)
    centroid = geometry.centroid
    zone = max(31, min(33, int((centroid.x + 180) / 6) + 1))
    crs = f'EPSG:326{zone}'
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False)
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = transform(metric.simplify(5, preserve_topology=True), unproject,
                        interleaved=False)
    start, finish = rows[0]['from'], rows[-1]['to']
    label = f'Sentiero Italia {index}/{len(SECTIONS)} {start}–{finish}'
    directory = ROOT / 'regions' / region
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection('Sentiero Italia', display))
    write(directory / 'coverage.geojson',
          feature_collection('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    route_sources = [{
        'code': row['code'], 'from': row['from'], 'to': row['to'],
        'url': row['url'], 'pageSHA256': row['pageSHA256'],
        'featureSHA256': row['featureSHA256'],
    } for row in rows]
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-official-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'reference': {'url': REFERENCE_URL, 'purpose': 'Official route scope'},
        'routeSources': route_sources, 'attribution': OFFICIAL_ATTRIBUTION,
        'bufferMetres': BUFFER_METRES, 'bufferCRS': crs,
        'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('Every line is extracted from an official CAI stage page. '
                 'Branches and genuine gaps are preserved; no straight connectors are invented.'),
    })
    longest = max(metric.geoms, key=lambda line: line.length) \
        if hasattr(metric, 'geoms') else metric
    points = [transform(line_interpolate_point(longest, f, normalized=True),
                        unproject, interleaved=False) for f in (0, .5, 1)]
    stops = {key: (name, point.x, point.y) for key, name, point in zip(
        ('start', 'middle', 'finish'), (start, 'Route midpoint', finish), points)}
    coverage = (f'The official Sentiero Italia CAI stages from {start} to {finish}, '
                'with 10 km of offline topographic coverage on each side of every mapped line.')
    prepare_profile(region, {
        'label': label, 'bundle': label.replace('–', '-').replace('/', '-').replace(' ', '-'),
        'family': 5212 + index, 'zone': zone,
        'bounds': list(corridor.bounds), 'date': SNAPSHOT,
        'sources': list(sources), 'base': ITALY_BASE,
        'overrides': {}, 'cache': CACHE, 'terrain_cache': CACHE,
        'language': 'it',
        'glyphs': ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                   'ÀÈÉÌÒÙàèéìòùÇç·’'),
        'coverage': coverage, 'destinations': stops, 'inspection': [],
    })
    profile_path = directory / 'region.json'
    metadata = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    # Keep the catalogue/preview centre on the route. A geometric centroid can
    # fall in the sea for island routes or between disconnected official
    # variants, outside both the source polygon and the rendered corridor.
    centre = points[1]
    metadata.update({
        'country': 'Italy', 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES, 'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': 'Sentiero Italia',
        'boundaryAttribution': OFFICIAL_ATTRIBUTION,
        'garminUseSourceOutline': True, 'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True, 'requireSummitFeatures': True,
        'overviewLandAnchors': {'route centre': [centre.x, centre.y]},
        'destinations': {**metadata['destinations'], 'island': [centre.x, centre.y, 8]},
        'garminName': ('OpenBareMap ' + label)[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000,
                       ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000,
                       ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry',
                                  'cycling_route', 'island_name', 'boundary',
                                  'hiking_route', 'natural_line'],
    })
    write(profile_path, metadata)
    print(f'{label}: {metric.length / 1000:,.1f} km; {len(rows)} official stages', flush=True)


def register(specs):
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    by_label = {row['label']: row for row in groups}
    for index, short, _rows, _sources, group in specs:
        region = slug(index, short)
        family = 5212 + index
        identity = {'familyId': family, 'productId': 1,
                    'tileStartId': family * 10_000 + 1,
                    'tileEndId': family * 10_000 + 9_999}
        if identities.get(region, identity) != identity or any(
                key != region and row['familyId'] == family
                for key, row in identities.items()):
            raise ValueError(f'{region}: Garmin family ID {family} is already assigned')
        identities[region] = identity
        label = json.loads((ROOT / 'regions' / region / 'region.json').read_text())['label']
        previews[region] = {'id': region, 'label': label, 'url': preview_url(region)}
        if region not in by_label[group]['regions']:
            by_label[group]['regions'].append(region)
    write(identities_path, identities)
    write(previews_path, list(previews.values()))
    write(groups_path, groups)


def main():
    record = acquire()
    by_letter = {}
    for row in record['stages']:
        by_letter.setdefault(row['code'].split()[1][0], []).append(row)
    specs = []
    for index, (letter, slice_, short, sources, group) in enumerate(SECTIONS, 1):
        rows = by_letter[letter][slice(*slice_)] if slice_ else by_letter[letter]
        specs.append((index, short, rows, sources, group))
    expected = tuple(slug(index, short) for index, (_letter, _slice, short, _sources, _group)
                     in enumerate(SECTIONS, 1))
    if expected != SENTIERO_ITALIA:
        raise ValueError('Sentiero Italia registry and preparation order differ')
    if sum(len(rows) for _index, _short, rows, _sources, _group in specs) != 499:
        raise ValueError('Not every official CAI stage was assigned exactly once')
    for args in specs:
        prepare(*args)
    register(specs)
    print(f'Prepared {len(specs)} Sentiero Italia formal route-corridor editions.')


if __name__ == '__main__':
    main()
