#!/usr/bin/env python3
"""Prepare the GR5, GR130, GR131, GR132, GR141 and GR93 route maps."""

from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import box, line_interpolate_point, line_merge, transform, union_all

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import feature_collection, relation_geometries
from regions import GR5, GR131, NEXT_GR_ROUTES
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-08'
STAMP = '261208'
BUFFER_METRES = 10_000
CACHE = 'next-gr-routes-inputs'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
FRANCE_BASE = 'https://download.geofabrik.de/europe/france/'
SPAIN_BASE = 'https://download.geofabrik.de/europe/spain/'
CANARY_BASE = 'https://download.geofabrik.de/africa/canary-islands/'
DATA = ROOT / 'data/regions' / CACHE
GR5_RELATIONS = DATA / 'gr5-relations'


def edition(label, bundle, family, route, country, zone, sources, base, roots,
            reference, coverage, group, *, overrides=None, route_inputs='basemap',
            require_summits=True):
    return {
        'label': label, 'bundle': bundle, 'family': family, 'route': route,
        'country': country, 'zone': zone, 'sources': sources, 'base': base,
        'roots': roots, 'reference': reference, 'coverage': coverage,
        'group': group, 'overrides': overrides or {},
        'routeInputs': route_inputs, 'requireSummitFeatures': require_summits,
    }


FRANCE_OVERRIDES = {
    'rhone-alpes': FRANCE_BASE + 'rhone-alpes/',
    'provence-alpes-cote-d-azur': FRANCE_BASE + 'provence-alpes-cote-d-azur/',
    'switzerland': 'https://download.geofabrik.de/europe/',
    'nord-ovest': 'https://download.geofabrik.de/europe/italy/',
}
GR5_REFERENCE = 'https://www.ffrandonnee.fr/randonner/sentiers/gr-5-le-sentier-de-l-europe'


