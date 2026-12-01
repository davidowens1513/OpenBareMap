#!/usr/bin/env python3
"""Prepare five Western Europe walking profiles and verify both Camino alignments."""

import json
from math import ceil, floor

import osmium
from pyproj import Transformer
from shapely import Point, box, transform, union_all
from shapely.geometry import LineString
from shapely.ops import linemerge, substring

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare
from prepare_iberian_caminos import feature, save_collection
from regions import WESTERN_EUROPE_WALKING
from stage_mountain_editions import preview_url


EUROPE = 'https://download.geofabrik.de/europe/'
OSM_CREDIT = 'OpenStreetMap contributors, ODbL'
SPAIN = {'date': '2026-11-22', 'sources': ['spain'], 'cache': 'camino-del-norte',
         'base': EUROPE + 'spain/'}
SANTIAGO = ('Santiago de Compostela', -8.54575, 42.88049)
EDITIONS = {
    'camino-ingles': {
        **SPAIN, 'label': 'Camino Inglés', 'bundle': 'Camino-Ingles', 'family': 4942, 'zone': 29,
        'language': 'gl', 'glyphs': 'ÁÉÍÓÚÜÑáéíóúüñ',
        'coverage': 'Both starts of the Camino Inglés, from Ferrol and A Coruña via Bruma and Sigüeiro to Santiago de Compostela, with a 10 km corridor.',
        'reference': 'https://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset/0049/ruta-camino-ingles',
        'destinations': {
            'ferrol': ('Ferrol', -8.24388, 43.47833), 'neda': ('Neda', -8.15994, 43.49780),
            'pontedeume': ('Pontedeume', -8.172, 43.408), 'mino': ('Miño', -8.207, 43.348),
            'betanzos': ('Betanzos', -8.212, 43.281), 'a-coruna': ('A Coruña', -8.39353, 43.37009),
            'bruma': ('Hospital de Bruma', -8.34789, 43.17187),
            'sigueiro': ('Sigüeiro', -8.439, 42.968), 'santiago': SANTIAGO,
        },
        'inspection': ['Ferrol', 'Santiago de Compostela'],
    },
    'camino-de-invierno': {
        **SPAIN, 'label': 'Camino de Invierno', 'bundle': 'Camino-de-Invierno', 'family': 4943, 'zone': 29,
        'language': 'gl', 'glyphs': 'ÁÉÍÓÚÜÑáéíóúüñ',
        'coverage': 'Ponferrada to Santiago de Compostela via Las Médulas, the Sil valley, Monforte de Lemos and A Laxe, with a 10 km corridor.',
        'reference': 'https://caminodesantiago.dgt.es/caminos/camino-de-invierno/',
        'destinations': {
            'ponferrada': ('Ponferrada', -6.58968, 42.53815), 'las-medulas': ('Las Médulas', -6.767, 42.459),
            'o-barco': ('O Barco de Valdeorras', -6.983, 42.416), 'a-rua': ('A Rúa', -7.105, 42.397),
            'quiroga': ('Quiroga', -7.269, 42.476), 'monforte': ('Monforte de Lemos', -7.512, 42.523),
            'chantada': ('Chantada', -7.773, 42.609), 'rodeiro': ('Rodeiro', -7.950, 42.651),
            'a-laxe': ('A Laxe', -8.1634632, 42.6762285), 'silleda': ('Silleda', -8.246, 42.697),
            'ponte-ulla': ('Ponte Ulla', -8.413, 42.782), 'santiago': SANTIAGO,
        },
        'inspection': ['Ponferrada', 'Santiago de Compostela'], 'centre': 'monforte',
    },
    'serra-da-estrela': {
        'label': 'Serra da Estrela', 'bundle': 'Serra-da-Estrela', 'family': 4944, 'zone': 29,
        'date': '2026-11-22', 'sources': ['portugal'], 'cache': 'rota-vicentina',
        'base': EUROPE + 'portugal/', 'language': 'pt', 'glyphs': 'ÁÂÃÀÇÉÊÍÓÔÕÚáâãàçéêíóôõú',
        'bounds': [-7.91, 40.12, -7.13, 40.71],
        'coverage': 'Serra da Estrela Natural Park and its main approaches, including Torre, the Zêzere glacial valley, Manteigas, Seia and Covilhã.',
        'reference': 'https://www.icnf.pt/conservacao/rnapareasprotegidas/parquesnaturais/pnserradaestrela',
        'destinations': {
            'torre': ('Torre', -7.6127, 40.3216), 'lagoa-comprida': ('Lagoa Comprida', -7.643, 40.366),
            'manteigas': ('Manteigas', -7.537, 40.402), 'seia': ('Seia', -7.708, 40.420),
            'covilha': ('Covilhã', -7.505, 40.280), 'gouveia': ('Gouveia', -7.593, 40.494),
            'guarda': ('Guarda', -7.266, 40.537), 'celorico': ('Celorico da Beira', -7.393, 40.637),
            'penhas-da-saude': ('Penhas da Saúde', -7.553, 40.306), 'loriga': ('Loriga', -7.690, 40.324),
            'videmonte': ('Videmonte', -7.403, 40.517), 'vale-do-rossim': ('Vale do Rossim', -7.583, 40.404),
        },
        'inspection': ['Seia', 'Manteigas'], 'centre': 'torre',
    },
    'montserrat-sant-llorenc-del-munt': {
        **SPAIN, 'label': 'Montserrat & Sant Llorenç del Munt', 'bundle': 'Montserrat-Sant-Llorenc-del-Munt',
        'family': 4945, 'zone': 31, 'language': 'ca', 'glyphs': 'ÀÇÈÉÍÏÒÓÚÜàçèéíïòóúü·',
        'bounds': [1.71, 41.53, 2.12, 41.77],
        'coverage': 'Montserrat and Sant Llorenç del Munt i l’Obac natural parks, including Sant Jeroni, La Mola, Montcau and the walking links between the two areas.',
        'reference': 'https://parcs.diba.cat/en/web/santllorenc/com-s-hi-arriba',
        'destinations': {
            'monistrol': ('Monistrol de Montserrat', 1.845, 41.611), 'monastery': ('Montserrat monastery', 1.838, 41.593),
            'sant-jeroni': ('Sant Jeroni', 1.812, 41.605), 'can-macana': ('Can Maçana', 1.769, 41.610),
            'collbato': ('Collbató', 1.828, 41.569), 'vacarisses': ('Vacarisses', 1.918, 41.607),
            'la-mola': ('La Mola', 2.018, 41.641), 'montcau': ('Montcau', 2.006, 41.676),
            'estenalles': ('Coll d’Estenalles', 1.995, 41.669), 'mura': ('Mura', 1.976, 41.699),
            'matadepera': ('Matadepera', 2.025, 41.599), 'sant-llorenc-savall': ('Sant Llorenç Savall', 2.058, 41.680),
        },
        'inspection': ['Collbató', 'Mura'], 'centre': 'monastery',
    },
    'vosges-hautes-chaumes': {
        'label': 'Vosges & Hautes Chaumes', 'bundle': 'Vosges-Hautes-Chaumes', 'family': 4946, 'zone': 32,
        'date': '2026-11-29', 'sources': ['alsace', 'lorraine', 'franche-comte'], 'base': EUROPE + 'france/',
        'overrides': {slug: EUROPE + f'france/{slug}/' for slug in ('alsace', 'lorraine', 'franche-comte')},
        'language': 'fr', 'glyphs': 'ÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸàâæçéèêëîïôœùûüÿ',
        'bounds': [6.43, 47.71, 7.47, 48.43],
        'coverage': 'The main High Vosges crest and Hautes Chaumes, including the Route des Crêtes, Lac Blanc, the Hohneck, Grand Ballon and Ballon d’Alsace.',
        'reference': 'https://visitgrandest.fr/en/lieux/route-des-cretes/',
        'destinations': {
            'sainte-marie': ('Sainte-Marie-aux-Mines', 7.185, 48.247), 'bonhomme': ('Col du Bonhomme', 7.081, 48.169),
            'lac-blanc': ('Lac Blanc', 7.094, 48.128), 'gazon-du-faing': ('Gazon du Faing', 7.067, 48.101),
            'schlucht': ('Col de la Schlucht', 7.022, 48.063), 'hohneck': ('Le Hohneck', 7.016, 48.037),
            'gerardmer': ('Gérardmer', 6.877, 48.074), 'munster': ('Munster', 7.134, 48.041),
            'markstein': ('Le Markstein', 7.030, 47.924), 'grand-ballon': ('Grand Ballon', 7.099, 47.901),
            'ballon-alsace': ('Ballon d’Alsace', 6.846, 47.822), 'cernay': ('Cernay', 7.175, 47.810),
        },
        'inspection': ['Munster', 'Cernay'], 'centre': 'hohneck',
    },
}


