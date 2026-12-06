#!/usr/bin/env python3
"""Prepare five complete pilgrimage routes and four geographic area maps."""

from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import re
import shutil
import urllib.request
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import Point, box, line_merge, transform, union_all
from shapely.geometry import LineString

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare
from prepare_iberian_caminos import feature, save_collection
from regions import PILGRIMAGE_AND_AREA_MAPS
from stage_mountain_editions import preview_url


SOURCE_DATE = '2026-12-04'
INPUTS = ROOT / 'data/regions/pilgrimage-and-area-inputs'
OSM_CREDIT = 'OpenStreetMap contributors, ODbL'
EUROPE = 'https://download.geofabrik.de/europe/'
GEOFABRIK = 'https://download.geofabrik.de/'

IGNACIANO = [
    '2019/01/1-Loyola-Zumarraga-2017.gpx', '2019/02/2-Zumarraga-Arantzazu-2017.gpx',
    '2019/03/3-Arantzazu-Araia-2017.gpx', '2019/03/4-Araia-Alda-2017.gpx',
    '2019/03/5-Alda-Genevilla-2017.gpx', '2019/03/6-Genevilla-Laguardia-2017.gpx',
    '2022/02/7-oficial-ci-laguardia-navarrete-2022.gpx', '2019/03/8-Navarrete-Logrono-2017.gpx',
    '2019/03/9-Logrono-Alcanadre-2017.gpx', '2025/10/camino-ignaciano-oficial-10-alcanadre-calahorra.gpx',
    '2019/03/11-Calahorra-Alfaro-2017.gpx', '2019/03/12-Alfaro-Tudela-2017.gpx',
    '2025/10/camino-ignaciano-oficial-13-tudela-gallur.gpx', '2019/03/14-Gallur-Alagon-2017.gpx',
    '2019/03/15-Alagon-Zaragoza-2017.gpx', '2019/03/16-Zaragoza-Fuentes-de-Ebro-2017.gpx',
    '2019/03/17-Fuentes-Venta-de-Santa-Lucia-2017.gpx', '2019/03/18-Venta-Bujaraloz-2017.gpx',
    '2019/03/19-Bujaraloz-Candasnos-2017.gpx', '2019/03/20-Candasnos-Fraga-2017.gpx',
    '2019/03/21-Fraga-Lleida-2017.gpx', '2019/03/22-Lleida-Palau-Anglesola-2017.gpx',
    '2019/03/23-Palau-Anglesola-Verdu-2017.gpx', '2019/03/24-Verdu-Cervera-2017.gpx',
    '2019/03/25-Cervera-Igualada-2017-1.gpx', '2021/11/Etapa-25B-GPX.gpx',
    '2019/03/26-Igualada-Montserrat-2017.gpx', '2019/03/27-Montserrat-Manresa-2017.gpx',
]

