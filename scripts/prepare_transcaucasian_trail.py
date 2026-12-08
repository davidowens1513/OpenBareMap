#!/usr/bin/env python3
"""Prepare the officially published, implemented Transcaucasian Trail sections."""

from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import shutil
import urllib.request
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import box, line_interpolate_point, line_merge, transform
from shapely.geometry import LineString, MultiLineString, MultiPoint

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare
from prepare_iberian_caminos import feature, save_collection
from regions import TRANSCAUCASIAN_TRAIL
from stage_mountain_editions import preview_url


SOURCE_DATE = '2026-12-06'
INPUTS = ROOT / 'data/regions/transcaucasian-trail-inputs/routes'
TCT = 'https://transcaucasiantrail.org/en/hike/'
CALTOPO = 'https://caltopo.com/m/'
ARMENIA_BASE = 'https://download.geofabrik.de/asia/armenia/'
GEORGIA_BASE = 'https://download.geofabrik.de/europe/georgia/'
AZERBAIJAN_BASE = 'https://download.geofabrik.de/asia/azerbaijan/'
TCT_CREDIT = 'Route alignment: Transcaucasian Trail Association; official downloadable GPS data.'

ARMENIAN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzԱԲԳԴԵԶԷԸԹԺԻԼԽԾԿՀՁՂՃՄՅՆՇՈՉՊՋՌՍՎՏՐՑՒՓՔՕՖաբգդեզէըթժիլխծկհձղճմյնշոչպջռսվտրցւփքօֆև'
GEORGIAN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzაბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ'
AZERI = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÇƏĞİÖŞÜçəğıöşü'


def gdrive(identifier):
    return f'https://drive.usercontent.google.com/download?id={identifier}&export=download&confirm=t'