def route_lines(source, ids, *, exclude_roles=(), exclude_ways=()):
    members = {r.id: tuple(dict.fromkeys(m.ref for m in r.members
                                        if m.type == 'w' and m.role not in exclude_roles
                                        and m.ref not in exclude_ways))
               for r in osmium.FileProcessor(str(source), osmium.osm.RELATION)
               .with_filter(osmium.filter.IdFilter(ids))}
    if set(members) != set(ids):
        raise ValueError('Missing Camino route relation')
    way_ids = {way for row in members.values() for way in row}
    ways = {w.id: tuple(n.ref for n in w.nodes)
            for w in osmium.FileProcessor(str(source), osmium.osm.WAY)
            .with_filter(osmium.filter.IdFilter(way_ids))}
    node_ids = {node for row in ways.values() for node in row}
    nodes = {n.id: (n.lon, n.lat) for n in osmium.FileProcessor(str(source), osmium.osm.NODE)
             .with_filter(osmium.filter.IdFilter(node_ids))}
    return {r: linemerge([LineString([nodes[n] for n in ways[w]]) for w in row])
            for r, row in members.items()}


def connected(lines):
    pieces = list(lines)
    network = pieces.pop()
    while pieces:
        adjoining = [part for part in pieces if network.intersects(part)]
        if not adjoining:
            raise ValueError('Disconnected sections in Camino route')
        network = network.union(union_all(adjoining))
        pieces = [part for part in pieces if part not in adjoining]
    return network