EDITIONS = {
    'gr5-1-saint-gingolph-les-houches': edition(
        'GR5 1/5 Saint-Gingolph–Les Houches',
        'GR5-1-Saint-Gingolph-Les-Houches', 5194, 'GR5', 'France', 32,
        ('rhone-alpes', 'switzerland'), FRANCE_BASE,
        ((14060187, {''}), (20620145, {''}), (20623407, {''})),
        GR5_REFERENCE,
        ('The formal GR5 from Saint-Gingolph to Les Houches, together with '
         'the mapped Thonon approach, with 10 km of offline topographic '
         'coverage on each side of the route.'),
        'European Alps', overrides=FRANCE_OVERRIDES, route_inputs='gr5'),
    'gr5-2-les-houches-tignes': edition(
        'GR5 2/5 Les Houches–Tignes', 'GR5-2-Les-Houches-Tignes', 5195,
        'GR5', 'France', 32, ('rhone-alpes', 'nord-ovest'), FRANCE_BASE,
        ((20623406, {''}),), GR5_REFERENCE,
        ('The formal GR5 from Les Houches to Tignes, with 10 km of offline '
         'topographic coverage on each side of the route.'),
        'European Alps', overrides=FRANCE_OVERRIDES, route_inputs='gr5'),
    'gr5-3-tignes-briancon': edition(
        'GR5 3/5 Tignes–Briançon', 'GR5-3-Tignes-Briancon', 5196,
        'GR5', 'France', 32,
        ('rhone-alpes', 'provence-alpes-cote-d-azur', 'nord-ovest'), FRANCE_BASE,
        ((20623405, {''}),), GR5_REFERENCE,
        ('The formally mapped GR5 sections from Tignes to Briançon, with 10 '
         'km of offline topographic coverage on each side of the route. '
         'Unmapped gaps are not bridged.'),
        'European Alps', overrides=FRANCE_OVERRIDES, route_inputs='gr5'),
    'gr5-4-briancon-saint-etienne-de-tinee': edition(
        'GR5 4/5 Briançon–Saint-Étienne-de-Tinée',
        'GR5-4-Briancon-Saint-Etienne-de-Tinee', 5197, 'GR5', 'France', 32,
        ('provence-alpes-cote-d-azur', 'nord-ovest'), FRANCE_BASE,
        ((20623404, {''}),),
        GR5_REFERENCE,
        ('The formal GR5 from Briançon to Saint-Étienne-de-Tinée, with 10 km '
         'of offline topographic coverage on each side of the route.'),
        'European Alps', overrides=FRANCE_OVERRIDES, route_inputs='gr5'),
    'gr5-5-saint-etienne-de-tinee-nice': edition(
        'GR5 5/5 Saint-Étienne-de-Tinée–Nice',
        'GR5-5-Saint-Etienne-de-Tinee-Nice', 5198, 'GR5', 'France', 32,
        ('provence-alpes-cote-d-azur', 'nord-ovest'), FRANCE_BASE,
        ((18813517, {''}),),
        GR5_REFERENCE,
        ('The formal GR5 from Saint-Étienne-de-Tinée to Nice, with 10 km of '
         'offline topographic coverage on each side of the route.'),
        'European Alps', overrides=FRANCE_OVERRIDES, route_inputs='gr5'),
    'gr130-la-palma': edition(
        'GR130 Camino Real de la Costa', 'GR130-Camino-Real-de-la-Costa',
        5199, 'GR130', 'Spain', 28, ('canary-islands',), CANARY_BASE,
        ((1361083, {''}),),
        'https://www.senderosdelapalma.es/',
        ('The complete eight-stage GR130 Camino Real de la Costa circuit '
         'around La Palma, with 10 km of offline topographic coverage on '
         'each side of the formal route.'),
        'Atlantic Islands'),
    'gr131-1-lanzarote': edition(
        'GR131 1/7 Órzola–Playa Blanca', 'GR131-1-Orzola-Playa-Blanca',
        5200, 'GR131', 'Spain', 28, ('canary-islands',), CANARY_BASE,
        ((6171552, {''}),),
        'https://www.mapa.gob.es/es/desarrollo-rural/temas/caminos-naturales/caminos-naturales/sector-canario/lanzarote/default.aspx',
        ('The complete implemented GR131 across Lanzarote from Órzola to '
         'Playa Blanca, with 10 km of offline topographic coverage on each '
         'side of the route.'), 'Atlantic Islands'),
    'gr131-2-fuerteventura': edition(
        'GR131 2/7 Corralejo–Punta de Jandía',
        'GR131-2-Corralejo-Punta-de-Jandia', 5201, 'GR131', 'Spain', 28,
        ('canary-islands',), CANARY_BASE, ((3353722, {''}),),
        'https://www.mapa.gob.es/es/desarrollo-rural/temas/caminos-naturales/caminos-naturales/sector-canario/fuerteventura/default.aspx',
        ('The implemented GR131 Camino Natural de Fuerteventura from '
         'Corralejo towards Punta de Jandía, with 10 km of offline '
         'topographic coverage on each side of the formal route.'),
        'Atlantic Islands'),
    'gr131-3-gran-canaria': edition(
        'GR131 3/7 Agaete–El Burreo', 'GR131-3-Agaete-El-Burreo', 5202,
        'GR131', 'Spain', 28, ('canary-islands',), CANARY_BASE,
        ((17418408, {''}),),
        'https://www.fedme.es/senderos/',
        ('The currently implemented GR131 across Gran Canaria from Agaete to '
         'El Burreo, with 10 km of offline topographic coverage on each side '
         'of the mapped route.'), 'Atlantic Islands'),
    'gr131-4-tenerife': edition(
        'GR131 4/7 La Esperanza–Arona', 'GR131-4-La-Esperanza-Arona', 5203,
        'GR131', 'Spain', 28, ('canary-islands',), CANARY_BASE,
        ((1122328, {''}),),
        'https://www.mapa.gob.es/es/desarrollo-rural/temas/caminos-naturales/caminos-naturales/sector-canario/anaga-chasna/default.aspx',
        ('The complete implemented GR131 Camino Natural Anaga–Chasna from '
         'La Esperanza to Arona, with 10 km of offline topographic coverage '
         'on each side of the route.'), 'Atlantic Islands'),
    'gr131-5-la-gomera': edition(
        'GR131 5/7 San Sebastián–Vallehermoso',
        'GR131-5-San-Sebastian-Vallehermoso', 5204, 'GR131', 'Spain', 28,
        ('canary-islands',), CANARY_BASE, ((65529, {''}),),
        'https://www.fedme.es/senderos/',
        ('The complete implemented GR131 across La Gomera from San Sebastián '
         'to Vallehermoso, with 10 km of offline topographic coverage on '
         'each side of the route.'), 'Atlantic Islands'),
    'gr131-6-la-palma': edition(
        'GR131 6/7 Puerto de Tazacorte–Fuencaliente',
        'GR131-6-Puerto-de-Tazacorte-Fuencaliente', 5205, 'GR131', 'Spain',
        28, ('canary-islands',), CANARY_BASE, ((49155, {''}),),
        'https://www.senderosdelapalma.es/',
        ('The complete implemented GR131 El Bastón across La Palma from '
         'Puerto de Tazacorte to Fuencaliente, with 10 km of offline '
         'topographic coverage on each side of the route.'),
        'Atlantic Islands'),
    'gr131-7-el-hierro': edition(
        'GR131 7/7 Tamaduste–Orchilla', 'GR131-7-Tamaduste-Orchilla', 5206,
        'GR131', 'Spain', 28, ('canary-islands',), CANARY_BASE,
        ((448364, {''}),),
        'https://www.mapa.gob.es/es/desarrollo-rural/temas/caminos-naturales/caminos-naturales/sector-canario/hierro/sendero_gr131.aspx',
        ('The complete implemented GR131 Camino de la Virgen across El '
         'Hierro from Tamaduste towards Orchilla, with 10 km of offline '
         'topographic coverage on each side of the route.'),
        'Atlantic Islands'),
    'gr132-la-gomera': edition(
        'GR132 Camino Natural Costas de La Gomera',
        'GR132-Camino-Natural-Costas-de-La-Gomera', 5207, 'GR132', 'Spain',
        28, ('canary-islands',), CANARY_BASE, ((19807759, {''}),),
        'https://www.mapa.gob.es/es/desarrollo-rural/temas/caminos-naturales/caminos-naturales/sector-canario/gomera/default.aspx',
        ('The complete eight-stage GR132 Camino Natural Costas de La Gomera '
         'circuit and its mapped alternative, with 10 km of offline '
         'topographic coverage on each side of the routes.'),
        'Atlantic Islands'),
    'gr141-serrania-de-ronda': edition(
        'GR141 Gran Senda de la Serranía de Ronda',
        'GR141-Gran-Senda-de-la-Serrania-de-Ronda', 5208, 'GR141', 'Spain',
        30, ('spain',), SPAIN_BASE, ((6319386, {''}),),
        'https://www.gransendademalaga.es/es/gran-senda-de-la-serrania-de-ronda-gr-141',
        ('The complete six-stage GR141 Gran Senda de la Serranía de Ronda '
         'circuit, with 10 km of offline topographic coverage on each side '
         'of the formal route.'), 'Western Europe'),
    'gr93-sierras-de-la-rioja': edition(
        'GR93 Sierras de La Rioja', 'GR93-Sierras-de-La-Rioja', 5209,
        'GR93', 'Spain', 30, ('spain',), SPAIN_BASE, ((2656896, {''}),),
        'https://lariojaturismo.com/comunidad/larioja/recurso/sendero-sierras-de-la-rioja-gr-93/6c64a351-ed93-4687-942c-56f9f85e55bd',
        ('The complete implemented GR93 Sierras de La Rioja, with 10 km of '
         'offline topographic coverage on each side of the formal route.'),
        'Western Europe'),
}