ROUTES = {
    'via-podiensis': dict(
        label='Via Podiensis', bundle='Via-Podiensis', family=5006, zone=31, language='fr',
        relations=(138227,), route_label='Via Podiensis / GR 65',
        reference='https://www.prefectures-regions.gouv.fr/irecontenu/telechargement/86455/556107/file/DP%20des%20Chemins%20a%CC%80%20vivre2021-2022%20Web%20.pdf',
        sources=['auvergne', 'midi-pyrenees', 'aquitaine'], base=EUROPE + 'france/',
        cache='via-tolosana-camino-aragones',
        inspection=['Le Puy-en-Velay', 'Cahors'],
        stops={'le-puy': ('Le Puy-en-Velay', 3.8858, 45.0437), 'conques': ('Conques', 2.3965, 44.5997),
               'cahors': ('Cahors', 1.4419, 44.4475), 'moissac': ('Moissac', 1.0853, 44.1047),
               'saint-jean': ('Saint-Jean-Pied-de-Port', -1.2379, 43.1631)},
        coverage='The complete Via Podiensis from Le Puy-en-Velay to Saint-Jean-Pied-de-Port, including mapped alternatives, with a 10 km route corridor.'),
    'via-tolosana-camino-aragones': dict(
        label='Via Tolosana & Camino Aragonés', bundle='Via-Tolosana-Camino-Aragones', family=5007,
        zone=31, language='es', relations=(389715, 2163936, 2163937, 2171174),
        route_label='Via Tolosana / Camino Aragonés',
        reference='https://www.chemins-compostelle.com/voie/voie-darles/',
        sources=['provence-alpes-cote-d-azur', 'languedoc-roussillon', 'midi-pyrenees', 'aquitaine', 'spain'],
        base=EUROPE,
        inspection=['Arles', 'Toulouse'],
        overrides={s: EUROPE + 'france/' + s + '/' for s in ('provence-alpes-cote-d-azur', 'languedoc-roussillon', 'midi-pyrenees', 'aquitaine')} | {'spain': EUROPE + 'spain/'},
        stops={'arles': ('Arles', 4.6278, 43.6767), 'montpellier': ('Montpellier', 3.8767, 43.6112),
               'toulouse': ('Toulouse', 1.4442, 43.6047), 'oloron': ('Oloron-Sainte-Marie', -0.6067, 43.1944),
               'somport': ('Somport Pass', -0.5575, 42.7951), 'jaca': ('Jaca', -0.549, 42.570),
               'puente': ('Puente la Reina', -1.815, 42.672)},
        coverage='The Via Tolosana from Arles to Somport and the Camino Aragonés onward to Puente la Reina, including the San Juan de la Peña variant, with a 10 km corridor.'),
    'via-di-francesco': dict(
        label='Via di Francesco', bundle='Via-di-Francesco', family=5008, zone=33, language='it',
        relations=(6689530,), route_label='Via di Francesco',
        reference='https://www.italia.it/en/italy/things-to-do/via-di-francesco-itinerary-la-verna-assisi',
        sources=['centro'], base=EUROPE + 'italy/centro/',
        inspection=['Assisi', 'Rome'],
        stops={'la-verna': ('La Verna', 11.9318, 43.7070), 'gubbio': ('Gubbio', 12.5775, 43.3510),
               'assisi': ('Assisi', 12.6167, 43.0707), 'rieti': ('Rieti', 12.8628, 42.4045),
               'rome': ('Rome', 12.4964, 41.9028)},
        coverage='The complete Via di Francesco from La Verna through Assisi and Rieti to Rome, including mapped variants, with a 10 km route corridor.'),
    'camino-ignaciano': dict(
        label='Camino Ignaciano', bundle='Camino-Ignaciano', family=5009, zone=30, language='es',
        gpx=['https://caminoignaciano.org/wp-content/uploads/' + path for path in IGNACIANO],
        route_label='Camino Ignaciano', reference='https://caminoignaciano.org/en/',
        sources=['spain'], base=EUROPE + 'spain/', cache='via-tolosana-camino-aragones',
        inspection=['Zaragoza', 'Lleida'],
        stops={'loyola': ('Loyola', -2.2827, 43.1742), 'laguardia': ('Laguardia', -2.585, 42.554),
               'zaragoza': ('Zaragoza', -0.889, 41.6488), 'lleida': ('Lleida', 0.620, 41.6176),
               'montserrat': ('Montserrat', 1.837, 41.593), 'manresa': ('Manresa', 1.823, 41.728)},
        coverage='All 27 official Camino Ignaciano stages from Loyola to Manresa plus the official stage 25B variant, with a 10 km corridor.'),
    'fatima-ways': dict(
        label='Fátima Ways', bundle='Fatima-Ways', family=5010, zone=29, language='pt',
        gpx=['https://caminhosdefatima.org/_cf/wp-content/uploads/2023/11/CaminhoTejo_05_04_2023.gpx',
             'https://caminhosdefatima.org/_cf/wp-content/uploads/2023/11/CaminhodaNazare_completo.gpx',
             'https://caminhosdefatima.org/_cf/wp-content/uploads/2023/11/caminho-do-norte-completo.gpx',
             'https://caminhosdefatima.org/_cf/wp-content/uploads/2024/06/Caminhos-dos-Candeeiros_track2021.gpx'],
        route_label='Fátima Ways', reference='https://caminhosdefatima.org/en/fatima-walking-routes/',
        sources=['portugal'], base=EUROPE + 'portugal/',
        inspection=['Coimbra', 'Fátima'],
        stops={'lisbon': ('Lisbon', -9.1393, 38.7223), 'nazare': ('Nazaré', -9.0684, 39.6012),
               'coimbra': ('Coimbra', -8.4292, 40.2033), 'fatima': ('Fátima', -8.6719, 39.6258)},
        coverage='The four Fátima Ways with official downloadable tracks: Tagus, Nazaré, North and Candeeiros, each shown in full with a 10 km corridor.'),
}