def prepare_caminos():
    source_lock = json.loads((ROOT / 'regions/camino-del-norte/sources.lock.json').read_text())
    source = next(item for item in source_lock['inputs'] if '/spain-' in item['path'])
    verify([source])
    routes = route_lines(ROOT / source['path'], [1102966, 1868399, 2164354])
    crs = 'EPSG:25829'
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform

    def project(geometry):
        return transform(geometry, forward, interleaved=False)

    def unproject(geometry):
        return transform(geometry, reverse, interleaved=False)

    junction = project(Point(EDITIONS['camino-de-invierno']['destinations']['a-laxe'][1:]))
    sanabres = list(project(routes[2164354]).geoms)
    approach = min(sanabres, key=junction.distance)
    if junction.distance(approach) > 1:
        raise ValueError('Camino de Invierno and Camino Sanabrés no longer meet at A Laxe')
    tail = substring(approach, approach.project(junction), approach.length)
    # Downstream components share endpoints with the A Laxe-to-Ponte Ulla leg.
    downstream = [part for part in sanabres if part.bounds[2] < junction.x]
    alignments = {
        'camino-ingles': ([1102966], list(project(routes[1102966]).geoms)),
        'camino-de-invierno': ([1868399, 2164354], [*project(routes[1868399]).geoms, tail, *downstream]),
    }
    for region, (ids, parts) in alignments.items():
        edition = EDITIONS[region]
        route = connected(parts)
        for key, (label, lon, lat) in edition['destinations'].items():
            if route.distance(project(Point(lon, lat))) > 900:
                raise ValueError(f'{region}: alignment misses {label}')
        length_km = route.length / 1000
        lo, hi = (125, 150) if region == 'camino-ingles' else (245, 285)
        if not lo <= length_km <= hi:
            raise ValueError(f'{region}: unexpected total mapped route length {length_km:.1f} km')
        corridor = route.buffer(10_000, quad_segs=16)
        footprint = unproject(corridor)
        overlay = unproject(route.simplify(5, preserve_topology=True))
        if not footprint.is_valid or not footprint.covers(overlay):
            raise ValueError(f'{region}: footprint does not cover the route')
        target = ROOT / 'regions' / region
        target.mkdir(parents=True, exist_ok=True)
        save_collection(target / 'camino-route.geojson', [feature(edition['label'], overlay)])
        save_collection(target / 'coverage.geojson', [feature('10 km route corridor', footprint)])
        save_collection(target / 'coverage-mask.geojson',
                        [feature('Outside map coverage', box(-180, -85, 180, 85).difference(footprint))])
        save_collection(target / 'park-boundary.geojson', [])
        write(target / 'boundary-source.json', {
            'sources': [{**source, 'attribution': OSM_CREDIT}], 'routeRelations': ids,
            'routeReference': edition['reference'], 'bufferMetres': 10_000, 'bufferCRS': crs,
            'routeLengthKilometres': round(length_km, 2),
            'coverageSquareKilometres': round(corridor.area / 1e6, 1),
            'coverageSHA256': digest(target / 'coverage.geojson'),
            'routeSHA256': digest(target / 'camino-route.geojson'),
        })
        edition.update(bounds=list(footprint.bounds), corridor=True)
        print(f'{edition["label"]}: {length_km:.1f} km of connected alignment', flush=True)


