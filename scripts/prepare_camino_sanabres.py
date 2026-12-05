#!/usr/bin/env python3
"""Prepare the complete Camino Sanabrés, including its Laza and Verín variants."""

import json
from math import ceil, floor

import osmium
from pyproj import Transformer
from shapely import Point, box, line_merge, transform, union_all
from shapely.geometry import LineString

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_iberian_caminos import feature, save_collection
from regions import CAMINO_SANABRES
from stage_mountain_editions import preview_url


REGION, = CAMINO_SANABRES
LABEL = 'Camino Sanabrés'
CRS = 'EPSG:25829'
FAMILY = 4968
MAIN_RELATIONS = (2164353, 2164354)
VERIN_RELATION = 7542876
CONNECTOR_WAYS = (1534112561, 87643716)
CONNECTOR_NODES = (
    812342465, 13979226073, 13979226075, 1019313221, 13979226074,
    1019312451, 1019312989, 4673143193, 1019312333, 1019312324,
)
OSM_CREDIT = 'OpenStreetMap contributors, ODbL'
XUNTA_REFERENCE = 'https://abertos.xunta.gal/es/catalogo/cultura-ocio-deporte/-/dataset/0258/ruta-del-camino-del-sudeste-via-plata'
CASTILLA_REFERENCE = 'https://www.turismocastillayleon.com/es/patrimonio-cultura/caminos-santiago-castilla-leon.ficheros/117803-WEB_CaminoMozarabe.pdf'

STOPS = {
    'granja': ('Granja de Moreruela', -5.7384, 41.8102),
    'tabara': ('Tábara', -5.9640, 41.8250),
    'santa-marta': ('Santa Marta de Tera', -6.1220, 41.9940),
    'rionegro': ('Rionegro del Puente', -6.3485, 42.0060),
    'mombuey': ('Mombuey', -6.3308, 42.0210),
    'puebla': ('Puebla de Sanabria', -6.6330, 42.0550),
    'requejo': ('Requejo', -6.7420, 42.0310),
    'lubian': ('Lubián', -6.90585, 42.03492),
    'a-canda': ('A Canda', -7.0430, 42.0480),
    'a-gudina': ('A Gudiña', -7.13795, 42.06114),
    'campobecerros': ('Campobecerros', -7.33112, 42.06705),
    'laza': ('Laza', -7.4620, 42.0610),
    'vilar-de-barrio': ('Vilar de Barrio', -7.61066, 42.15996),
    'xunqueira': ('Xunqueira de Ambía', -7.7350, 42.2050),
    'verin': ('Verín', -7.4380, 41.9410),
    'trasmiras': ('Trasmiras', -7.5900, 42.0250),
    'allariz': ('Allariz', -7.8010, 42.1900),
    'pereiras': ('Pereiras', -7.79927, 42.26502),
    'ourense': ('Ourense', -7.8640, 42.3360),
    'cea': ('Cea', -7.9870, 42.4750),
    'dozon': ('Dozón', -8.0490, 42.5830),
    'a-laxe': ('A Laxe', -8.1634632, 42.6762285),
    'silleda': ('Silleda', -8.2460, 42.6970),
    'ponte-ulla': ('Ponte Ulla', -8.4130, 42.7820),
    'santiago': ('Santiago de Compostela', -8.54575, 42.88049),
}
MAIN_STOPS = ('granja', 'tabara', 'puebla', 'lubian', 'a-gudina', 'campobecerros',
              'laza', 'vilar-de-barrio', 'xunqueira', 'ourense', 'a-laxe', 'santiago')
VERIN_STOPS = ('a-gudina', 'verin', 'trasmiras', 'allariz', 'pereiras')