EDITIONS = {
    'transcaucasian-dilijan': {
        'label': 'Transcaucasian Trail 1/12 Dilijan', 'bundle': 'TCT-Dilijan', 'family': 5043, 'zone': 38,
        'country': 'Armenia', 'sources': ['armenia'], 'base': ARMENIA_BASE,
        'cache': 'transcaucasian-armenia-inputs', 'language': 'hy', 'glyphs': ARMENIAN,
        'guide': TCT + 'dilijan-national-park-armenia/',
        'download': gdrive('1yt4gKqvTvloJFzTkicO_-QrSzpkDqTFp'), 'kind': 'gpx',
        'selector': 'TCT / Armenia / Dilijan National Park', 'publishedKm': 85,
        'start': 'Gosh area', 'middle': 'Dilijan National Park', 'finish': 'Hovk area',
        'inspection': ['Dilijan'],
        'coverage': 'The published 85 km Transcaucasian Trail section through Dilijan National Park, including the Gosh, Haghartsin, Dilijan and Hovk areas.',
    },
    'transcaucasian-gegham-mountains': {
        'label': 'Transcaucasian Trail 2/12 Gegham Mountains', 'bundle': 'TCT-Gegham-Mountains', 'family': 5044, 'zone': 38,
        'country': 'Armenia', 'sources': ['armenia'], 'base': ARMENIA_BASE,
        'cache': 'transcaucasian-armenia-inputs', 'language': 'hy', 'glyphs': ARMENIAN,
        'guide': TCT + 'gegham-mountains-armenia/',
        'download': gdrive('1vTc2aNo4u-2dlSpHMgHcBKXHgHR6NXGT'), 'kind': 'gpx',
        'selector': 'TCT / Armenia / Geghama Mountains', 'publishedKm': 114,
        'start': 'Selim Caravanserai', 'middle': 'Mount Azhdahak area', 'finish': 'Sevan',
        'inspection': ['Sevan'],
        'coverage': 'The published Transcaucasian Trail crossing of the Gegham Mountains between Selim Caravanserai and Sevan, including Mount Azhdahak.',
    },
    'transcaucasian-vayots-dzor': {
        'label': 'Transcaucasian Trail 3/12 Vayots Dzor', 'bundle': 'TCT-Vayots-Dzor', 'family': 5045, 'zone': 38,
        'country': 'Armenia', 'sources': ['armenia'], 'base': ARMENIA_BASE,
        'cache': 'transcaucasian-armenia-inputs', 'language': 'hy', 'glyphs': ARMENIAN,
        'guide': TCT + 'vayots-dzor-armenia/', 'download': CALTOPO + 'JP89NUB?format=kml',
        'kind': 'kml', 'selector': 'Yeghegnadzor–Sisian (TCT Armenia Southbound)', 'publishedKm': 181,
        'start': 'Yeghegnadzor', 'middle': 'Vayots Dzor highlands', 'finish': 'Sisian',
        'inspection': ['Yeghegnadzor', 'Sisian'],
        'coverage': 'The published Transcaucasian Trail through Vayots Dzor from Yeghegnadzor to Sisian, including the principal canyon, village and highland stages.',
    },
    'transcaucasian-upper-svaneti': {
        'label': 'Transcaucasian Trail 4/12 Upper Svaneti', 'bundle': 'TCT-Upper-Svaneti', 'family': 5046, 'zone': 38,
        'country': 'Georgia', 'sources': ['georgia'], 'base': GEORGIA_BASE,
        'cache': 'transcaucasian-georgia-inputs', 'language': 'ka', 'glyphs': GEORGIAN,
        'guide': TCT + 'upper-svaneti-georgia/', 'download': CALTOPO + '27711?format=kml',
        'kind': 'kml', 'selector': 'TCT Upper Svaneti - West to East', 'publishedKm': 140,
        'start': 'Kvemo Marghi', 'middle': 'Mestia', 'finish': 'Ushguli',
        'inspection': ['Mestia', 'Ushguli'],
        'coverage': 'The complete published Upper Svaneti stage of the Transcaucasian Trail from Kvemo Marghi through Mestia and Adishi to Ushguli.',
    },
    'transcaucasian-imereti-racha': {
        'label': 'Transcaucasian Trail 5/12 Imereti–Racha', 'bundle': 'TCT-Imereti-Racha', 'family': 5047, 'zone': 38,
        'country': 'Georgia', 'sources': ['georgia'], 'base': GEORGIA_BASE,
        'cache': 'transcaucasian-georgia-inputs', 'language': 'ka', 'glyphs': GEORGIAN,
        'guide': TCT + 'imereti-to-racha-georgia/', 'download': CALTOPO + '1A5CC?format=kml',
        'kind': 'kml', 'selector': 'Southbound Transcaucasian Trail: Imereti-Racha', 'publishedKm': 74,
        'start': 'Oni', 'middle': 'Imereti–Racha ridge', 'finish': 'Tbilisi–Sachkhere road',
        'inspection': ['Oni'],
        'coverage': 'The complete published Transcaucasian Trail section between Oni in Racha and the Tbilisi–Sachkhere road in Imereti, via Drbo.',
    },
    'transcaucasian-samtskhe-javakheti': {
        'label': 'Transcaucasian Trail 6/12 Samtskhe-Javakheti', 'bundle': 'TCT-Samtskhe-Javakheti', 'family': 5048, 'zone': 38,
        'country': 'Georgia', 'sources': ['georgia'], 'base': GEORGIA_BASE,
        'cache': 'transcaucasian-georgia-inputs', 'language': 'ka', 'glyphs': GEORGIAN,
        'guide': TCT + 'samtskhe-javakheti-georgia/', 'download': CALTOPO + 'FEK39NC?format=kml',
        'kind': 'kml', 'selector': 'SOBO: TCT Samtskhe-Javakheti', 'publishedKm': 102,
        'start': 'Borjomi', 'middle': 'Lake Tabatskuri', 'finish': 'Gandzani',
        'inspection': ['Borjomi'],
        'coverage': 'The open 102 km Transcaucasian Trail stage from Borjomi to Gandzani across the Abul-Samsari volcanic range and Lake Tabatskuri.',
    },
    'transcaucasian-siyazan': {
        'label': 'Transcaucasian Trail 7/12 Siyazan', 'bundle': 'TCT-Siyazan', 'family': 5049, 'zone': 39,
        'country': 'Azerbaijan', 'sources': ['azerbaijan'], 'base': AZERBAIJAN_BASE,
        'cache': 'transcaucasian-azerbaijan-inputs', 'language': 'az', 'glyphs': AZERI,
        'guide': TCT + 'siyazan-azerbaijan/', 'download': CALTOPO + '63D18EF?format=kml',
        'kind': 'kml', 'selector': 'Siyazan Section WEBO', 'publishedKm': 130,
        'start': 'Besh Barmag', 'middle': 'Siyazan highlands', 'finish': 'Afurja',
        'inspection': [],
        'coverage': 'The published 130 km Siyazan section of the Transcaucasian Trail from Besh Barmag through the coastal foothills to Afurja.',
    },
    'transcaucasian-guba': {
        'label': 'Transcaucasian Trail 8/12 Guba', 'bundle': 'TCT-Guba', 'family': 5050, 'zone': 39,
        'country': 'Azerbaijan', 'sources': ['azerbaijan'], 'base': AZERBAIJAN_BASE,
        'cache': 'transcaucasian-azerbaijan-inputs', 'language': 'az', 'glyphs': AZERI,
        'guide': TCT + 'guba-azerbaijan/', 'download': CALTOPO + '42TPHD6?format=kml',
        'kind': 'kml', 'selector': 'Guba Full WEBO', 'publishedKm': 120,
        'start': 'Afurja', 'middle': 'Khinalig', 'finish': 'Laza',
        'inspection': [],
        'coverage': 'The complete published Guba section of the Transcaucasian Trail from Afurja through Budug, Griz and Khinalig to Laza.',
    },
    'transcaucasian-gabala-oghuz': {
        'label': 'Transcaucasian Trail 9/12 Gabala & Oghuz', 'bundle': 'TCT-Gabala-Oghuz', 'family': 5051, 'zone': 39,
        'country': 'Azerbaijan', 'sources': ['azerbaijan'], 'base': AZERBAIJAN_BASE,
        'cache': 'transcaucasian-azerbaijan-inputs', 'language': 'az', 'glyphs': AZERI,
        'guide': TCT + 'gabala-oghuz-azerbaijan/', 'download': CALTOPO + 'M8PK01H?format=kml',
        'kind': 'kml', 'selector': 'Gabala Section WEBO', 'publishedKm': 73,
        'start': 'Laza', 'middle': 'Gabala–Oghuz highlands', 'finish': 'Xalxal',
        'inspection': [],
        'coverage': 'The complete published Gabala–Oghuz section of the Transcaucasian Trail from Laza through Qamarvan and Abrix to Xalxal.',
    },
    'transcaucasian-sheki': {
        'label': 'Transcaucasian Trail 10/12 Sheki', 'bundle': 'TCT-Sheki', 'family': 5052, 'zone': 38,
        'country': 'Azerbaijan', 'sources': ['azerbaijan'], 'base': AZERBAIJAN_BASE,
        'cache': 'transcaucasian-azerbaijan-inputs', 'language': 'az', 'glyphs': AZERI,
        'guide': TCT + 'sheki-azerbaijan/', 'download': CALTOPO + 'NANRN0H?format=kml',
        'kind': 'kml', 'selector': 'Sheki Section WEBO', 'publishedKm': 94,
        'start': 'Gashgachay', 'middle': 'Sheki', 'finish': 'Dashagil area',
        'inspection': [],
        'coverage': 'The complete published Sheki section of the Transcaucasian Trail through Gashgachay, Kish, Sheki and the Greater Caucasus foothills.',
    },
    'transcaucasian-gakh': {
        'label': 'Transcaucasian Trail 11/12 Gakh', 'bundle': 'TCT-Gakh', 'family': 5053, 'zone': 38,
        'country': 'Azerbaijan', 'sources': ['azerbaijan'], 'base': AZERBAIJAN_BASE,
        'cache': 'transcaucasian-azerbaijan-inputs', 'language': 'az', 'glyphs': AZERI,
        'guide': TCT + 'gakh-azerbaijan/', 'download': CALTOPO + '0QB26CE?format=kml',
        'kind': 'kml', 'selector': 'Gakh Section WEBO', 'publishedKm': 61,
        'start': 'Gashgachay', 'middle': 'Ilisu', 'finish': 'Mamrukh',
        'inspection': [],
        'coverage': 'The complete published Gakh section of the Transcaucasian Trail from Gashgachay through Ilisu and the high pastures to Mamrukh.',
    },
    'transcaucasian-zagatala': {
        'label': 'Transcaucasian Trail 12/12 Zagatala', 'bundle': 'TCT-Zagatala', 'family': 5054, 'zone': 38,
        'country': 'Azerbaijan', 'sources': ['azerbaijan'], 'base': AZERBAIJAN_BASE,
        'cache': 'transcaucasian-azerbaijan-inputs', 'language': 'az', 'glyphs': AZERI,
        'guide': TCT + 'zagatala-azerbaijan/', 'download': CALTOPO + '1EJK7R1?format=kml',
        'kind': 'kml', 'selector': 'Zagatala Section WEBO', 'publishedKm': 73,
        'start': 'Mamrukh', 'middle': 'Zaqatala', 'finish': 'Gabizdara',
        'inspection': [],
        'coverage': 'The complete published Zagatala section of the Transcaucasian Trail from Mamrukh through Mishlesh, Zaqatala and Jar to Gabizdara.',
    },
}


