#!/usr/bin/env python3
"""Prepare 15 UK and eight Irish National Park editions."""

from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pyproj import Transformer
from shapely import make_valid
from shapely.geometry import Point, box, mapping, shape
from shapely.ops import transform, unary_union

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from regions import UK_IRELAND_NATIONAL_PARKS, profile
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-05'
CACHE = 'uk-ireland-national-parks-inputs'
GB = 'https://download.geofabrik.de/europe/united-kingdom/'
IE = 'https://download.geofabrik.de/europe/ireland-and-northern-ireland/'
NOMINATIM = 'https://nominatim.openstreetmap.org/lookup'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'


def edition(label, bundle, family, source, relation, buffer_km, coverage, inspection, destinations):
    country = {'england': 'England', 'wales': 'Wales', 'scotland': 'Scotland',
               'ireland-and-northern-ireland': 'Ireland'}[source]
    base = IE if source == 'ireland-and-northern-ireland' else GB + source + '/'
    return {
        'label': label, 'bundle': bundle, 'family': family, 'source': source,
        'country': country, 'relation': relation, 'bufferKm': buffer_km,
        'coverage': coverage, 'inspection': inspection, 'destinations': destinations,
        'base': base,
    }


EDITIONS = {
    'uk-lake-district': edition('Lake District National Park', 'UK-Lake-District', 5015, 'england', 287917, 12,
        'Lake District National Park and its principal approaches, including Keswick, Windermere, Ambleside and the central fells.',
        ['Keswick'], {'keswick': ('Keswick', -3.135, 54.601), 'ambleside': ('Ambleside', -2.962, 54.431)}),
    'uk-peak-district': edition('Peak District National Park', 'UK-Peak-District', 5016, 'england', 2176657, 12,
        'Peak District National Park and its approaches, including Edale, Bakewell, Buxton, the Dark Peak and White Peak.',
        ['Bakewell'], {'bakewell': ('Bakewell', -1.675, 53.213), 'edale': ('Edale', -1.817, 53.369)}),
    'uk-yorkshire-dales': edition('Yorkshire Dales National Park', 'UK-Yorkshire-Dales', 5017, 'england', 307985, 12,
        'Yorkshire Dales National Park and its approaches, including Hawes, Settle, Malham, Wensleydale and the Three Peaks.',
        ['Hawes'], {'hawes': ('Hawes', -2.196, 54.304), 'settle': ('Settle', -2.278, 54.069)}),
    'uk-north-york-moors': edition('North York Moors National Park', 'UK-North-York-Moors', 5018, 'england', 409150, 12,
        'North York Moors National Park, including Helmsley, Pickering, the moorland interior and the coastal section.',
        ['Helmsley'], {'helmsley': ('Helmsley', -1.057, 54.246), 'pickering': ('Pickering', -0.777, 54.246)}),
    'uk-northumberland': edition('Northumberland National Park', 'UK-Northumberland', 5019, 'england', 1168821, 15,
        'Northumberland National Park and its approaches, including the Cheviots, Hadrian’s Wall, Rothbury and Bellingham.',
        ['Rothbury'], {'rothbury': ('Rothbury', -1.909, 55.310), 'bellingham': ('Bellingham', -2.253, 55.145)}),
    'uk-dartmoor': edition('Dartmoor National Park', 'UK-Dartmoor', 5020, 'england', 1928125, 12,
        'Dartmoor National Park and its approaches, including Princetown, Okehampton, the high moor and wooded valleys.',
        ['Princetown'], {'princetown': ('Princetown', -3.992, 50.544), 'okehampton': ('Okehampton', -4.002, 50.739)}),
    'uk-exmoor': edition('Exmoor National Park', 'UK-Exmoor', 5021, 'england', 86909, 12,
        'Exmoor National Park and its approaches, including Dulverton, Lynton, the high moor and Bristol Channel coast.',
        ['Dulverton'], {'dulverton': ('Dulverton', -3.550, 51.040), 'lynton': ('Lynton', -3.840, 51.230)}),
    'uk-new-forest': edition('New Forest National Park', 'UK-New-Forest', 5022, 'england', 2678988, 10,
        'New Forest National Park and its approaches, including Lyndhurst, Brockenhurst, woodland, heath and coast.',
        ['Lyndhurst'], {'lyndhurst': ('Lyndhurst', -1.576, 50.872), 'brockenhurst': ('Brockenhurst', -1.575, 50.818)}),
    'uk-south-downs': edition('South Downs National Park', 'UK-South-Downs', 5023, 'england', 1596374, 10,
        'South Downs National Park from Winchester to Eastbourne, including Petersfield, Lewes and the chalk escarpment.',
        ['Lewes'], {'lewes': ('Lewes', 0.008, 50.874), 'petersfield': ('Petersfield', -0.936, 51.004)}),
    'uk-broads': edition('The Broads', 'UK-The-Broads', 5024, 'england', 2568322, 8,
        'The Broads protected landscape and navigation network, including Wroxham, Acle, Broadland and the lower rivers.',
        ['Wroxham'], {'wroxham': ('Wroxham', 1.409, 52.708), 'acle': ('Acle', 1.547, 52.636)}),
    'uk-eryri': edition('Eryri National Park', 'UK-Eryri', 5025, 'wales', 287245, 12,
        'Eryri National Park and its approaches, including Yr Wyddfa, Betws-y-Coed, Dolgellau and the mountain ranges.',
        ['Betws-y-Coed'], {'betws-y-coed': ('Betws-y-Coed', -3.807, 53.092), 'dolgellau': ('Dolgellau', -3.886, 52.743)}),
    'uk-bannau-brycheiniog': edition('Bannau Brycheiniog National Park', 'UK-Bannau-Brycheiniog', 5026, 'wales', 357283, 12,
        'Bannau Brycheiniog National Park and its approaches, including Pen y Fan, Brecon, Crickhowell and the Black Mountains.',
        ['Brecon'], {'brecon': ('Brecon', -3.388, 51.947), 'crickhowell': ('Crickhowell', -3.137, 51.858)}),
    'uk-pembrokeshire-coast': edition('Pembrokeshire Coast National Park', 'UK-Pembrokeshire-Coast', 5027, 'wales', 165598, 10,
        'Pembrokeshire Coast National Park and its approaches, including St Davids, Tenby, the Preseli Hills and the coastal path.',
        ['St Davids'], {'st-davids': ('St Davids', -5.267, 51.882), 'tenby': ('Tenby', -4.703, 51.672)}),
    'uk-cairngorms': edition('Cairngorms National Park', 'UK-Cairngorms', 5028, 'scotland', 9838401, 15,
        'Cairngorms National Park and its approaches, including Aviemore, Braemar, the central plateau and surrounding glens.',
        ['Aviemore'], {'aviemore': ('Aviemore', -3.829, 57.195), 'braemar': ('Braemar', -3.396, 57.006)}),
    'uk-loch-lomond-trossachs': edition('Loch Lomond & The Trossachs National Park', 'UK-Loch-Lomond-Trossachs', 5029, 'scotland', 1957067, 15,
        'Loch Lomond & The Trossachs National Park and its approaches, including Balloch, Callander, the lochs and surrounding hills.',
        ['Callander'], {'balloch': ('Balloch', -4.583, 56.002), 'callander': ('Callander', -4.216, 56.244)}),
    'ie-burren': edition('Burren National Park', 'Ireland-Burren', 5030, 'ireland-and-northern-ireland', 7541326, 12,
        'Burren National Park and its approaches, including Mullaghmore, Corofin and the limestone uplands.',
        ['Corofin'], {'mullaghmore': ('Mullaghmore', -9.006, 53.004), 'corofin': ('Corofin', -9.063, 52.945)}),
    'ie-connemara': edition('Connemara National Park', 'Ireland-Connemara', 5031, 'ireland-and-northern-ireland', 4119052, 12,
        'Connemara National Park and its approaches, including Letterfrack, Diamond Hill, Kylemore and Clifden.',
        ['Letterfrack'], {'letterfrack': ('Letterfrack', -9.946, 53.552), 'clifden': ('Clifden', -10.020, 53.489)}),
    'ie-glenveagh': edition('Glenveagh National Park', 'Ireland-Glenveagh', 5032, 'ireland-and-northern-ireland', 7524383, 12,
        'Glenveagh National Park and its approaches, including Lough Veagh, the Derryveagh Mountains, Dunlewey and Churchill.',
        ['Letterkenny'], {'dunlewey': ('Dún Lúiche', -8.111, 55.019), 'churchill': ('Churchill', -7.898, 55.016)}),
    'ie-killarney': edition('Killarney National Park', 'Ireland-Killarney', 5033, 'ireland-and-northern-ireland', 7508533, 12,
        'Killarney National Park and its approaches, including Killarney, Muckross, the lakes and the MacGillycuddy’s Reeks.',
        ['Killarney'], {'killarney': ('Killarney', -9.507, 52.059), 'muckross': ('Muckross', -9.502, 52.018)}),
    'ie-wicklow-mountains': edition('Wicklow Mountains National Park', 'Ireland-Wicklow-Mountains', 5034, 'ireland-and-northern-ireland', 4267299, 12,
        'Wicklow Mountains National Park and its approaches, including Glendalough, Laragh, the uplands and mountain passes.',
        ['Laragh'], {'laragh': ('Laragh', -6.299, 53.010), 'glendalough': ('Glendalough', -6.327, 53.011)}),
    'ie-wild-nephin': edition('Wild Nephin National Park', 'Ireland-Wild-Nephin', 5035, 'ireland-and-northern-ireland', 7534749, 15,
        'Wild Nephin National Park and its approaches, including Ballycroy, the Nephin Beg range, Owenduff bog and Newport.',
        ['Ballycroy'], {'ballycroy': ('Ballycroy', -9.829, 53.932), 'newport': ('Newport', -9.547, 53.885)}),
    'ie-dowth-bru-na-boinne': edition('Dowth & Brú na Bóinne National Park', 'Ireland-Dowth-Bru-na-Boinne', 5036, 'ireland-and-northern-ireland', None, 10,
        'Dowth National Park and the wider Brú na Bóinne landscape, including Dowth, Newgrange, Knowth and Drogheda.',
        ['Drogheda'], {'dowth': ('Dowth', -6.449, 53.703), 'newgrange': ('Newgrange', -6.475, 53.694), 'drogheda': ('Drogheda', -6.356, 53.718)}),
    'ie-mara-ciarrai': edition('Páirc Náisiúnta na Mara, Ciarraí', 'Ireland-Mara-Ciarrai', 5037, 'ireland-and-northern-ireland', None, 10,
        'Ireland’s marine National Park across Corca Dhuibhne and south Kerry, including Mount Brandon, Conor Pass, the Blaskets, Skelligs, Valentia and Derrynane.',
        ['Dingle'], {'dingle': ('Dingle', -10.270, 52.140), 'mount-brandon': ('Mount Brandon', -10.052, 52.235), 'skellig': ('Sceilg Mhichíl', -10.539, 51.772), 'derrynane': ('Derrynane', -10.130, 51.760)}),
}