def route_geometries(source, relation_ids):
    relations = {}
    versions = {}
    for relation in osmium.FileProcessor(str(source), osmium.osm.RELATION).with_filter(
            osmium.filter.IdFilter(relation_ids)):
        relations[relation.id] = tuple(dict.fromkeys(
            member.ref for member in relation.members if member.type == 'w'))
        versions[relation.id] = relation.version
    if set(relations) != set(relation_ids):
        raise ValueError('The pinned Spain extract is missing a Camino Sanabrés route relation')
    way_ids = {way for row in relations.values() for way in row}
    ways = {way.id: tuple(node.ref for node in way.nodes)
            for way in osmium.FileProcessor(str(source), osmium.osm.WAY)
            .with_filter(osmium.filter.IdFilter(way_ids))}
    if set(ways) != way_ids:
        raise ValueError('The pinned Spain extract is missing Camino Sanabrés route ways')
    node_ids = {node for row in ways.values() for node in row}
    nodes = {node.id: (node.lon, node.lat)
             for node in osmium.FileProcessor(str(source), osmium.osm.NODE)
             .with_filter(osmium.filter.IdFilter(node_ids))}
    if set(nodes) != node_ids:
        raise ValueError('The pinned Spain extract is missing Camino Sanabrés route nodes')
    lines = {way: LineString([nodes[node] for node in refs]) for way, refs in ways.items()}
    return ({relation: line_merge(union_all([lines[way] for way in row]))
             for relation, row in relations.items()}, versions)


def lubian_connector(source):
    ways = {}
    tags = {}
    for way in osmium.FileProcessor(str(source), osmium.osm.WAY).with_filter(
            osmium.filter.IdFilter(CONNECTOR_WAYS)):
        ways[way.id] = tuple(node.ref for node in way.nodes)
        tags[way.id] = dict(way.tags)
    if set(ways) != set(CONNECTOR_WAYS):
        raise ValueError('The pinned Spain extract is missing the Lubián connector ways')
    permitted = set()
    for way, refs in ways.items():
        if not tags[way].get('highway') or tags[way].get('foot') == 'no' or tags[way].get('access') in {'no', 'private'}:
            raise ValueError(f'Lubián connector access changed for way {way}')
        permitted.update(frozenset(pair) for pair in zip(refs, refs[1:]))
    if any(frozenset(pair) not in permitted for pair in zip(CONNECTOR_NODES, CONNECTOR_NODES[1:])):
        raise ValueError('The Lubián connector is no longer continuous on the recorded OSM ways')
    coordinates = {node.id: (node.lon, node.lat)
                   for node in osmium.FileProcessor(str(source), osmium.osm.NODE)
                   .with_filter(osmium.filter.IdFilter(CONNECTOR_NODES))}
    if set(coordinates) != set(CONNECTOR_NODES):
        raise ValueError('The pinned Spain extract is missing Lubián connector nodes')
    return LineString([coordinates[node] for node in CONNECTOR_NODES])


def parts(geometry):
    return [geometry] if geometry.geom_type == 'LineString' else list(geometry.geoms)


def require_connected(geometry):
    remaining = parts(geometry)
    network = remaining.pop()
    while remaining:
        adjoining = [part for part in remaining if network.intersects(part)]
        if not adjoining:
            raise ValueError('The Camino Sanabrés network still contains disconnected sections')
        network = union_all([network, *adjoining])
        remaining = [part for part in remaining if part not in adjoining]