AREAS = {
    'quebrada-de-humahuaca': dict(label='Quebrada de Humahuaca', bundle='Quebrada-de-Humahuaca', family=5011, zone=20,
        bounds=[-65.82, -24.05, -64.98, -22.45], language='es', sources=['argentina'], base=GEOFABRIK + 'south-america/argentina/',
        coverage='The Quebrada de Humahuaca and its highland approaches, from Purmamarca and Tilcara through Humahuaca to Hornocal and Iruya.',
        stops={'purmamarca': ('Purmamarca', -65.499, -23.747), 'tilcara': ('Tilcara', -65.395, -23.577), 'humahuaca': ('Humahuaca', -65.350, -23.205), 'hornocal': ('Serranía de Hornocal', -65.166, -23.256), 'iruya': ('Iruya', -65.218, -22.790)}),
    'mount-kenya': dict(label='Mount Kenya', bundle='Mount-Kenya', family=5012, zone=37,
        bounds=[36.92, -0.58, 37.72, 0.24], language='en', sources=['kenya'], base=GEOFABRIK + 'africa/kenya/', ice=True,
        coverage='Mount Kenya National Park and the main Sirimon, Naro Moru, Burguret and Chogoria approaches, including the summit massif and surrounding towns.',
        stops={'nanyuki': ('Nanyuki', 37.073, 0.017), 'sirimon': ('Sirimon Gate', 37.109, 0.002), 'batian': ('Batian', 37.307, -0.152), 'naromoru': ('Naro Moru', 37.150, -0.164), 'chogoria': ('Chogoria', 37.475, -0.229)}),
    'mount-fuji-five-lakes': dict(label='Mount Fuji & Five Lakes', bundle='Mount-Fuji-Five-Lakes', family=5013, zone=54,
        bounds=[138.42, 35.10, 139.18, 35.82], language='ja', sources=['chubu', 'kanto'], base=GEOFABRIK + 'asia/japan/chubu/', overrides={'kanto': GEOFABRIK + 'asia/japan/kanto/'},
        coverage='Mount Fuji, its principal ascent routes and the Fuji Five Lakes: Kawaguchi, Yamanaka, Sai, Shōji and Motosu.',
        stops={'fuji': ('Mount Fuji', 138.7274, 35.3606), 'kawaguchi': ('Lake Kawaguchi', 138.756, 35.517), 'yamanaka': ('Lake Yamanaka', 138.882, 35.422), 'sai': ('Lake Sai', 138.687, 35.498), 'shoji': ('Lake Shōji', 138.609, 35.489), 'motosu': ('Lake Motosu', 138.587, 35.463)}),
    'tiger-leaping-gorge': dict(label='Tiger Leaping Gorge', bundle='Tiger-Leaping-Gorge', family=5014, zone=47,
        bounds=[99.30, 26.72, 100.30, 27.72], language='zh', sources=['china'], base=GEOFABRIK + 'asia/china/',
        coverage='Tiger Leaping Gorge between the Jade Dragon and Haba Snow Mountains, including Qiaotou, the High Trail, Walnut Garden and the approaches from Lijiang and Shangri-La.',
        stops={'qiaotou': ('Qiaotou', 99.954, 27.168), 'upper-gorge': ('Upper Tiger Leaping Gorge', 100.088, 27.193), 'walnut': ('Walnut Garden', 100.111, 27.245), 'haba': ('Haba Snow Mountain', 100.105, 27.339), 'lijiang': ('Lijiang', 100.227, 26.856)}),
}