GROUPS = {'ireland-british-isles': ('Ireland & British Isles', tuple(EDITIONS))}
COUNTRIES = {slug: spec['country'] for slug, spec in EDITIONS.items()}


def fetch_boundary(slug, relation):
    directory = ROOT / 'data/regions' / CACHE / 'boundaries'
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{slug}.json'
    url = NOMINATIM + '?' + urlencode({'osm_ids': f'R{relation}', 'format': 'jsonv2', 'polygon_geojson': 1})
    if not path.exists():
        request = Request(url, headers={'User-Agent': 'OpenBareMap/2.0 (+https://github.com/davidowens1513/OpenBareMap)'})
        with urlopen(request, timeout=120) as response:
            path.write_bytes(response.read())
        time.sleep(1.05)
    rows = json.loads(path.read_text())
    if len(rows) != 1 or rows[0].get('osm_type') != 'relation' or rows[0].get('osm_id') != relation:
        raise ValueError(f'{slug}: unexpected Nominatim boundary response')
    geometry = make_valid(shape(rows[0]['geojson']))
    if geometry.geom_type not in ('Polygon', 'MultiPolygon'):
        raise ValueError(f'{slug}: boundary is not polygonal')
    return geometry, url, digest(path)


def illustrative_boundary(slug, project, unproject):
    if slug == 'ie-dowth-bru-na-boinne':
        geometry = transform(unproject, Point(project(-6.449, 53.703)).buffer(1800))
        source = 'https://www.npws.ie/news/minister-o%E2%80%99sullivan-announces-intention-draft-national-parks-legislation'
        note = 'Illustrative Dowth focus footprint; a statutory digital National Park boundary is not published.'
    else:
        components = [
            (-10.052, 52.235, 4000), (-10.206, 52.181, 2500), (-9.968, 52.136, 2200),
            (-10.550, 52.100, 12000), (-10.539, 51.772, 2200), (-10.414, 51.735, 2200),
            (-10.360, 51.927, 2500), (-10.130, 51.760, 3500),
        ]
        geometry = transform(unproject, unary_union([
            Point(project(lon, lat)).buffer(radius) for lon, lat, radius in components
        ]))
        source = 'https://www.nationalparks.ie/mara-ciarrai/'
        note = 'Illustrative union of the component sites shown by NPWS; a statutory digital National Park boundary is not published.'
    return geometry, source, note