def download(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file():
        request = urllib.request.Request(url, headers={'User-Agent': 'OpenBareMap/2.0 (+https://openbaremap.com)'})
        temporary = path.with_suffix(path.suffix + '.part')
        with urllib.request.urlopen(request, timeout=300) as source, temporary.open('wb') as output:
            shutil.copyfileobj(source, output)
        temporary.replace(path)
    return {'url': url, 'bytes': path.stat().st_size, 'sha256': digest(path)}


def gpx_route(path, selector):
    root = ET.parse(path).getroot()
    tracks = [track for track in root.findall('.//{*}trk') if track.findtext('{*}name') == selector]
    if len(tracks) != 1:
        raise ValueError(f'{path}: expected one GPX track named {selector!r}')
    lines = []
    for segment in tracks[0].findall('.//{*}trkseg'):
        coordinates = [(float(point.attrib['lon']), float(point.attrib['lat']))
                       for point in segment.findall('{*}trkpt')]
        if len(coordinates) > 1:
            lines.append(LineString(coordinates))
    return lines[0] if len(lines) == 1 else line_merge(MultiLineString(lines))


def kml_route(path, selector):
    namespace = {'k': 'http://www.opengis.net/kml/2.2'}
    root = ET.parse(path).getroot()
    placemarks = [item for item in root.findall('.//k:Placemark', namespace)
                  if item.findtext('k:name', default='', namespaces=namespace) == selector]
    if len(placemarks) != 1:
        raise ValueError(f'{path}: expected one KML placemark named {selector!r}')
    lines = []
    for item in placemarks[0].findall('.//k:LineString/k:coordinates', namespace):
        coordinates = []
        for coordinate in (item.text or '').split():
            longitude, latitude, *_ = coordinate.split(',')
            coordinates.append((float(longitude), float(latitude)))
        if len(coordinates) > 1:
            lines.append(LineString(coordinates))
    return lines[0] if len(lines) == 1 else line_merge(MultiLineString(lines))


def route_source(slug, edition):
    suffix = edition['kind']
    path = INPUTS / f'{slug}.{suffix}'
    record = download(edition['download'], path)
    route = gpx_route(path, edition['selector']) if suffix == 'gpx' else kml_route(path, edition['selector'])
    if route.is_empty or route.geom_type not in {'LineString', 'MultiLineString'}:
        raise ValueError(f'{slug}: official route export contains no usable line')
    return route, {**record, 'selector': edition['selector'], 'officialGuide': edition['guide']}


def route_point(route, fraction):
    point = line_interpolate_point(route, fraction, normalized=True)
    return point.x, point.y


def prepare_route(slug, edition):
    route, source = route_source(slug, edition)
    crs = f'EPSG:{32600 + edition["zone"]}'
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    projected = transform(route, forward, interleaved=False)
    length_km = projected.length / 1000
    if not edition['publishedKm'] * 0.85 <= length_km <= edition['publishedKm'] * 1.15:
        raise ValueError(f'{slug}: {length_km:.1f} km differs from the published {edition["publishedKm"]} km')
    # CalTopo exports retain dense recorded points. One-hundred-metre
    # simplification is immaterial beside a 10 km coverage buffer and prevents
    # the world-mask difference from carrying millions of redundant vertices.
    corridor_route = projected.simplify(100, preserve_topology=False)
    corridor = corridor_route.buffer(10_000, quad_segs=16)
    coverage = transform(corridor, reverse, interleaved=False)
    sample_count = max(2, ceil(length_km))
    samples = MultiPoint([
        line_interpolate_point(projected, index / sample_count, normalized=True)
        for index in range(sample_count + 1)
    ])
    if not coverage.is_valid or not corridor.covers(samples):
        raise ValueError(f'{slug}: invalid route corridor')

    stops = {
        'start': (edition['start'], *route_point(route, 0)),
        'middle': (edition['middle'], *route_point(route, 0.5)),
        'finish': (edition['finish'], *route_point(route, 1)),
    }
    out = ROOT / 'regions' / slug
    out.mkdir(parents=True, exist_ok=True)
    overlay = transform(projected.simplify(5, preserve_topology=False), reverse, interleaved=False)
    save_collection(out / 'transcaucasian-trail-route.geojson', [feature('Transcaucasian Trail', overlay)])
    save_collection(out / 'coverage.geojson', [feature('10 km Transcaucasian Trail corridor', coverage)])
    save_collection(out / 'coverage-mask.geojson',
                    [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
    save_collection(out / 'park-boundary.geojson', [])
    write(out / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'sources': [source],
        'reference': {'url': edition['guide'], 'purpose': 'Official implemented section guide and status'},
        'attribution': TCT_CREDIT,
        'bufferMetres': 10_000, 'bufferCRS': crs,
        'publishedDistanceKilometres': edition['publishedKm'],
        'routeLengthKilometres': round(length_km, 2),
        'coverageSquareKilometres': round(corridor.area / 1e6, 1),
        'routeSHA256': digest(out / 'transcaucasian-trail-route.geojson'),
        'coverageSHA256': digest(out / 'coverage.geojson'),
        'note': 'Only the primary route placemark or track in the official implemented-section download is used. Side trips, unpublished connections and inferred straight connectors are excluded.',
    })

    config = {
        **edition, 'bounds': list(coverage.bounds), 'date': SOURCE_DATE,
        'destinations': stops, 'terrain_cache': 'transcaucasian-trail-inputs', 'ice': True,
    }
    prepare(slug, config)
    profile_path = out / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor.bounds
    centre = route_point(route, 0.5)
    profile.update(
        projectedCRS=crs, gridCRS=crs, gridName=f'WGS 84 / UTM zone {edition["zone"]}N',
        gridExtent=[floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                    floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        routeCorridor=True, routeBufferMetres=10_000, routeContinuityMaxMetres=100,
        coverageBoundary=True, coverageBoundaryLabel='10 km map coverage limit',
        routeOverlayId='transcaucasian-trail-route', routeOverlayLabel='Transcaucasian Trail',
        boundaryAttribution=TCT_CREDIT,
        copernicusFallback='mapzen',
        destinations={**profile['destinations'], 'island': [*centre, 8]},
        garminName=('OpenBareMap ' + edition['label'])[:50],
        optionalBasemapLayers=[
            'water_name', 'cycling_route', 'ferry', 'island_name',
            'railway', 'station', 'hiking_route', 'boundary', 'natural_line',
        ],
    )
    write(profile_path, profile)
    print(f'{edition["label"]}: {length_km:.1f} km official route, {corridor.area / 1e6:.0f} km² corridor')


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, edition in EDITIONS.items():
        family = edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10_000 + 9_999, 'tileStartId': family * 10_000 + 1}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    identities_path.write_text(json.dumps(identities, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    caucasus = next(group for group in groups if group['label'] == 'Caucasus')
    caucasus['regions'].extend(slug for slug in EDITIONS if slug not in caucasus['regions'])
    groups_path.write_text('[\n' + ',\n'.join(
        '  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {item['id']: item for item in json.loads(previews_path.read_text())}
    for slug, edition in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': edition['label'], 'url': preview_url(slug)}
    previews_path.write_text(json.dumps(list(previews.values()), ensure_ascii=True, indent=2) + '\n')


def main():
    if tuple(EDITIONS) != TRANSCAUCASIAN_TRAIL:
        raise ValueError('Transcaucasian Trail edition order differs from the region registry')
    for slug, edition in EDITIONS.items():
        prepare_route(slug, edition)
    register()
    print('Prepared 12 implemented Transcaucasian Trail sections with Garmin families 5043–5054.')


if __name__ == '__main__':
    main()
