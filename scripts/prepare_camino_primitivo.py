#!/usr/bin/env python3
"""Prepare the Camino Primitivo from the accepted Spain snapshot and Francés route."""

import json
from math import ceil, floor

import osmium
from pyproj import Geod, Transformer
from shapely import Point, box, transform
from shapely.geometry import LineString, shape
from shapely.ops import linemerge

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_iberian_caminos import FRENCH_CREDIT, join, save_collection, feature, tails_at_junction


REGION = 'camino-primitivo'
LABEL = 'Camino Primitivo'
CRS = 'EPSG:25829'
FAMILY = 4921
MAIN_STAGES = (
    (2163938, 'grado', 'Grau/Grado'),
    (19586861, 'salas', 'Salas'),
    (19586860, 'tineo', 'Tinéu'),
    (19586862, 'pola-de-allande', 'Pola de Allande'),
    (19586859, 'a-mesa', 'A Mesa'),
    (19586857, 'grandas-de-salime', 'Grandas de Salime'),
    (19586856, 'a-fonsagrada', 'A Fonsagrada'),
    (19586855, 'o-cadavo', 'O Cádavo'),
    (19586854, 'lugo', 'Lugo'),
    (19586853, 'san-romao-da-retorta', 'San Romao da Retorta'),
    (10526092, 'melide', 'Melide'),
)
HOSPITALES = 19586858
GRADO_ROUNDABOUT = 80340316
GEOD = Geod(ellps='WGS84')
OSM_CREDIT = 'OpenStreetMap contributors, ODbL'
REFERENCE = 'https://www.turismoasturias.es/documents/39908/2503751/CaminoSantiago_ES.pdf/e3048e60-2cb9-2b39-a441-055f4f2287b7'


def osm_stages(source):
    relation_ids = [stage[0] for stage in MAIN_STAGES] + [HOSPITALES]
    members = {
        relation.id: [member.ref for member in relation.members if member.type == 'w']
        for relation in osmium.FileProcessor(str(source), osmium.osm.RELATION)
        .with_filter(osmium.filter.IdFilter(relation_ids))
    }
    if members.keys() != set(relation_ids):
        raise ValueError('Missing Camino stage relations in the pinned Spain extract')
    way_ids = {way for ways in members.values() for way in ways}
    ways = {
        way.id: [node.ref for node in way.nodes]
        for way in osmium.FileProcessor(str(source), osmium.osm.WAY)
        .with_filter(osmium.filter.IdFilter(way_ids))
    }
    node_ids = {node for nodes in ways.values() for node in nodes}
    nodes = {
        node.id: (node.lon, node.lat)
        for node in osmium.FileProcessor(str(source), osmium.osm.NODE)
        .with_filter(osmium.filter.IdFilter(node_ids))
    }
    return {
        relation: linemerge([LineString([nodes[node] for node in ways[way]])
                             for way in member_ways if way != GRADO_ROUNDABOUT])
        for relation, member_ways in members.items()
    }


def orient(line, start):
    if Point(line.coords[0]).distance(start) > Point(line.coords[-1]).distance(start):
        return line.reverse()
    return line