def prepare(slug, spec):
    directory = ROOT / 'regions' / slug
    if (directory / 'region.json').exists():
        path = directory / 'region.json'
        data = json.loads(path.read_text())
        if data.get('sourceBaseURL') != spec['base']:
            data['sourceBaseURL'] = spec['base']
            write(path, data)
        return
    crs = 'EPSG:2157' if spec['country'] == 'Ireland' else 'EPSG:27700'
    project_tx = Transformer.from_crs(4326, crs, always_xy=True)
    unproject_tx = Transformer.from_crs(crs, 4326, always_xy=True)
    project = project_tx.transform
    unproject = unproject_tx.transform
    if spec['relation']:
        park, source, source_sha = fetch_boundary(slug, spec['relation'])
        boundary_note = 'OpenStreetMap protected-area relation geometry retrieved through Nominatim.'
        source_kind = 'osm-relation'
    else:
        park, source, boundary_note = illustrative_boundary(slug, project, unproject)
        source_sha = None
        source_kind = 'illustrative-official-components'
    park = make_valid(park)
    coverage = transform(unproject, transform(project, park).buffer(spec['bufferKm'] * 1000).simplify(20, preserve_topology=True))
    for _name, lon, lat in spec['destinations'].values():
        point = Point(lon, lat)
        if not coverage.covers(point):
            nearest = transform(project, park).distance(Point(project(lon, lat)))
            coverage = unary_union([coverage, transform(unproject, Point(project(lon, lat)).buffer(5000))])
            boundary_note += f' A mapped approach lying {nearest/1000:.1f} km from the park is included in coverage.'
    directory.mkdir(parents=True, exist_ok=True)
    fc = lambda geometry, name: {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {'name': name}, 'geometry': mapping(geometry)}]}
    write(directory / 'park-boundary.geojson', fc(park, spec['label']))
    write(directory / 'coverage.geojson', fc(coverage, 'OpenBareMap coverage limit'))
    write(directory / 'coverage-mask.geojson', fc(box(-180, -85, 180, 85).difference(coverage), 'Outside map coverage'))
    record = {
        'source': source, 'sourceKind': source_kind, 'relationId': spec['relation'],
        'sourceSHA256': source_sha, 'attribution': OSM_ATTRIBUTION if spec['relation'] else 'National Parks and Wildlife Service',
        'licence': 'ODbL 1.0' if spec['relation'] else 'Official overview; illustrative geometry',
        'note': boundary_note, 'bufferMetres': spec['bufferKm'] * 1000, 'bufferCRS': crs,
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'outputs': {name: digest(directory / name) for name in ('park-boundary.geojson', 'coverage.geojson', 'coverage-mask.geojson')},
    }
    write(directory / 'boundary-source.json', record)
    west, south, east, north = coverage.bounds
    zone = 30 if west < -6 else 31
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'], 'family': spec['family'], 'zone': zone,
        'bounds': [west, south, east, north], 'date': SNAPSHOT, 'sources': [spec['source']],
        'base': spec['base'], 'cache': CACHE, 'terrain_cache': CACHE, 'language': 'en',
        'coverage': spec['coverage'], 'destinations': spec['destinations'], 'inspection': spec['inspection'],
    })
    path = directory / 'region.json'
    data = json.loads(path.read_text())
    projected = transform(project, coverage).bounds
    data.update({
        'projectedCRS': crs, 'gridCRS': crs,
        'gridName': 'Irish Transverse Mercator' if crs == 'EPSG:2157' else 'British National Grid',
        'gridSource': 'irish-grid' if crs == 'EPSG:2157' else 'british-grid',
        'gridExtent': [floor(projected[0] / 10000) * 10000, ceil(projected[2] / 10000) * 10000,
                       floor(projected[1] / 10000) * 10000, ceil(projected[3] / 10000) * 10000],
        'clipSource': True, 'clipBasemap': True, 'ignoreSourceHeaderBounds': True,
        'coverageBoundary': True, 'coverageBoundaryLabel': 'Map coverage limit',
        'boundaryAttribution': record['attribution'], 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'optionalBasemapLayers': ['station', 'railway', 'ferry', 'cycling_route', 'island_name', 'boundary', 'hiking_route', 'natural_line'],
        'sourceCacheRegion': CACHE, 'terrainCacheRegion': CACHE,
        'requireIndexContours': slug != 'uk-broads',
    })
    if slug == 'uk-loch-lomond-trossachs':
        data['garminName'] = 'OpenBareMap Loch Lomond & Trossachs'
    if slug == 'ie-mara-ciarrai':
        data['overviewLandAnchors'] = {
            'dingle': [-10.270, 52.140],
            'mount-brandon': [-10.052, 52.235],
        }
    write(path, data)


def main():
    if tuple(EDITIONS) != UK_IRELAND_NATIONAL_PARKS:
        raise ValueError('Park specifications and registered order differ')
    identities = ROOT / 'garmin/map-identities.json'
    registry = json.loads(identities.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1, 'tileEndId': family * 10000 + 9999,
                    'tileStartId': family * 10000 + 1}
        if registry.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in registry.items()):
            raise ValueError(f'{slug}: Garmin identity already assigned')
        registry[slug] = identity
    for slug, spec in EDITIONS.items():
        prepare(slug, spec)
    identities.write_text(json.dumps(registry, indent=2) + '\n')
    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    target = next(row for row in groups if row['label'] == 'Ireland & British Isles')
    target['regions'].extend(slug for slug in EDITIONS if slug not in target['regions'])
    groups_path.write_text(json.dumps(groups, ensure_ascii=False, indent=2) + '\n')
    catalogue_path = ROOT / 'config/preview-regions.json'
    catalogue = {row['id']: row for row in json.loads(catalogue_path.read_text())}
    for slug, spec in EDITIONS.items():
        catalogue[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    catalogue_path.write_text(json.dumps(list(catalogue.values()), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
