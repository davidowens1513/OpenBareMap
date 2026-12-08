#!/usr/bin/env python3
"""Prepare the GR92 map set and six standalone Spanish GR trail maps."""

from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import box, line_interpolate_point, line_merge, transform, union_all

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import feature_collection, relation_geometries
from regions import GR92, SPANISH_GRS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-07'
BUFFER_METRES = 10_000
CACHE = 'spanish-gr-inputs'
SPAIN_BASE = 'https://download.geofabrik.de/europe/spain/'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
SOURCE = ROOT / 'data/regions' / CACHE / 'spain-261207.osm.pbf'

CATALONIA_STAGES = (
    18727792, 18727791, 18727790, 18727789, 18727788, 18727787,
    18727786, 18727785, 18727784, 18727783, 18727830, 18727829,
    18727828, 18727827, 18727826, 18727854, 18727853, 18727852,
    18727851, 18727850, 18727897, 18727896, 18727895, 18727894,
    18727893, 18727918, 18727917, 18727916, 18727915, 18727914,
    18727913, 18727921, 18727920,
)


def edition(label, bundle, family, route, reference, coverage, roots, zone=30,
            parent_versions=None):
    return {
        'label': label, 'bundle': bundle, 'family': family, 'route': route,
        'reference': reference, 'coverage': coverage, 'roots': roots,
        'zone': zone, 'parentVersions': parent_versions or {},
    }