def update_registries():
    identity_path = ROOT/'garmin/map-identities.json'
    identities = json.loads(identity_path.read_text())
    identity = {'familyId': FAMILY, 'productId': 1,
                'tileEndId': FAMILY*10_000+9_999, 'tileStartId': FAMILY*10_000+1}
    if identities.get(REGION, identity) != identity or any(
            slug != REGION and record['familyId'] == FAMILY for slug, record in identities.items()):
        raise ValueError('Camino Sanabrés Garmin family ID is already in use')
    identities[REGION] = identity
    identity_path.write_text(json.dumps(identities, indent=2)+'\n')

    groups_path = ROOT/'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    western = next(group for group in groups if group['label'] == 'Western Europe')
    if REGION not in western['regions']:
        index = western['regions'].index('camino-de-invierno') + 1
        western['regions'].insert(index, REGION)
    groups_path.write_text('[\n' + ',\n'.join(
        '  '+json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT/'config/preview-regions.json'
    previews = {entry['id']: entry for entry in json.loads(previews_path.read_text())}
    previews[REGION] = {'id': REGION, 'label': LABEL, 'url': preview_url(REGION)}
    previews_path.write_text(json.dumps(list(previews.values()), ensure_ascii=True, indent=2)+'\n')


def main():
    source_lock = json.loads((ROOT/'regions/camino-del-norte/sources.lock.json').read_text())
    source_record = next(item for item in source_lock['inputs'] if '/spain-' in item['path'])
    verify([source_record])
    source = ROOT/source_record['path']
    route_ids = (*MAIN_RELATIONS, VERIN_RELATION)
    routes, versions = route_geometries(source, route_ids)

    forward = Transformer.from_crs(4326, CRS, always_xy=True).transform
    reverse = Transformer.from_crs(CRS, 4326, always_xy=True).transform
    project = lambda geometry: transform(geometry, forward, interleaved=False)
    unproject = lambda geometry: transform(geometry, reverse, interleaved=False)

    connector = project(lubian_connector(source))
    main_route = line_merge(union_all([project(routes[relation]) for relation in MAIN_RELATIONS] + [connector]))
    verin_route = line_merge(project(routes[VERIN_RELATION]))
    complete = line_merge(union_all([main_route, verin_route]))
    require_connected(main_route)
    require_connected(complete)

    lengths = {
        'viaLazaMappedLineworkKilometres': main_route.length/1000,
        'viaVerinMappedLineworkKilometres': verin_route.length/1000,
        'distinctMappedLineworkKilometres': complete.length/1000,
        'lubianConnectorMetres': connector.length,
    }
    if not 415 <= lengths['viaLazaMappedLineworkKilometres'] <= 435:
        raise ValueError(f'Unexpected Laza route linework: {lengths}')
    if not 100 <= lengths['viaVerinMappedLineworkKilometres'] <= 120:
        raise ValueError(f'Unexpected Verín route linework: {lengths}')
    if not 520 <= lengths['distinctMappedLineworkKilometres'] <= 545 or not 100 <= connector.length <= 115:
        raise ValueError(f'Unexpected complete Sanabrés network: {lengths}')

    for key in MAIN_STOPS:
        point = project(Point(STOPS[key][1:]))
        if main_route.distance(point) > 1600:
            raise ValueError(f'The Laza alignment misses {STOPS[key][0]}')
    for key in VERIN_STOPS:
        point = project(Point(STOPS[key][1:]))
        if verin_route.distance(point) > 1600:
            raise ValueError(f'The Verín alignment misses {STOPS[key][0]}')

    corridor = complete.buffer(10_000, quad_segs=16)
    coverage = unproject(corridor)
    overlays = [
        feature('Camino Sanabrés via Laza', unproject(main_route.simplify(5, preserve_topology=True))),
        feature('Camino Sanabrés via Verín/Monterrei', unproject(verin_route.simplify(5, preserve_topology=True))),
    ]
    if not coverage.is_valid or any(not coverage.covers(Point(stop[1:])) for stop in STOPS.values()):
        raise ValueError('The 10 km Sanabrés footprint is invalid or excludes a named route location')

    out = ROOT/'regions'/REGION
    out.mkdir(parents=True, exist_ok=True)
    route_path = out/'camino-route.geojson'
    coverage_path = out/'coverage.geojson'
    save_collection(route_path, overlays)
    save_collection(coverage_path, [feature('10 km Camino Sanabrés route corridor', coverage)])
    save_collection(out/'coverage-mask.geojson',
                    [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
    save_collection(out/'park-boundary.geojson', [])
    write(out/'boundary-source.json', {
        'sources': [{**source_record, 'attribution': OSM_CREDIT}],
        'routes': [
            {'name': 'Camino Sanabrés east / Leste', 'relation': 'https://www.openstreetmap.org/relation/2164353',
             'relationVersion': versions[2164353]},
            {'name': 'Camino Sanabrés west / Oeste', 'relation': 'https://www.openstreetmap.org/relation/2164354',
             'relationVersion': versions[2164354]},
            {'name': 'Camino Sanabrés via Verín/Monterrei', 'relation': 'https://www.openstreetmap.org/relation/7542876',
             'relationVersion': versions[7542876]},
        ],
        'connectorWayIds': list(CONNECTOR_WAYS), 'connectorNodeIds': list(CONNECTOR_NODES),
        'references': [
            {'url': CASTILLA_REFERENCE, 'purpose': 'Published end-to-end distance and Castilla y León stages'},
            {'url': XUNTA_REFERENCE, 'purpose': 'Validation of the Laza and Verín/Monterrei variants in Galicia'},
        ],
        'publishedEndToEndDistanceKilometres': 373.3,
        'changes': 'Expanded both main OSM relations and the separate Verín/Monterrei variant. '
                   'Joined the 104 m relation gap at the ZA-106/N-525 junction using recorded accessible OSM ways. '
                   'Dissolved overlapping linework and simplified display paths by 5 metres.',
        'bufferMetres': 10_000, 'bufferCRS': CRS,
        **{key: round(value, 2) for key, value in lengths.items()},
        'routeLengthKilometres': round(lengths['distinctMappedLineworkKilometres'], 2),
        'coverageSquareKilometres': round(corridor.area/1e6, 1),
        'coverageSHA256': digest(coverage_path), 'routeSHA256': digest(route_path),
    })

    west, south, east, north = coverage.bounds
    terrain = [floor(west), floor(south), ceil(east), ceil(north)]
    xmin, ymin, xmax, ymax = corridor.bounds
    profile = json.loads((ROOT/'regions/camino-de-invierno/region.json').read_text())
    destinations = {key: [lon, lat, 12] for key, (_, lon, lat) in STOPS.items()}
    labels = {key: label for key, (label, _, _) in STOPS.items()}
    profile.update(
        id=REGION, label=LABEL, name='OpenBareMap '+LABEL, appBundleName='Camino-Sanabres',
        coverage='Granja de Moreruela to Santiago de Compostela via Puebla de Sanabria and Ourense, '
                 'including both the Laza and Verín/Monterrei variants, with a 10 km corridor.',
        bounds=list(coverage.bounds), terrainBounds=terrain,
        coastContextBounds=[terrain[0]-1, terrain[1]-1, terrain[2]+1, terrain[3]+1],
        garminContextBounds=list(coverage.bounds), projectedCRS=CRS, gridCRS=CRS,
        gridName='ETRS89 / UTM 29N',
        gridExtent=[floor(xmin/10_000)*10_000, ceil(xmax/10_000)*10_000,
                    floor(ymin/10_000)*10_000, ceil(ymax/10_000)*10_000],
        sourceSlugs=['spain'], sourceCacheRegion='camino-del-norte',
        terrainCacheRegion='camino-sanabres-inputs',
        terrainNotice=profile['terrainNotice'].replace('Camino de Invierno', LABEL),
        garminFamilyId=FAMILY, garminTileStartId=FAMILY*10_000+1,
        garminFilename='OpenBareMap-Camino-Sanabres.img',
        styleRevision='2.0.0-camino-sanabres-r1', routeOverlayLabel=LABEL,
        boundaryAttribution=OSM_CREDIT, nativeLanguage='es',
        labelGlyphs='ÁÀÂÃÇÈÉÊÍÑÓÔÕÚÜáàâãçèéêíñóôõúü',
        inspectionNames=['Puebla de Sanabria', 'Ourense', 'Santiago de Compostela'], permanentIce=False,
        destinations={'island': [-7.138, 42.061, 8], **destinations},
        destinationLabels={'island': LABEL, **labels},
        overviewLandAnchors={'granja': list(STOPS['granja'][1:]), 'santiago': list(STOPS['santiago'][1:])},
        validationAnchors={key: list(stop[1:]) for key, stop in STOPS.items()},
    )
    write(out/'region.json', profile)
    update_registries()
    print(f'Validated both Sanabrés variants and {corridor.area/1e6:,.1f} km² of coverage.')


if __name__ == '__main__':
    main()