def main():
    if tuple(EDITIONS) != WESTERN_EUROPE_WALKING:
        raise ValueError('Build profiles differ from the registered edition order')
    prepare_caminos()
    registry_path = ROOT / 'garmin/map-identities.json'
    registry = json.loads(registry_path.read_text())
    for slug, edition in EDITIONS.items():
        family = edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family * 10_000 + 9_999, 'tileStartId': family * 10_000 + 1}
        if registry.get(slug, identity) != identity or any(
                other != slug and family == record['familyId'] for other, record in registry.items()):
            raise ValueError(f'{slug}: Garmin family ID already in use')
        registry[slug] = identity
        if not all(box(*edition['bounds']).covers(Point(lon, lat))
                   for _, lon, lat in edition['destinations'].values()):
            raise ValueError(f'{slug}: a named coverage point is outside the regional bounds')
        prepare(slug, {**edition, 'terrain_cache': 'western-europe-walking-inputs', 'ice': True})
        path = ROOT / 'regions' / slug / 'region.json'
        profile = json.loads(path.read_text())
        crs = f'EPSG:{25800 + edition["zone"]}'
        transformer = Transformer.from_crs(4326, crs, always_xy=True)
        west, south, east, north = transformer.transform_bounds(*edition['bounds'])
        profile.update(projectedCRS=crs, gridCRS=crs, gridName=f'ETRS89 / UTM {edition["zone"]}N',
                       gridExtent=[floor(west / 10000) * 10000, ceil(east / 10000) * 10000,
                                   floor(south / 10000) * 10000, ceil(north / 10000) * 10000])
        if centre := edition.get('centre'):
            profile['destinations']['island'] = [*profile['destinations'][centre][:2], 9]
        if edition.get('corridor'):
            profile.update(routeCorridor=True, coverageBoundary=True, coverageBoundaryLabel='10 km map coverage limit',
                           routeOverlayLabel=edition['label'], boundaryAttribution=OSM_CREDIT)
            profile['overviewLandAnchors'] = {'santiago': list(SANTIAGO[1:])}
        write(path, profile)
    registry_path.write_text(json.dumps(registry, indent=2) + '\n')

    groups_path = ROOT / 'config/preview-region-groups.json'
    groups = json.loads(groups_path.read_text())
    group = next(group for group in groups if group['label'] == 'Western Europe')
    group['regions'].extend(slug for slug in EDITIONS if slug not in group['regions'])
    groups_path.write_text('[\n' + ',\n'.join('  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':'))
                                               for row in groups) + '\n]\n')

    catalogue_path = ROOT / 'config/preview-regions.json'
    catalogue = {item['id']: item for item in json.loads(catalogue_path.read_text())}
    for slug, edition in EDITIONS.items():
        catalogue[slug] = {'id': slug, 'label': edition['label'], 'url': preview_url(slug)}
    catalogue_path.write_text(json.dumps(list(catalogue.values()), ensure_ascii=True, indent=2) + '\n')



if __name__ == '__main__':
    main()