def source_paths(spec):
    return tuple(DATA / f'{slug}-{STAMP}.osm.pbf' for slug in spec['sources'])


def source_url(spec, slug, path):
    return spec['overrides'].get(slug, spec['base']) + path.name


def route_paths(spec):
    if spec['routeInputs'] == 'gr5':
        return tuple(GR5_RELATIONS / f'{root}.osm' for root, _roles in spec['roots'])
    return source_paths(spec)


def source_records(spec):
    records = []
    for slug, path in zip(spec['sources'], source_paths(spec)):
        records.append({
            'url': source_url(spec, slug, path),
            'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
            'sha256': digest(path), 'attribution': OSM_ATTRIBUTION,
        })
    return records


def route_source_records(spec):
    if spec['routeInputs'] != 'gr5':
        return source_records(spec)
    return [{
        'url': f'https://api.openstreetmap.org/api/0.6/relation/{root}/full',
        'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
        'sha256': digest(path), 'attribution': OSM_ATTRIBUTION,
    } for (root, _roles), path in zip(spec['roots'], route_paths(spec))]


def prepare(slug, spec, geometry, relation_versions):
    crs = f'EPSG:326{spec["zone"]}'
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
    write(directory / 'trail-route.geojson',
          feature_collection(((spec['route'], display),)))
    write(directory / 'coverage.geojson',
          feature_collection((('10 km map coverage limit', corridor),)))
    write(directory / 'coverage-mask.geojson', feature_collection((
        ('Outside map coverage', box(-180, -85, 180, 85).difference(corridor)),)))
    write(directory / 'park-boundary.geojson',
          {'type': 'FeatureCollection', 'features': []})

    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'sources': source_records(spec),
        'routeSources': route_source_records(spec),
        'routeRelations': relation_versions,
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope and status'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs,
        'routeLengthsKilometres': {
            spec['route']: round(metric.length / 1000, 2)},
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
        'label': spec['label'], 'bundle': spec['bundle'],
        'family': spec['family'], 'zone': spec['zone'],
        'bounds': list(corridor.bounds), 'date': SNAPSHOT,
        'sources': list(spec['sources']), 'base': spec['base'],
        'overrides': spec['overrides'], 'cache': CACHE, 'terrain_cache': CACHE,
        'language': 'fr' if spec['country'] == 'France' else 'es',
        'glyphs': ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                   'ÀÂÇÉÈÊËÎÏÔÙÛÜŸŒàâçéèêëîïôùûüÿœ'
                   'ÁÍÑÓÚÜáíñóúü·’'),
        'coverage': spec['coverage'], 'destinations': stops, 'inspection': [],
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    centre = transform(metric.interpolate(metric.length / 2), unproject,
                       interleaved=False)
    profile.update({
        'country': spec['country'], 'clipSource': True,
        'clipBasemap': True, 'ignoreSourceHeaderBounds': True,
        'routeCorridor': True, 'routeBufferMetres': BUFFER_METRES,
        'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route',
        'routeOverlayLabel': spec['route'],
        'boundaryAttribution': OSM_ATTRIBUTION,
        'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True,
        'requireSummitFeatures': spec['requireSummitFeatures'],
        'overviewLandAnchors': {'route centre': [centre.x, centre.y]},
        'destinations': {
            **profile['destinations'], 'island': [centre.x, centre.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [
            floor(xmin / 10_000) * 10_000,
            ceil(xmax / 10_000) * 10_000,
            floor(ymin / 10_000) * 10_000,
            ceil(ymax / 10_000) * 10_000,
        ],
        'optionalBasemapLayers': [
            'water_name', 'station', 'railway', 'ferry', 'cycling_route',
            'island_name', 'boundary', 'hiking_route', 'natural_line',
        ],
    })
    write(profile_path, profile)
    print(f'{spec["label"]}: {metric.length / 1000:,.1f} km', flush=True)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {
            'familyId': family, 'productId': 1,
            'tileStartId': family * 10_000 + 1,
            'tileEndId': family * 10_000 + 9_999,
        }
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family
                for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    write(identities_path, identities)

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug, spec in EDITIONS.items():
        previews[slug] = {
            'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    write(previews_path, list(previews.values()))

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    by_label = {group['label']: group for group in groups}
    for slug, spec in EDITIONS.items():
        target = by_label[spec['group']]['regions']
        if slug not in target:
            target.append(slug)
    write(groups_path, groups)


def main():
    if tuple(EDITIONS) != NEXT_GR_ROUTES:
        raise ValueError('Next GR specifications and registry differ')
    missing = [
        str(path) for spec in EDITIONS.values()
        for path in (*source_paths(spec), *route_paths(spec)) if not path.is_file()
    ]
    if missing:
        raise FileNotFoundError('Missing pinned route inputs: ' + ', '.join(dict.fromkeys(missing)))
    for slug, spec in EDITIONS.items():
        routes = relation_geometries(route_paths(spec), tuple(spec['roots']))
        geometry = line_merge(union_all([
            routes[root][0] for root, _roles in spec['roots']]))
        versions = {
            key: value for root, _roles in spec['roots']
            for key, value in routes[root][1].items()
        }
        prepare(slug, spec, geometry, versions)
    register()
    if tuple(EDITIONS)[:len(GR5)] != GR5 or tuple(EDITIONS)[len(GR5) + 1:len(GR5) + 1 + len(GR131)] != GR131:
        raise ValueError('Numbered route set order differs from edition order')
    print('Prepared sixteen formal GR route-corridor editions.')


if __name__ == '__main__':
    main()
