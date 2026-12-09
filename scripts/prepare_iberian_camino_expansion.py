#!/usr/bin/env python3
"""Prepare nine complete route-corridor maps for four Iberian Camino projects."""

import json
from math import ceil, floor

import osmium
from pyproj import Transformer
from shapely import Point, box, line_merge, transform, union_all
from shapely.geometry import LineString

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_iberian_caminos import feature, save_collection
from regions import IBERIAN_CAMINO_EXPANSION
from stage_mountain_editions import preview_url


SOURCE_DATE = '2026-11-22'
OSM_CREDIT = 'OpenStreetMap contributors, ODbL'
GLYPHS = 'ÁÀÂÃÇÈÉÊÍÑÓÔÕÚÜáàâãçèéêíñóôõúüÁÉÍÓÚáéíóú'
OFFICIAL_REFERENCES = {
    'finisterre': 'https://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset/0255/ruta-camino-fisterra-muxia',
    'plata': 'https://www.spain.info/en/route/via-plata-route/',
    'mozarabe': 'https://caminomozarabesantiago.es/routes-and-stages/?lang=en',
    'lebaniego': 'https://www.caminolebaniego.com/',
}

STOPS = {
    'santiago': ('Santiago de Compostela', -8.5457, 42.8805),
    'negreira': ('Negreira', -8.7420, 42.9100),
    'olveiroa': ('Olveiroa', -9.0578, 42.9708),
    'fisterra': ('Fisterra', -9.2636, 42.9078),
    'muxia': ('Muxía', -9.2177, 43.1048),
    'seville': ('Seville', -5.9903, 37.3891),
    'zafra': ('Zafra', -6.4173, 38.4258),
    'merida': ('Mérida', -6.3442, 38.9170),
    'caceres': ('Cáceres', -6.3724, 39.4753),
    'plasencia': ('Plasencia', -6.0902, 40.0312),
    'salamanca': ('Salamanca', -5.6635, 40.9701),
    'zamora': ('Zamora', -5.7446, 41.5035),
    'granja': ('Granja de Moreruela', -5.7384, 41.8102),
    'almeria': ('Almería', -2.4637, 36.8381),
    'guadix': ('Guadix', -3.1343, 37.2994),
    'granada': ('Granada', -3.5986, 37.1773),
    'malaga': ('Málaga', -4.4214, 36.7213),
    'jaen': ('Jaén', -3.7903, 37.7796),
    'baena': ('Baena', -4.3237, 37.6168),
    'cordoba': ('Córdoba', -4.7794, 37.8882),
    'hinojosa': ('Hinojosa del Duque', -5.1460, 38.5008),
    'trujillo': ('Trujillo', -5.8817, 39.4606),
    'san-vicente': ('San Vicente de la Barquera', -4.3995, 43.3850),
    'potes': ('Potes', -4.6208, 43.1546),
    'santo-toribio': ('Santo Toribio de Liébana', -4.6543, 43.1503),
    'fuente-de': ('Fuente Dé', -4.8124, 43.1431),
    'portilla': ('Portilla de la Reina', -4.8499, 43.0741),
    'mansilla': ('Mansilla de las Mulas', -5.4150, 42.4983),
}