EDITIONS = {
    'gr92-1-portbou-baixador-vallvidrera': edition(
        'GR92 1/5 Portbou–Baixador de Vallvidrera',
        'GR92-1-Portbou-Baixador-de-Vallvidrera', 5173, 'GR92',
        'https://senders.feec.cat/fem-muntanya/senders/sender/gr-92-sender-de-la-mediterranea/',
        'The formal GR92 stages from Portbou to Baixador de Vallvidrera, with 10 km of offline topographic coverage on each side of the mapped route.',
        tuple((root, {''}) for root in CATALONIA_STAGES[:18]), 31,
        {'12770070': 252}),
    'gr92-2-baixador-vallvidrera-les-cases-alcanar': edition(
        'GR92 2/5 Baixador de Vallvidrera–Les Cases d’Alcanar',
        'GR92-2-Baixador-de-Vallvidrera-Les-Cases-d-Alcanar', 5174, 'GR92',
        'https://senders.feec.cat/fem-muntanya/senders/sender/gr-92-sender-de-la-mediterranea/',
        'The formal GR92 stages from Baixador de Vallvidrera to Les Cases d’Alcanar, with 10 km of offline topographic coverage on each side of the mapped route.',
        tuple((root, {''}) for root in CATALONIA_STAGES[18:]), 31,
        {'12770070': 252}),
    'gr92-3-guardamar-pilar-horadada': edition(
        'GR92 3/5 Guardamar–Pilar de la Horadada',
        'GR92-3-Guardamar-Pilar-de-la-Horadada', 5175, 'GR92',
        'https://senders.femecv.com/es/sendero/ver/gr-92',
        'The two currently homologated GR92 stages from Guardamar del Segura to Pilar de la Horadada, with 10 km of offline topographic coverage on each side of the mapped route.',
        ((18718074, {''}),)),
    'gr92-4-san-pedro-pinatar-aguilas': edition(
        'GR92 4/5 San Pedro del Pinatar–Águilas',
        'GR92-4-San-Pedro-del-Pinatar-Aguilas', 5176, 'GR92',
        'https://www.senderosgr.es/es/gr-92-region-de-murcia/',
        'The implemented GR92 route across Murcia from San Pedro del Pinatar towards Águilas, with 10 km of offline topographic coverage on each side of the mapped route.',
        ((12770069, {''}),)),
    'gr92-5-nerja-tarifa': edition(
        'GR92 5/5 Nerja–Tarifa', 'GR92-5-Nerja-Tarifa', 5177, 'GR92',
        'https://www.senderosgr.es/es/gr-92-region-de-murcia/',
        'The implemented GR92 sections from Nerja through Málaga and Cádiz to Tarifa, with 10 km of offline topographic coverage on each side of the mapped route. Unmapped discontinuities are not bridged.',
        ((6367857, {''}), (17773674, {''}))),
    'gr221-ruta-pedra-en-sec': edition(
        'GR221 Ruta de Pedra en Sec', 'GR221-Ruta-de-Pedra-en-Sec', 5178,
        'GR221',
        'https://caminsdepedra.conselldemallorca.cat/en/dry-stone-route-gr-221',
        'The nine formal GR221 Ruta de Pedra en Sec stages from Port d’Andratx to Port de Pollença, with 10 km of offline topographic coverage on each side of the route.',
        ((16358020, {''}),), 31),
    'gr223-cami-de-cavalls': edition(
        'GR223 Camí de Cavalls', 'GR223-Cami-de-Cavalls', 5179, 'GR223',
        'https://www.menorca.es/es/Cami_de_cavalls/8904',
        'The complete GR223 Camí de Cavalls circuit around Menorca, with 10 km of offline topographic coverage on each side of the formal route.',
        ((1501400, {''}),), 31),
    'gr240-sulayr': edition(
        'GR240 Sulayr', 'GR240-Sulayr', 5180, 'GR240',
        'https://fedamon.com/index.php/2013-04-16-17-25-49/11-federacion/172-sendero-gr-240',
        'The complete 19-stage GR240 Sulayr circuit around Sierra Nevada, with 10 km of offline topographic coverage on each side of the formal route.',
        ((8883098, {''}),)),
    'gr247-bosques-del-sur': edition(
        'GR247 Bosques del Sur', 'GR247-Bosques-del-Sur', 5181, 'GR247',
        'https://misendafedme.es/buscador-de-senderos/gr/gr-247-bosques-del-sur-andalucia',
        'The complete GR247 Bosques del Sur circuit and its formal variants, with 10 km of offline topographic coverage on each side of the mapped routes.',
        ((12008795, {'', 'alternative'}),)),
    'gr249-gran-senda-de-malaga': edition(
        'GR249 Gran Senda de Málaga', 'GR249-Gran-Senda-de-Malaga', 5182,
        'GR249', 'https://www.gransendademalaga.es/',
        'The complete 35-stage GR249 Gran Senda de Málaga circuit, with 10 km of offline topographic coverage on each side of the formal route.',
        ((3638656, {''}),)),
    'gr48-sierra-morena': edition(
        'GR48 Sierra Morena', 'GR48-Sierra-Morena', 5183, 'GR48',
        'https://misendafedme.es/buscador-de-senderos/gr/gr-48-sierra-morena-andalucia',
        'The implemented GR48 Sierra Morena route from Barrancos to Santa Elena, with 10 km of offline topographic coverage on each side of the formal route.',
        ((5936236, {'', 'alternative'}),)),
}

# Use known on-land route locations for low-zoom land-background validation.
# Line interpolation can otherwise select a coastal segment whose centre falls
# just offshore after generalisation.
LAND_ANCHORS = {
    'gr92-1-portbou-baixador-vallvidrera': [2.1734, 41.3851],
    'gr92-2-baixador-vallvidrera-les-cases-alcanar': [1.2445, 41.1189],
    'gr92-3-guardamar-pilar-horadada': [-0.7051, 37.9475],
    'gr92-4-san-pedro-pinatar-aguilas': [-0.9862, 37.6057],
    'gr92-5-nerja-tarifa': [-4.8851, 36.5101],
    'gr221-ruta-pedra-en-sec': [2.7150, 39.7650],
    'gr223-cami-de-cavalls': [4.0500, 39.9500],
}