def download(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        request = urllib.request.Request(url, headers={'User-Agent': 'OpenBareMap/2.0 (+https://openbaremap.com)'})
        part = path.with_suffix(path.suffix + '.part')
        with urllib.request.urlopen(request, timeout=120) as source, part.open('wb') as output:
            shutil.copyfileobj(source, output)
        part.replace(path)
    return {'url': url, 'bytes': path.stat().st_size, 'sha256': digest(path)}


def osm_relations(ids):
    pending, seen, ways, nodes, versions, records = list(ids), set(), {}, {}, {}, []
    while pending:
        relation_id = pending.pop(0)
        if relation_id in seen:
            continue
        seen.add(relation_id)
        url = f'https://api.openstreetmap.org/api/0.6/relation/{relation_id}/full'
        path = INPUTS / 'osm-relations' / f'{relation_id}.osm'
        records.append({'relation': relation_id, **download(url, path)})
        # A few official files contain spaces before the XML declaration.
        root = ET.fromstring(path.read_bytes().lstrip())
        for node in root.findall('node'):
            nodes[int(node.attrib['id'])] = (float(node.attrib['lon']), float(node.attrib['lat']))
        for way in root.findall('way'):
            ways[int(way.attrib['id'])] = [int(nd.attrib['ref']) for nd in way.findall('nd')]
        for relation in root.findall('relation'):
            rid = int(relation.attrib['id'])
            versions[rid] = int(relation.attrib['version'])
            if rid == relation_id:
                pending.extend(int(member.attrib['ref']) for member in relation.findall('member')
                               if member.attrib['type'] == 'relation')
    member_ways = set()
    for relation_id in seen:
        root = ET.parse(INPUTS / 'osm-relations' / f'{relation_id}.osm').getroot()
        target = next(row for row in root.findall('relation') if int(row.attrib['id']) == relation_id)
        member_ways.update(int(member.attrib['ref']) for member in target.findall('member')
                           if member.attrib['type'] == 'way')
    missing = [way for way in member_ways if way not in ways or any(node not in nodes for node in ways[way])]
    if missing:
        raise ValueError(f'OSM relation bundle is missing {len(missing)} route ways')
    lines = [LineString([nodes[node] for node in ways[way]]) for way in member_ways if len(ways[way]) > 1]
    return line_merge(union_all(lines)), records, versions


def gpx_routes(urls, slug):
    lines, records = [], []
    for index, url in enumerate(urls, 1):
        path = INPUTS / 'gpx' / slug / f'{index:02d}.gpx'
        records.append(download(url, path))
        try:
            root = ET.fromstring(path.read_bytes().lstrip())
            segments = [*root.findall('.//{*}trkseg'), *root.findall('.//{*}rte')]
            for segment in segments:
                points = segment.findall('{*}trkpt') or segment.findall('{*}rtept')
                coords = [(float(point.attrib['lon']), float(point.attrib['lat'])) for point in points]
                if len(coords) > 1:
                    lines.append(LineString(coords))
        except ET.ParseError:
            # Ignaciano stage 1 is published without closing XML tags. Its point
            # stream is intact, so recover those published coordinates only.
            text = path.read_text(errors='strict')
            coords = []
            for tag in re.findall(r'<(?:\w+:)?(?:trkpt|rtept)\s+[^>]*>', text):
                attrs = dict(re.findall(r'(lat|lon)="([^"]+)"', tag))
                if {'lat', 'lon'} <= attrs.keys():
                    coords.append((float(attrs['lon']), float(attrs['lat'])))
            if len(coords) < 2:
                raise ValueError(f'{path}: GPX contains fewer than two route points')
            lines.append(LineString(coords))
    if not lines:
        raise ValueError(f'{slug}: official GPX files contain no linework')
    return line_merge(union_all(lines)), records, {}


def register(slug, edition, group):
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    family = edition['family']
    identity = {'familyId': family, 'productId': 1, 'tileEndId': family * 10000 + 9999, 'tileStartId': family * 10000 + 1}
    if identities.get(slug, identity) != identity or any(key != slug and row['familyId'] == family for key, row in identities.items()):
        raise ValueError(f'{slug}: Garmin identity already assigned')
    identities[slug] = identity
    identities_path.write_text(json.dumps(identities, indent=2) + '\n')
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    target = next(row for row in groups if row['label'] == group)
    if slug not in target['regions']:
        target['regions'].append(slug)
    groups_path.write_text('[\n' + ',\n'.join('  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')
    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    previews[slug] = {'id': slug, 'label': edition['label'], 'url': preview_url(slug)}
    previews_path.write_text(json.dumps(list(previews.values()), indent=2) + '\n')


def prepare_route(slug, edition):
    route, records, versions = (gpx_routes(edition['gpx'], slug) if edition.get('gpx') else osm_relations(edition['relations']))
    crs = f'EPSG:{25800 + edition["zone"]}'
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform
    projected = transform(route, forward, interleaved=False)
    corridor = projected.buffer(10_000, quad_segs=16)
    coverage = transform(corridor, reverse, interleaved=False)
    if projected.length < 100_000 or not coverage.is_valid:
        raise ValueError(f'{slug}: implausible route geometry')
    for key, (name, lon, lat) in edition['stops'].items():
        distance = projected.distance(transform(Point(lon, lat), forward, interleaved=False))
        if distance > 5_000:
            raise ValueError(f'{slug}: published route misses {name} by {distance / 1000:.1f} km')
    out = ROOT / 'regions' / slug
    out.mkdir(parents=True, exist_ok=True)
    overlay = transform(projected.simplify(5, preserve_topology=True), reverse, interleaved=False)
    save_collection(out / 'camino-route.geojson', [feature(edition['route_label'], overlay)])
    save_collection(out / 'coverage.geojson', [feature('10 km route corridor', coverage)])
    save_collection(out / 'coverage-mask.geojson', [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
    save_collection(out / 'park-boundary.geojson', [])
    write(out / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1', 'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'sources': records, 'routeRelations': list(edition.get('relations', ())), 'relationVersions': versions,
        'reference': {'url': edition['reference'], 'purpose': 'Published route scope and principal destinations'},
        'attribution': OSM_CREDIT if edition.get('relations') else 'Official route publishers credited by source URL',
        'bufferMetres': 10000, 'bufferCRS': crs, 'routeLengthKilometres': round(projected.length / 1000, 2),
        'coverageSquareKilometres': round(corridor.area / 1e6, 1), 'routeSHA256': digest(out / 'camino-route.geojson'),
        'coverageSHA256': digest(out / 'coverage.geojson'),
        'note': 'The route overlay is derived only from complete published linework; no straight connectors are invented.',
    })
    route_edition = {**edition, 'bounds': list(coverage.bounds), 'date': SOURCE_DATE,
                     'destinations': edition['stops'], 'inspection': edition['inspection'],
                     'terrain_cache': 'pilgrimage-and-area-inputs'}
    prepare(slug, route_edition)
    profile_path = out / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor.bounds
    centre = transform(projected.representative_point(), reverse, interleaved=False)
    profile.update(projectedCRS=crs, gridCRS=crs, gridName=f'ETRS89 / UTM {edition["zone"]}N',
                   gridExtent=[floor(xmin / 10000) * 10000, ceil(xmax / 10000) * 10000, floor(ymin / 10000) * 10000, ceil(ymax / 10000) * 10000],
                   routeCorridor=True, coverageBoundary=True, coverageBoundaryLabel='10 km map coverage limit',
                   routeOverlayLabel=edition['route_label'], boundaryAttribution=OSM_CREDIT if edition.get('relations') else 'Official route publishers',
                   destinations={**profile['destinations'], 'island': [centre.x, centre.y, 7]},
                   garminName=('OpenBareMap ' + edition['label'])[:50])
    write(profile_path, profile)
    print(f'{edition["label"]}: {projected.length / 1000:,.1f} km displayed')


def prepare_area(slug, edition):
    footprint = box(*edition['bounds'])
    for key, (name, lon, lat) in edition['stops'].items():
        if not footprint.covers(Point(lon, lat)):
            raise ValueError(f'{slug}: {name} is outside the selected area')
    config = {**edition, 'date': SOURCE_DATE, 'destinations': edition['stops'],
              'inspection': [next(iter(edition['stops'].values()))[0]], 'terrain_cache': 'pilgrimage-and-area-inputs'}
    prepare(slug, config)
    path = ROOT / 'regions' / slug / 'region.json'
    profile = json.loads(path.read_text())
    profile['garminName'] = ('OpenBareMap ' + edition['label'])[:50]
    write(path, profile)


def main():
    if tuple((*ROUTES, *AREAS)) != PILGRIMAGE_AND_AREA_MAPS:
        raise ValueError('Edition order differs from the registered map order')
    for slug, edition in ROUTES.items():
        prepare_route(slug, edition)
        register(slug, edition, 'Western Europe')
    area_groups = {'quebrada-de-humahuaca': 'South America', 'mount-kenya': 'Africa',
                   'mount-fuji-five-lakes': 'Asia', 'tiger-leaping-gorge': 'Asia'}
    for slug, edition in AREAS.items():
        prepare_area(slug, edition)
        register(slug, edition, area_groups[slug])
        print(f'{edition["label"]}: area profile prepared')
    print('Prepared five pilgrimage routes and four area maps with Garmin families 5006–5014.')


if __name__ == '__main__':
    main()
