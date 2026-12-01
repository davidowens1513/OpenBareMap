#!/usr/bin/env python3
"""Lock the Archita–Micăsasa corridor against the operator’s reference track."""

import argparse
import hashlib
import json
from math import ceil, floor
from pathlib import Path
from xml.etree import ElementTree

import osmium
from pyproj import Transformer
from shapely import Point, transform
from shapely.geometry import LineString, box

from acquire_balkans_eastern_europe import GEOFABRIK, SOURCE_CACHE
from openbaremap import ROOT, digest, write
from prepare_trekking_corridors import collection, feature, part_lines, relation_geometry
from prepare_western_europe_walking import connected
from regions import region_path


REGION = 'via-transilvanica-terra-saxonum'
RELATION = 12168502
SOURCE_NAME = 'romania-261129.osm.pbf'
REFERENCE = 'https://www.viatransilvanica.com/en/regions/terra-saxonum'
TRACK_URL = 'https://www.viatransilvanica.com/modules/viatransilvanica/uploads/files/regions/4/gpx/4_Terra_Saxonum_19-08-2026.gpx'
CONNECTOR_WAYS = (1550273175, 1475389650, 896558836)
CONNECTOR_NODES = (
    13881648334, 13535260737, 13535260708, 1312010685, 6797743419,
    6797743420, 2552352119, 2552352467, 2552351865,
)
STAGES = ('archita', 'saschiz', 'sighisoara', 'malancrav', 'biertan', 'nemsa', 'medias',
          'bazna', 'axente-sever', 'micasasa')
CREDIT = 'OpenStreetMap contributors, ODbL'


def biertan_connector(source):
    permitted_segments = set()
    for way in osmium.FileProcessor(str(source), osmium.osm.WAY).with_filter(osmium.filter.IdFilter(CONNECTOR_WAYS)):
        if not way.tags.get('highway') or way.tags.get('foot') == 'no' or way.tags.get('access') in ('no', 'private'):
            raise ValueError(f'Biertan connector access or geometry changed for way {way.id}')
        refs = [node.ref for node in way.nodes]
        permitted_segments.update(frozenset(pair) for pair in zip(refs, refs[1:]))
    if any(frozenset(pair) not in permitted_segments for pair in zip(CONNECTOR_NODES, CONNECTOR_NODES[1:])):
        raise ValueError('Biertan connector is no longer continuous')
    coordinates = {node.id: (node.lon, node.lat)
                   for node in osmium.FileProcessor(str(source), osmium.osm.NODE)
                   .with_filter(osmium.filter.IdFilter(CONNECTOR_NODES))}
    return LineString([coordinates[ident] for ident in CONNECTOR_NODES])


def prepare(reference_path):
    source = ROOT / 'data/regions' / SOURCE_CACHE / SOURCE_NAME
    with source.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'md5').hexdigest()
    if actual != source.with_name(SOURCE_NAME + '.md5').read_text().split()[0]:
        raise ValueError('The Romania source does not match Geofabrik’s MD5')
    profile_path = region_path(REGION, 'region.json')
    profile = json.loads(profile_path.read_text())
    crs = profile['projectedCRS']
    forward = Transformer.from_crs(4326, crs, always_xy=True).transform
    reverse = Transformer.from_crs(crs, 4326, always_xy=True).transform

    def project(geometry):
        return transform(geometry, forward, interleaved=False)

    def unproject(geometry):
        return transform(geometry, reverse, interleaved=False)

    osm_route, versions = relation_geometry(str(source), [RELATION])[RELATION]
    connector = project(biertan_connector(source))
    route = connected([*part_lines(project(osm_route)), connector])
    points = ElementTree.parse(reference_path).findall('.//{*}trkpt')
    reference = project(LineString([(float(point.attrib['lon']), float(point.attrib['lat'])) for point in points]))
    official_gap = reference.difference(route.buffer(100)).length
    if not 185_000 <= route.length <= 215_000 or official_gap > 100:
        raise ValueError(f'Unexpected Terra Saxonum route alignment or length, {official_gap:.0f} m outside comparison buffer')
    for stage in STAGES:
        point = project(Point(profile['validationAnchors'][stage]))
        if point.distance(reference) > 800 or point.distance(route) > 800:
            raise ValueError(f'Terra Saxonum misses {stage}')
    if any(Point(coordinate).distance(route) > 100 for coordinate in (reference.coords[0], reference.coords[-1])):
        raise ValueError('The route misses an operator endpoint')

    corridor = route.buffer(10_000, quad_segs=16)
    footprint = unproject(corridor)
    overlay = unproject(route.simplify(5, preserve_topology=True))
    if not corridor.covers(reference) or not footprint.covers(overlay) or not footprint.is_valid:
        raise ValueError('The map footprint does not cover both checked alignments')
    out = profile_path.parent
    route_path = out / 'terra-saxonum-route.geojson'
    coverage = out / 'coverage.geojson'
    write(route_path, collection([feature('Via Transilvanica – Terra Saxonum', overlay)]))
    write(coverage, collection([feature('10 km route corridor', footprint)]))
    write(out / 'coverage-mask.geojson',
          collection([feature('Outside map coverage', box(-180, -85, 180, 85).difference(footprint))]))
    write(out / 'park-boundary.geojson', collection([]))
    write(out / 'boundary-source.json', {
        'sources': [{'url': f'{GEOFABRIK}romania/{SOURCE_NAME}', 'sha256': digest(source), 'attribution': CREDIT}],
        'routeRelations': versions, 'connectorWayIds': list(CONNECTOR_WAYS),
        'routeReference': REFERENCE,
        'comparison': {'url': TRACK_URL, 'sha256': digest(reference_path),
                       'unmatchedReferenceMetresAt100Metres': round(official_gap, 2),
                       'purpose': 'Alignment comparison only'},
        'changes': 'Joined the mapped Biertan connection with existing OpenStreetMap ways. Simplified the displayed route by 5 metres.',
        'bufferCRS': crs, 'bufferMetres': 10_000,
        'routeLengthKilometres': round(route.length / 1000, 2),
        'coverageSquareKilometres': round(corridor.area / 1e6, 1),
        'coverageSHA256': digest(coverage), 'routeSHA256': digest(route_path),
    })
    west, south, east, north = footprint.bounds
    tw, ts, te, tn = floor(west), floor(south), ceil(east), ceil(north)
    xmin, ymin, xmax, ymax = corridor.bounds
    profile.update(
        bounds=[west, south, east, north], garminContextBounds=[west, south, east, north],
        terrainBounds=[tw, ts, te, tn], coastContextBounds=[tw-1, ts-1, te+1, tn+1],
        gridExtent=[floor(xmin/10000)*10000, ceil(xmax/10000)*10000,
                    floor(ymin/10000)*10000, ceil(ymax/10000)*10000],
        routeCorridor=True, routeOverlayId='terra-saxonum-route', routeOverlayLabel='Via Transilvanica',
        coverageBoundary=True, coverageBoundaryLabel='10 km map coverage limit', boundaryAttribution=CREDIT,
    )
    write(profile_path, profile)
    print(f'Terra Saxonum: {route.length/1000:.1f} km of connected OSM alignment checked against the operator track.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    prepare(parser.parse_args().reference)