EDITIONS = (
    dict(slug=IBERIAN_CAMINO_EXPANSION[0], family=4997,
         label='Camino Finisterre and Muxía', bundle='Camino-Finisterre-and-Muxia',
         crs='EPSG:25829', grid='ETRS89 / UTM 29N', route_label='Camino Finisterre and Muxía',
         overlays=(('Camiño de Fisterra-Muxía complete network', 385098, None),),
         stops=('santiago', 'negreira', 'olveiroa', 'fisterra', 'muxia'),
         coverage='Santiago de Compostela to both Fisterra and Muxía, including the Olveiroa fork and the coastal link between the two destinations, with a 10 km corridor.',
         reference='finisterre', inspection=('Santiago de Compostela', 'Fisterra', 'Muxía')),
    dict(slug=IBERIAN_CAMINO_EXPANSION[1], family=4998,
         label='Vía de la Plata 1/4 Seville–Zafra', bundle='Via-de-la-Plata-1-of-4-Seville-Zafra',
         crs='EPSG:25829', grid='ETRS89 / UTM 29N', route_label='Vía de la Plata',
         overlays=(('Vía de la Plata Seville–Zafra', 16949978, (-20, -90, 20, 38.44)),),
         stops=('seville', 'zafra'), reference='plata', inspection=('Sevilla', 'Zafra'),
         coverage='The Vía de la Plata from Seville to Zafra, with a 10 km route corridor.'),
    dict(slug=IBERIAN_CAMINO_EXPANSION[2], family=4999,
         label='Vía de la Plata 2/4 Zafra–Cáceres', bundle='Via-de-la-Plata-2-of-4-Zafra-Caceres',
         crs='EPSG:25829', grid='ETRS89 / UTM 29N', route_label='Vía de la Plata',
         overlays=(('Vía de la Plata Zafra–Mérida', 16949978, (-20, 38.41, 20, 90)),
                   ('Vía de la Plata Mérida–Cáceres', 16949977, (-20, -90, 20, 39.49))),
         stops=('zafra', 'merida', 'caceres'), reference='plata', inspection=('Mérida', 'Cáceres'),
         coverage='The Vía de la Plata from Zafra through Mérida to Cáceres, with a 10 km route corridor.'),
    dict(slug=IBERIAN_CAMINO_EXPANSION[3], family=5000,
         label='Vía de la Plata 3/4 Cáceres–Salamanca', bundle='Via-de-la-Plata-3-of-4-Caceres-Salamanca',
         crs='EPSG:25829', grid='ETRS89 / UTM 29N', route_label='Vía de la Plata',
         overlays=(('Vía de la Plata Cáceres–Salamanca', 16949977, (-20, 39.46, 20, 40.98)),),
         stops=('caceres', 'plasencia', 'salamanca'), reference='plata', inspection=('Plasencia', 'Salamanca'),
         coverage='The Vía de la Plata from Cáceres through Plasencia to Salamanca, with a 10 km route corridor.'),
    dict(slug=IBERIAN_CAMINO_EXPANSION[4], family=5001,
         label='Vía de la Plata 4/4 Salamanca–Granja de Moreruela', bundle='Via-de-la-Plata-4-of-4-Salamanca-Granja',
         crs='EPSG:25830', grid='ETRS89 / UTM 30N', route_label='Vía de la Plata',
         overlays=(('Vía de la Plata Salamanca–Granja de Moreruela', 16949976, (-20, 40.95, 20, 41.83)),),
         stops=('salamanca', 'zamora', 'granja'), reference='plata', inspection=('Salamanca', 'Zamora'),
         coverage='The Vía de la Plata from Salamanca through Zamora to Granja de Moreruela, where the existing Camino Sanabrés map continues west, with a 10 km route corridor.'),
    dict(slug=IBERIAN_CAMINO_EXPANSION[5], family=5002,
         label='Camino Mozárabe 1/3 Almería–Granada', bundle='Camino-Mozarabe-1-of-3-Almeria-Granada',
         crs='EPSG:25830', grid='ETRS89 / UTM 30N', route_label='Camino Mozárabe',
         overlays=(('Camino Mozárabe Almería–Granada', 7400576, None),
                   ('Variante a Tocón de Quéntar', 14689195, None)),
         stops=('almeria', 'guadix', 'granada'), reference='mozarabe', inspection=('Guadix', 'Granada'),
         coverage='The Camino Mozárabe from Almería through Guadix to Granada, including the Tocón de Quéntar variant, with a 10 km route corridor.'),
    dict(slug=IBERIAN_CAMINO_EXPANSION[6], family=5003,
         label='Camino Mozárabe 2/3 Granada, Málaga and Jaén–Córdoba', bundle='Camino-Mozarabe-2-of-3-Granada-Malaga-Jaen-Cordoba',
         crs='EPSG:25830', grid='ETRS89 / UTM 30N', route_label='Camino Mozárabe',
         overlays=(('Camino Mozárabe from Granada', 1211396, (-4.80, -90, 20, 90)),
                   ('Camino Mozárabe from Málaga', 9631621, None),
                   ('Camino Mozárabe from Jaén', 9537946, None)),
         stops=('granada', 'malaga', 'jaen', 'baena', 'cordoba'), reference='mozarabe',
         inspection=('Granada', 'Córdoba'),
         coverage='The Camino Mozárabe approaches from Granada, Málaga and Jaén to their convergence and onward to Córdoba, with a 10 km route corridor.'),
    dict(slug=IBERIAN_CAMINO_EXPANSION[7], family=5004,
         label='Camino Mozárabe 3/3 Córdoba–Mérida', bundle='Camino-Mozarabe-3-of-3-Cordoba-Merida',
         crs='EPSG:25830', grid='ETRS89 / UTM 30N', route_label='Camino Mozárabe',
         overlays=(('Camino Mozárabe Córdoba–Mérida', 1211396, (-20, -90, -4.76, 90)),
                   ('Camino Mozárabe via Trujillo', 9881816, None)),
         stops=('cordoba', 'hinojosa', 'merida', 'trujillo', 'plasencia'), reference='mozarabe',
         inspection=('Córdoba', 'Mérida', 'Trujillo'),
         coverage='The Camino Mozárabe from Córdoba to Mérida plus the mapped Trujillo branch, with a 10 km route corridor.'),
    dict(slug=IBERIAN_CAMINO_EXPANSION[8], family=5005,
         label='Camino Lebaniego and Vadiniense', bundle='Camino-Lebaniego-and-Vadiniense',
         crs='EPSG:25830', grid='ETRS89 / UTM 30N', route_label='Camino Lebaniego and Vadiniense',
         overlays=(('Camino Lebaniego', 7340035, None), ('Camino Vadiniense', 8223229, None)),
         stops=('san-vicente', 'potes', 'santo-toribio', 'fuente-de', 'portilla', 'mansilla'),
         reference='lebaniego', inspection=('San Vicente de la Barquera', 'Potes', 'Mansilla de las Mulas'),
         coverage='The Camino Lebaniego from San Vicente de la Barquera to Santo Toribio and the Camino Vadiniense onward to Mansilla de las Mulas, with a 10 km route corridor.'),
)