def main():
    source_lock = json.loads((ROOT/'regions/camino-del-norte/sources.lock.json').read_text())
    source = next(item for item in source_lock['inputs'] if '/spain-' in item['path'])
    verify([source])
    stages = osm_stages(ROOT/source['path'])
    forward = Transformer.from_crs(4326, CRS, always_xy=True).transform
    reverse = Transformer.from_crs(CRS, 4326, always_xy=True).transform

    def project(geometry):
        return transform(geometry, forward, interleaved=False)

    def unproject(geometry):
        return transform(geometry, reverse, interleaved=False)

    legs = []
    labels = {'oviedo': 'Oviedo/Uviéu'}
    position = project(Point(-5.8436923, 43.3622707))
    stops = {'oviedo': tuple(unproject(position).coords[0])}
    for relation, key, label in MAIN_STAGES:
        projected = project(stages[relation])
        if key == 'salas' and projected.geom_type == 'MultiLineString':
            parts = sorted(projected.geoms, key=lambda part: part.distance(position))
            if len(parts) != 2:
                raise ValueError('The known Grau/Grado roundabout gap has changed')
            first = orient(parts[0], position)
            projected = join([first, orient(parts[1], Point(first.coords[-1]))], 12)
        line = orient(projected, position)
        legs.append(line)
        position = Point(line.coords[-1])
        stops[key] = tuple(unproject(position).coords[0])
        labels[key] = label
    primitive = join(legs, 1)

    french = ROOT/'regions/camino-frances/camino-route.geojson'
    provenance = json.loads(french.with_name('boundary-source.json').read_text())
    if digest(french) != provenance['routeSHA256']:
        raise ValueError('The accepted Camino Francés alignment has changed')
    french_route = project(shape(json.loads(french.read_text())['features'][0]['geometry']))
    shared = tails_at_junction(primitive, french_route, 15)
    route = join([primitive, shared], 15)
    variant = orient(project(stages[HOSPITALES]), Point(primitive.coords[0]))
    if any(primitive.distance(Point(variant.coords[index])) > 1 for index in (0, -1)):
        raise ValueError('Hospitales must meet the main route at both ends')
    stops.update(borres=(-6.5578442, 43.335111), berducedo=(-6.7672319, 43.2331048),
                 a_ponte_ferreira=(-7.8166689, 42.9467013),
                 hospitales=tuple(unproject(variant.interpolate(.38, normalized=True)).coords[0]),
                 santiago=(-8.5445, 42.8809))
    labels.update(borres='Borres', berducedo='Berducedo', a_ponte_ferreira='A Ponte Ferreira',
                  hospitales='Hospitales variant', santiago='Santiago de Compostela')
    if Point(route.coords[-1]).distance(project(Point(stops['santiago']))) > 30:
        raise ValueError('The route must finish at the cathedral in Santiago')
    for key, maximum in (('borres', 300), ('berducedo', 300), ('a_ponte_ferreira', 300)):
        if route.distance(project(Point(stops[key]))) > maximum:
            raise ValueError(f'The main route misses {labels[key]}')

    distances = {name: GEOD.geometry_length(unproject(line))/1000
                 for name, line in ((LABEL, route), ('Hospitales variant', variant))}
    if not 295 <= distances[LABEL] <= 335 or not 10 <= distances['Hospitales variant'] <= 17:
        raise ValueError(f'Unexpected route lengths: {distances}')
    corridor = route.buffer(10_000, quad_segs=16).union(variant.buffer(10_000, quad_segs=16))
    coverage = unproject(corridor)
    overlays = [(LABEL, unproject(route.simplify(5))),
                ('Hospitales variant', unproject(variant.simplify(5)))]
    if not coverage.is_valid or any(not coverage.covers(line) for _, line in overlays):
        raise ValueError('The 10 km footprint does not cover both walking alignments')
    out = ROOT/'regions'/REGION
    out.mkdir(parents=True, exist_ok=True)
    save_collection(out/'camino-route.geojson', [feature(name, line) for name, line in overlays])
    save_collection(out/'coverage.geojson', [feature('10 km Camino Primitivo route corridor', coverage)])
    save_collection(out/'coverage-mask.geojson',
                    [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
    save_collection(out/'park-boundary.geojson', [])
    write(out/'boundary-source.json', {
        'sources': [{**source, 'attribution': OSM_CREDIT},
                    {'path': str(french.relative_to(ROOT)), 'sha256': digest(french),
                     'attribution': FRENCH_CREDIT}],
        'routeRelations': [stage[0] for stage in MAIN_STAGES] + [HOSPITALES],
        'routeReference': REFERENCE,
        'changes': 'Joined and simplified OSM stages, including both Pola de Allande and Hospitales. '
                   'Removed the roundabout loop in Grau/Grado and bridged the remaining gap of under 12 m. '
                   'Joined the accepted Camino Francés at Melide for the shared approach to Santiago.',
        'bufferMetres': 10_000, 'bufferCRS': CRS,
        'routeLengthKilometres': round(distances[LABEL], 2),
        'alignmentLengthsKilometres': {name: round(km, 2) for name, km in distances.items()},
        'coverageSquareKilometres': round(corridor.area/1e6, 1),
        'coverageSHA256': digest(out/'coverage.geojson'), 'routeSHA256': digest(out/'camino-route.geojson'),
    })

    west, south, east, north = coverage.bounds
    terrain = [floor(west), floor(south), ceil(east), ceil(north)]
    xmin, ymin, xmax, ymax = corridor.bounds
    profile = json.loads((ROOT/'regions/camino-del-norte/region.json').read_text())
    profile.update(
        id=REGION, label=LABEL, name='OpenBareMap '+LABEL, appBundleName='Camino-Primitivo',
        coverage='Oviedo/Uviéu to Santiago de Compostela via Lugo and Melide, including the Pola de Allande '
                 'route and Hospitales variant, with 10 km of coverage on either side.',
        bounds=list(coverage.bounds), terrainBounds=terrain,
        coastContextBounds=[terrain[0]-1, terrain[1]-1, terrain[2]+1, terrain[3]+1],
        garminContextBounds=list(coverage.bounds), projectedCRS=CRS, gridCRS=CRS, gridName='ETRS89 / UTM 29N',
        gridExtent=[floor(xmin/10000)*10000, ceil(xmax/10000)*10000,
                    floor(ymin/10000)*10000, ceil(ymax/10000)*10000],
        sourceSlugs=['spain'], sourceCacheRegion='camino-del-norte', terrainCacheRegion='camino-del-norte',
        sourceBaseOverrides={'spain': 'https://download.geofabrik.de/europe/spain/'},
        terrainNotice=profile['terrainNotice'].replace('Camino del Norte', LABEL),
        garminFamilyId=FAMILY, garminTileStartId=FAMILY*10000+1, garminFilename='OpenBareMap-Camino-Primitivo.img',
        styleRevision='2.0.0-camino-primitivo-r1', routeOverlayLabel=LABEL,
        boundaryAttribution=OSM_CREDIT+' · '+FRENCH_CREDIT,
        inspectionNames=['Oviedo', 'Lugo', 'Santiago de Compostela'], permanentIce=True,
        destinations={'island': [*unproject(route.interpolate(.5, normalized=True)).coords[0], 8],
                      **{key: [*coords, 12] for key, coords in stops.items()}},
        destinationLabels={'island': LABEL, **labels}, overviewLandAnchors=stops, validationAnchors=stops)
    write(out/'region.json', profile)
    print(f'Validated {distances} and {corridor.area/1e6:,.1f} km² of coverage.')


if __name__ == '__main__':
    main()