def prepare(slug, spec, geometry, relation_versions):
    crs = f'EPSG:258{spec["zone"]}'
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False)
    if metric.is_empty or metric.length < 25_000:
        raise ValueError(f'{slug}: missing or implausibly short route geometry')
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = transform(metric.simplify(5, preserve_topology=True), unproject,
                        interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection(((spec['route'], display),)))
    write(directory / 'coverage.geojson', feature_collection((('10 km map coverage limit', corridor),)))
    write(directory / 'coverage-mask.geojson', feature_collection((
        ('Outside map coverage', box(-180, -85, 180, 85).difference(corridor)),)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})

    source_record = {
        'url': SPAIN_BASE + SOURCE.name, 'path': str(SOURCE.relative_to(ROOT)),
        'bytes': SOURCE.stat().st_size, 'sha256': digest(SOURCE),
        'attribution': OSM_ATTRIBUTION,
    }
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'sources': [source_record],
        'routeRelations': {**relation_versions, **spec['parentVersions']},
        'reference': {'url': spec['reference'], 'purpose': 'Official route scope and status'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs,
        'routeLengthsKilometres': {spec['route']: round(metric.length / 1000, 2)},
        'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('The route overlay expands pinned OpenStreetMap relations. '
                 'No straight route connectors are invented across gaps.'),
    })

    longest = max(metric.geoms, key=lambda line: line.length) \
        if metric.geom_type == 'MultiLineString' else metric
    points = [transform(line_interpolate_point(longest, fraction, normalized=True),
                        unproject, interleaved=False) for fraction in (0, 0.5, 1)]
    stops = {
        key: (label, point.x, point.y)
        for key, label, point in zip(
            ('start', 'middle', 'finish'),
            ('Route start', 'Route midpoint', 'Route finish'), points)
    }
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'], 'family': spec['family'],
        'zone': spec['zone'], 'bounds': list(corridor.bounds), 'date': SNAPSHOT,
        'sources': ['spain'], 'base': SPAIN_BASE, 'overrides': {},
        'cache': CACHE, 'terrain_cache': CACHE, 'language': 'es',
        'glyphs': ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                   'ÁÉÍÑÓÚÜáéíñóúüÀÈÒàèòÇç·’'),
        'coverage': spec['coverage'], 'destinations': stops, 'inspection': [],
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    midpoint = points[1]
    profile.update({
        'country': 'Spain', 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES, 'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': spec['route'],
        'boundaryAttribution': OSM_ATTRIBUTION, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': slug not in {*GR92, 'gr223-cami-de-cavalls'},
        'overviewLandAnchors': {
            'route midpoint': LAND_ANCHORS.get(slug, [midpoint.x, midpoint.y])},
        'destinations': {**profile['destinations'], 'island': [midpoint.x, midpoint.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry',
                                  'cycling_route', 'island_name', 'boundary',
                                  'hiking_route', 'natural_line'],
    })
    write(profile_path, profile)
    print(f'{spec["label"]}: {metric.length / 1000:,.1f} km', flush=True)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileStartId': family * 10_000 + 1,
                    'tileEndId': family * 10_000 + 9_999}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family
                for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    write(identities_path, identities)

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug, spec in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    write(previews_path, list(previews.values()))

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    by_label = {group['label']: group for group in groups}
    western = by_label['Western Europe']['regions']
    islands = by_label['Mediterranean Islands']['regions']
    for slug in EDITIONS:
        target = islands if slug in {'gr221-ruta-pedra-en-sec', 'gr223-cami-de-cavalls'} else western
        if slug not in target:
            target.append(slug)
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != SPANISH_GRS:
        raise ValueError('Spanish GR specifications and registry differ')
    if not SOURCE.is_file():
        raise FileNotFoundError('Missing dated Geofabrik Spain extract: ' + str(SOURCE))
    root_specs = tuple((root, roles) for spec in EDITIONS.values()
                       for root, roles in spec['roots'])
    routes = relation_geometries((SOURCE,), root_specs)
    for slug, spec in EDITIONS.items():
        geometry = line_merge(union_all([routes[root][0] for root, _roles in spec['roots']]))
        versions = {key: value for root, _roles in spec['roots']
                    for key, value in routes[root][1].items()}
        prepare(slug, spec, geometry, versions)
    register()
    print('Prepared the five-map GR92 set and six standalone Spanish GR editions.')


if __name__ == '__main__':
    main()