GARMIN_NAMES = {
    IBERIAN_CAMINO_EXPANSION[0]: 'OpenBareMap Finisterre-Muxia',
    IBERIAN_CAMINO_EXPANSION[1]: 'OpenBareMap VDLP 1-4 Sevilla-Zafra',
    IBERIAN_CAMINO_EXPANSION[2]: 'OpenBareMap VDLP 2-4 Zafra-Caceres',
    IBERIAN_CAMINO_EXPANSION[3]: 'OpenBareMap VDLP 3-4 Caceres-Salamanca',
    IBERIAN_CAMINO_EXPANSION[4]: 'OpenBareMap VDLP 4-4 Salamanca-Granja',
    IBERIAN_CAMINO_EXPANSION[5]: 'OpenBareMap Mozarabe 1-3 Almeria-Granada',
    IBERIAN_CAMINO_EXPANSION[6]: 'OpenBareMap Moz 2-3 Malaga-Jaen-Cordoba',
    IBERIAN_CAMINO_EXPANSION[7]: 'OpenBareMap Mozarabe 3-3 Cordoba-Merida',
    IBERIAN_CAMINO_EXPANSION[8]: 'OpenBareMap Lebaniego-Vadiniense',
}


def relation_geometries(source, relation_ids):
    members, versions = {}, {}
    for relation in osmium.FileProcessor(str(source), osmium.osm.RELATION).with_filter(
            osmium.filter.IdFilter(relation_ids)):
        members[relation.id] = tuple(dict.fromkeys(
            member.ref for member in relation.members if member.type == 'w'))
        versions[relation.id] = relation.version
    if set(members) != set(relation_ids):
        raise ValueError('Pinned Spain extract is missing an expected Camino relation')
    way_ids = {way for row in members.values() for way in row}
    ways = {way.id: tuple(node.ref for node in way.nodes)
            for way in osmium.FileProcessor(str(source), osmium.osm.WAY)
            .with_filter(osmium.filter.IdFilter(way_ids))}
    if set(ways) != way_ids:
        raise ValueError('Pinned Spain extract is missing expected Camino route ways')
    node_ids = {node for row in ways.values() for node in row}
    nodes = {node.id: (node.lon, node.lat)
             for node in osmium.FileProcessor(str(source), osmium.osm.NODE)
             .with_filter(osmium.filter.IdFilter(node_ids))}
    if set(nodes) != node_ids:
        raise ValueError('Pinned Spain extract is missing expected Camino route nodes')
    lines = {way: LineString([nodes[node] for node in refs]) for way, refs in ways.items()}
    return ({relation: line_merge(union_all([lines[way] for way in row]))
             for relation, row in members.items()}, versions)


def linear(geometry):
    if geometry.geom_type in {'LineString', 'MultiLineString'}:
        return geometry
    parts = [part for part in geometry.geoms if part.geom_type in {'LineString', 'MultiLineString'}]
    if not parts:
        raise ValueError('Route clipping produced no linework')
    return line_merge(union_all(parts))


def update_registries():
    identity_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identity_path.read_text())
    for edition in EDITIONS:
        family, slug = edition['family'], edition['slug']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10_000 + 9_999,
                    'tileStartId': family * 10_000 + 1}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin identity already assigned')
        identities[slug] = identity
    identity_path.write_text(json.dumps(identities, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    western = next(group for group in groups if group['label'] == 'Western Europe')
    for slug in IBERIAN_CAMINO_EXPANSION:
        if slug not in western['regions']:
            western['regions'].append(slug)
    groups_path.write_text('[\n' + ',\n'.join(
        '  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {entry['id']: entry for entry in json.loads(previews_path.read_text())}
    for edition in EDITIONS:
        previews[edition['slug']] = {'id': edition['slug'], 'label': edition['label'],
                                     'url': preview_url(edition['slug'])}
    previews_path.write_text(json.dumps(list(previews.values()), indent=2) + '\n')


def main():
    source_lock = json.loads((ROOT / 'regions/camino-del-norte/sources.lock.json').read_text())
    source_record = next(item for item in source_lock['inputs'] if '/spain-' in item['path'])
    verify([source_record])
    source = ROOT / source_record['path']
    relation_ids = {relation for edition in EDITIONS for _, relation, _ in edition['overlays']}
    routes, versions = relation_geometries(source, relation_ids)
    template = json.loads((ROOT / 'regions/camino-sanabres/region.json').read_text())

    for edition in EDITIONS:
        forward = Transformer.from_crs(4326, edition['crs'], always_xy=True).transform
        reverse = Transformer.from_crs(edition['crs'], 4326, always_xy=True).transform
        project = lambda geometry: transform(geometry, forward, interleaved=False)
        unproject = lambda geometry: transform(geometry, reverse, interleaved=False)
        selected = []
        relation_records = []
        for name, relation, clipping in edition['overlays']:
            geometry = routes[relation]
            if clipping:
                geometry = linear(geometry.intersection(box(*clipping)))
            projected = project(geometry)
            selected.append((name, projected))
            relation_records.append({'name': name,
                                     'relation': f'https://www.openstreetmap.org/relation/{relation}',
                                     'relationVersion': versions[relation],
                                     'geographicClip': list(clipping) if clipping else None})
        complete = union_all([geometry for _, geometry in selected])
        corridor = complete.buffer(10_000, quad_segs=16)
        coverage = unproject(corridor)
        if not coverage.is_valid or not 1_000 <= corridor.area / 1e6 <= 18_000:
            raise ValueError(f'{edition["label"]}: unexpected corridor area {corridor.area / 1e6:,.1f} km²')

        stop_records = {key: STOPS[key] for key in edition['stops']}
        for key, (name, lon, lat) in stop_records.items():
            if project(Point(lon, lat)).distance(complete) > 15_000:
                raise ValueError(f'{edition["label"]}: route misses {name} by more than 15 km')

        out = ROOT / 'regions' / edition['slug']
        out.mkdir(parents=True, exist_ok=True)
        route_path, coverage_path = out / 'camino-route.geojson', out / 'coverage.geojson'
        save_collection(route_path, [feature(name, unproject(geometry.simplify(5, preserve_topology=True)))
                                     for name, geometry in selected])
        save_collection(coverage_path, [feature('10 km route corridor', coverage)])
        save_collection(out / 'coverage-mask.geojson',
                        [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
        save_collection(out / 'park-boundary.geojson', [])
        write(out / 'boundary-source.json', {
            'format': 'openbaremap-route-corridor-v1',
            'sources': [{**source_record, 'attribution': OSM_CREDIT}],
            'routes': relation_records,
            'reference': {'url': OFFICIAL_REFERENCES[edition['reference']],
                          'purpose': 'Published route scope and principal destinations'},
            'excludedRoute': ({'name': 'Camino Lebaniego Castellano',
                               'relation': 'https://www.openstreetmap.org/relation/21015017',
                               'reason': 'A distinct southern approach, outside this requested Lebaniego–Vadiniense connection.'}
                              if edition['slug'] == 'camino-lebaniego-vadiniense' else None),
            'bufferMetres': 10_000, 'bufferCRS': edition['crs'],
            'displaySimplificationMetres': 5,
            'routeLengthKilometres': round(sum(geometry.length for _, geometry in selected) / 1000, 2),
            'coverageSquareKilometres': round(corridor.area / 1e6, 1),
            'coverageSHA256': digest(coverage_path), 'routeSHA256': digest(route_path),
            'note': 'The displayed overlay preserves the complete pinned OSM relation linework, including mapped alternatives. Geographic clips only divide shared long-distance relations at named edition boundaries; no straight connectors are invented.',
        })

        west, south, east, north = coverage.bounds
        terrain = [floor(west), floor(south), ceil(east), ceil(north)]
        xmin, ymin, xmax, ymax = corridor.bounds
        destinations = {key: [lon, lat, 12] for key, (_, lon, lat) in stop_records.items()}
        labels = {key: name for key, (name, _, _) in stop_records.items()}
        centre = unproject(complete.representative_point())
        profile = dict(template)
        profile.update(
            id=edition['slug'], label=edition['label'], name='OpenBareMap ' + edition['label'],
            appBundleName=edition['bundle'], coverage=edition['coverage'],
            bounds=list(coverage.bounds), terrainBounds=terrain,
            coastContextBounds=[terrain[0] - 1, terrain[1] - 1, terrain[2] + 1, terrain[3] + 1],
            garminContextBounds=list(coverage.bounds), projectedCRS=edition['crs'],
            gridCRS=edition['crs'], gridName=edition['grid'],
            gridExtent=[floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                        floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
            sourceDate=SOURCE_DATE, sourceSlugs=['spain'], sourceCacheRegion='camino-del-norte',
            terrainCacheRegion='iberian-camino-expansion-inputs',
            terrainNotice=template['terrainNotice'].replace('Camino Sanabrés', edition['label']),
            garminFamilyId=edition['family'], garminTileStartId=edition['family'] * 10_000 + 1,
            garminFilename=f'OpenBareMap-{edition["bundle"]}.img',
            garminName=GARMIN_NAMES[edition['slug']],
            styleRevision=f'2.0.0-{edition["slug"]}-r1', routeOverlayLabel=edition['route_label'],
            boundaryAttribution=OSM_CREDIT, nativeLanguage='es', labelGlyphs=GLYPHS,
            inspectionNames=list(edition['inspection']), permanentIce=False,
            destinations={'island': [centre.x, centre.y, 8], **destinations},
            destinationLabels={'island': edition['label'], **labels},
            overviewLandAnchors={edition['stops'][0]: list(STOPS[edition['stops'][0]][1:]),
                                 edition['stops'][-1]: list(STOPS[edition['stops'][-1]][1:])},
            validationAnchors={key: list(stop[1:]) for key, stop in stop_records.items()},
        )
        if edition['slug'] == 'camino-lebaniego-vadiniense':
            profile.update(
                permanentIceExcludedOSMIds=[1201814787],
                permanentIceSourceNote=(
                    'El Neverón (OSM way 1201814787) was reviewed on 9 December 2026 and '
                    'excluded: it represents remnant seasonal ice patches rather than a '
                    'confirmed perennial glacier or permanent snowfield.'
                ),
            )
        write(out / 'region.json', profile)
        print(f'{edition["label"]}: {sum(geometry.length for _, geometry in selected) / 1000:,.1f} km displayed, {corridor.area / 1e6:,.1f} km²')

    update_registries()
    print('Prepared all nine Iberian Camino editions with Garmin families 4997–5005.')


if __name__ == '__main__':
    main()
