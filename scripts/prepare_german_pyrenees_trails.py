#!/usr/bin/env python3
"""Prepare eight German trails and one combined GR10/GR11 Pyrenees map."""

from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path

import osmium
from pyproj import Transformer
from shapely import box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import LineString, mapping

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from regions import GERMAN_PYRENEES_TRAILS
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-07'
BUFFER_METRES = 10_000
CACHE = 'german-pyrenees-trails-inputs'
GERMANY = ROOT / 'data/regions' / CACHE / 'germany-261207.osm.pbf'
SWITZERLAND = ROOT / 'data/regions' / CACHE / 'switzerland-261207.osm.pbf'
BELGIUM = ROOT / 'data/regions' / CACHE / 'belgium-261207.osm.pbf'
AUSTRIA = ROOT / 'data/regions' / CACHE / 'austria-261207.osm.pbf'
PYRENEES_SLUGS = ('midi-pyrenees', 'aquitaine', 'languedoc-roussillon',
                   'cataluna', 'aragon', 'navarra', 'pais-vasco', 'andorra')
PYRENEES_CURRENT = tuple(
    ROOT / 'data/regions' / CACHE / f'{slug}-261207.osm.pbf'
    for slug in PYRENEES_SLUGS
)
PYRENEES = (PYRENEES_CURRENT if all(path.is_file() for path in PYRENEES_CURRENT)
            else tuple(sorted((ROOT / 'data/regions/pyrenees').glob('*.clipped.osm.pbf'))))
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
GERMANY_BASE = 'https://download.geofabrik.de/europe/germany/'
FRANCE_BASE = 'https://download.geofabrik.de/europe/france/'
SPAIN_BASE = 'https://download.geofabrik.de/europe/spain/'


def german(label, family, sources, route, roots, reference, zone=32,
           country='Germany'):
    return {
        'label': label, 'bundle': label.replace(' & ', '-and-').replace(' ', '-'),
        'family': family, 'country': country, 'sources': sources,
        'route': route, 'roots': roots, 'reference': reference, 'zone': zone,
        'base': GERMANY_BASE,
        'overrides': {
            source: ('https://download.geofabrik.de/europe/'
                     if source in {'austria', 'belgium', 'switzerland'}
                     else GERMANY_BASE + source + '/')
            for source in sources
        },
        'language': 'de',
        'glyphs': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÄÖÜäöüß',
        'coverage': (f'The complete {route}, including its principal official alternatives, '
                     'with 10 km of offline topographic coverage on each side of the mapped route.'),
    }


EDITIONS = {
    'rheinsteig': german(
        'Rheinsteig', 5153, ('nordrhein-westfalen', 'rheinland-pfalz', 'hessen'),
        'Rheinsteig', ((2685, {'', 'alternative'}),),
        'https://www.rheinsteig.de/en/rheinsteig'),
    'moselsteig': german(
        'Moselsteig', 5154, ('saarland', 'rheinland-pfalz'), 'Moselsteig',
        ((3632589, {''}),),
        'https://www.wanderverband.de/wege/alle-wege/moselsteig-bb732a61b2'),
    'eifelsteig': german(
        'Eifelsteig', 5155, ('nordrhein-westfalen', 'rheinland-pfalz', 'belgium'), 'Eifelsteig',
        ((1176757, {''}),), 'https://www.nrw-tourismus.de/touren/eifelsteig',
        country='Germany & Belgium'),
    'goldsteig': german(
        'Goldsteig', 5156, ('bayern', 'austria'), 'Goldsteig',
        ((61186, {'', 'alternative'}),),
        'https://www.goldsteig-wandern.de/routen-etappen', zone=33,
        country='Germany & Austria'),
    'westweg': german(
        'Westweg', 5157, ('baden-wuerttemberg', 'switzerland'), 'Westweg',
        ((62900, {'part'}),), 'https://www.schwarzwaldverein.de/angebote/tourenportal/',
        country='Germany & Switzerland'),
    'malerweg': german(
        'Malerweg', 5158, ('sachsen',), 'Malerweg', ((114289, {''}),),
        'https://www.saechsische-schweiz.de/wanderungen/malerweg-alle-etappen-offizielle-version',
        zone=33),
    'harzer-hexenstieg': german(
        'Harzer Hexenstieg', 5159, ('niedersachsen', 'sachsen-anhalt'),
        'Harzer Hexenstieg', ((22603, {''}), (79219, {''})),
        'https://www.harzinfo.de/en/experiences/hiking/harzer-hexen-stieg/harzer-hexen-stieg-stages'),
    'rennsteig': german(
        'Rennsteig', 5160, ('thueringen', 'bayern'), 'Rennsteig',
        ((398874, {''}),), 'https://sonneberg-tourismus.de/portfolio-item/rennsteig/'),
    'gr10-gr11-pyrenees': {
        'label': 'GR10, GR11 & HRP Pyrenees', 'bundle': 'GR10-GR11-and-HRP-Pyrenees',
        'family': 5161, 'country': 'France, Spain & Andorra',
        'sources': ('midi-pyrenees', 'aquitaine', 'languedoc-roussillon',
                    'cataluna', 'aragon', 'navarra', 'pais-vasco', 'andorra'),
        'route': 'GR10, GR11 & HRP', 'roots': (), 'zone': 31, 'base': FRANCE_BASE,
        'version': '2.0.1',
        'overrides': {
            'cataluna': SPAIN_BASE, 'aragon': SPAIN_BASE, 'navarra': SPAIN_BASE,
            'pais-vasco': SPAIN_BASE, 'andorra': 'https://download.geofabrik.de/europe/',
        },
        'language': 'es',
        'glyphs': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÀÁÇÈÉÍÑÒÓÚÜàáçèéíñòóúü',
        'coverage': ('The complete mapped GR10, GR11 and principal Haute Randonnée '
                     'Pyrénéenne (HRP) crossings, shown as three labelled route lines '
                     'within a shared 10 km offline topographic corridor.'),
        'reference': 'https://www.hrp-topo.org/',
    },
}

GR10 = 7411272
HRP = 8386002
GR11_STAGES = (
    10603082, 10603081, 10603080, 10603079, 10603078, 10603077, 10603076,
    10603075, 10603074, 10603073, 10603164, 10603163, 10603162, 10603161,
    10603859, 10603858, 10603857, 10603856, 10603855, 10603860, 10605320,
    10605319, 10605318, 10605317, 10605316, 10605315, 10605314, 10605313,
    10605312, 10605311, 10605310, 10605309, 10605308, 10605307, 10605306,
    10605305, 10605304,
)


def relation_geometries(paths, root_specs):
    """Expand pinned relation roots, applying role filters only at each root."""
    relations, versions = {}, {}
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        for relation in osmium.FileProcessor(str(path), osmium.osm.RELATION):
            if relation.id not in relations or relation.version > versions[relation.id]:
                relations[relation.id] = tuple(
                    (member.type, member.ref, member.role) for member in relation.members)
                versions[relation.id] = relation.version
    members = {}
    for root, roles in root_specs:
        remaining, visited, ways = [(root, True)], set(), set()
        while remaining:
            identifier, is_root = remaining.pop()
            if identifier in visited:
                continue
            visited.add(identifier)
            if identifier not in relations:
                raise ValueError(f'Route relation {root} refers to missing relation {identifier}')
            for kind, reference, role in relations[identifier]:
                if is_root and roles is not None and role not in roles:
                    continue
                if kind == 'r':
                    remaining.append((reference, False))
                elif kind == 'w':
                    ways.add(reference)
        members[root] = (ways, visited)
    required_ways = set().union(*(row[0] for row in members.values()))
    ways = {}
    for path in paths:
        for way in osmium.FileProcessor(str(path), osmium.osm.WAY):
            if way.id in required_ways:
                ways[way.id] = tuple(node.ref for node in way.nodes)
    if missing := required_ways - set(ways):
        owners = {
            root: sorted(missing & way_ids)
            for root, (way_ids, _nested) in members.items()
            if missing & way_ids
        }
        raise ValueError(f'Route relation graph is missing ways: {owners}')
    required_nodes = {node for refs in ways.values() for node in refs}
    nodes = {}
    for path in paths:
        for node in osmium.FileProcessor(str(path), osmium.osm.NODE):
            if node.id in required_nodes:
                nodes[node.id] = (node.location.lon, node.location.lat)
    if missing := required_nodes - set(nodes):
        raise ValueError(f'Route relation graph is missing {len(missing)} node coordinates')
    lines = {identifier: LineString(nodes[node] for node in refs)
             for identifier, refs in ways.items() if len(refs) > 1}
    return {
        root: (line_merge(union_all([lines[identifier] for identifier in way_ids])),
               {str(identifier): versions[identifier] for identifier in sorted(nested)})
        for root, (way_ids, nested) in members.items()
    }


def feature_collection(features):
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {'name': name}, 'geometry': mapping(geometry)}
        for name, geometry in features
    ]}


def prepare(slug, spec, named_routes, relation_versions, source_paths):
    crs = spec.get('crs', f'EPSG:{32600 + spec["zone"]}')
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    # Five metres is far below the 10 km coverage buffer and the on-screen
    # line width. Simplifying before the union avoids pathological buffering
    # costs on long, heavily segmented super-routes such as the HRP.
    metric_routes = [(name, transform(route, project, interleaved=False).simplify(
        5, preserve_topology=True))
                     for name, route in named_routes]
    if any(route.is_empty for _name, route in metric_routes):
        raise ValueError(f'{slug}: empty route geometry')
    lengths = {name: route.length / 1000 for name, route in metric_routes}
    minimum_length = spec.get('minimumRouteLengthKilometres', 25)
    if any(length < minimum_length for length in lengths.values()):
        raise ValueError(f'{slug}: implausibly short route: {lengths}')
    metric_union = union_all([route for _name, route in metric_routes])
    corridor_metric = metric_union.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = [(name, transform(route.simplify(5, preserve_topology=True), unproject,
                                interleaved=False)) for name, route in metric_routes]
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson', feature_collection(display))
    write(directory / 'coverage.geojson', feature_collection((('10 km map coverage limit', corridor),)))
    write(directory / 'coverage-mask.geojson', feature_collection((
        ('Outside map coverage', box(-180, -85, 180, 85).difference(corridor)),)))
    write(directory / 'park-boundary.geojson', {'type': 'FeatureCollection', 'features': []})
    def source_url(path):
        if spec.get('routeSourceURL') and path.name == spec.get('routeSourceFilename'):
            return spec['routeSourceURL']
        known = {
            GERMANY: 'https://download.geofabrik.de/europe/germany-latest.osm.pbf',
            SWITZERLAND: 'https://download.geofabrik.de/europe/switzerland-latest.osm.pbf',
            BELGIUM: 'https://download.geofabrik.de/europe/belgium-latest.osm.pbf',
            AUSTRIA: 'https://download.geofabrik.de/europe/austria-latest.osm.pbf',
        }
        if path in known:
            return known[path]
        snapshot = spec.get('snapshot', SNAPSHOT)
        stamp = snapshot.replace('-', '')[2:]
        marker = f'-{stamp}.osm.pbf'
        if path.name.endswith(marker):
            source_slug = path.name[:-len(marker)]
            return spec['overrides'].get(source_slug, spec['base']) + path.name
        if path.suffix == '.osm' and path.stem.isdigit():
            return f'https://api.openstreetmap.org/api/0.6/relation/{path.stem}/full'
        return None

    sources = [{
        'url': source_url(path),
        'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
        'sha256': digest(path), 'attribution': OSM_ATTRIBUTION,
    } for path in source_paths]
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(), 'sources': sources,
        'routeRelations': relation_versions, 'reference': {
            'url': spec['reference'], 'purpose': 'Official route scope and status'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthsKilometres': {key: round(value, 2)
                                                    for key, value in lengths.items()},
        'routeLengthKilometres': round(sum(lengths.values()), 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': spec.get('routeSourceNote', (
            'The route overlay expands pinned OpenStreetMap relations. '
            'No straight route connectors are invented.')),
    })

    longest = max(metric_routes, key=lambda row: row[1].length)[1]
    if longest.geom_type == 'MultiLineString':
        longest = max(longest.geoms, key=lambda line: line.length)
    points = [transform(line_interpolate_point(longest, fraction, normalized=True), unproject,
                        interleaved=False) for fraction in (0, 0.5, 1)]
    stops = {
        key: (label, point.x, point.y)
        for key, label, point in zip(('start', 'middle', 'finish'),
                                     ('Route start', 'Route midpoint', 'Route finish'), points)
    }
    stops = spec.get('destinations', stops)
    if slug == 'gr10-gr11-pyrenees':
        # The three coast-to-coast routes share a corridor, so identify each
        # route at each coast instead of showing ambiguous generic markers.
        route_points = {}
        for name, route in metric_routes:
            geographic = transform(route, unproject, interleaved=False)
            coordinates = [
                coordinate
                for line in (geographic.geoms if geographic.geom_type == 'MultiLineString'
                             else (geographic,))
                for coordinate in line.coords
            ]
            route_points[name] = (min(coordinates, key=lambda point: point[0]),
                                  max(coordinates, key=lambda point: point[0]))
        stops = {
            'gr10-atlantic': ('GR10 Atlantic', *route_points['GR10'][0]),
            'gr10-mediterranean': ('GR10 Mediterranean', *route_points['GR10'][1]),
            'gr11-atlantic': ('GR11 Atlantic', *route_points['GR11'][0]),
            'gr11-mediterranean': ('GR11 Mediterranean', *route_points['GR11'][1]),
            'hrp-atlantic': ('HRP Atlantic', *route_points['HRP'][0]),
            'hrp-mediterranean': ('HRP Mediterranean', *route_points['HRP'][1]),
        }
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'], 'family': spec['family'],
        'zone': spec['zone'], 'bounds': list(corridor.bounds),
        'date': spec.get('snapshot', SNAPSHOT),
        'sources': list(spec['sources']), 'base': spec['base'],
        'overrides': spec['overrides'], 'cache': spec.get('cache', CACHE),
        'terrain_cache': spec.get('terrain_cache', spec.get('cache', CACHE)),
        'language': spec['language'], 'glyphs': spec['glyphs'],
        'coverage': spec['coverage'], 'destinations': stops,
        'inspection': spec.get('inspection', []),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    middle = points[1]
    profile.update({
        'country': spec['country'], 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES, 'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': spec['route'],
        'boundaryAttribution': OSM_ATTRIBUTION, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'overviewLandAnchors': {'route midpoint': [middle.x, middle.y]},
        'destinations': {**profile['destinations'], 'island': [middle.x, middle.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
        'optionalBasemapLayers': ['water_name', 'station', 'railway', 'ferry',
                                  'cycling_route', 'island_name', 'boundary',
                                  'hiking_route', 'natural_line'],
    })
    if version := spec.get('version'):
        profile.update({
            'mapVersion': version,
            'garminPackageRevision': f'{version}-r1',
            'styleRevision': f'{version}-{slug}-r1',
        })
    write(profile_path, profile)
    print(f'{spec["label"]}: ' + ', '.join(f'{name} {length:,.1f} km'
          for name, length in lengths.items()), flush=True)


def register():
    identities_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identities_path.read_text())
    for slug, spec in EDITIONS.items():
        family = spec['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileStartId': family * 10_000 + 1,
                    'tileEndId': family * 10_000 + 9_999}
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family} is already assigned')
        identities[slug] = identity
    write(identities_path, identities)
    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug, spec in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': spec['label'], 'url': preview_url(slug)}
    write(previews_path, list(previews.values()))


def main():
    if tuple(EDITIONS) != GERMAN_PYRENEES_TRAILS:
        raise ValueError('German/Pyrenees specifications and registry differ')
    german_specs = tuple((root, roles) for spec in tuple(EDITIONS.values())[:8]
                         for root, roles in spec['roots'])
    german = relation_geometries((GERMANY, SWITZERLAND, BELGIUM, AUSTRIA), german_specs)
    for slug, spec in tuple(EDITIONS.items())[:8]:
        routes = [german[root][0] for root, _roles in spec['roots']]
        geometry = line_merge(union_all(routes))
        versions = {key: value for root, _roles in spec['roots']
                    for key, value in german[root][1].items()}
        route_sources = {
            'eifelsteig': (GERMANY, BELGIUM),
            'goldsteig': (GERMANY, AUSTRIA),
            'westweg': (GERMANY, SWITZERLAND),
        }.get(slug, (GERMANY,))
        prepare(slug, spec, ((spec['route'], geometry),), versions, route_sources)

    pyrenees_specs = ((GR10, None), (HRP, {''}),
                      *((root, None) for root in GR11_STAGES))
    pyrenees = relation_geometries(PYRENEES, pyrenees_specs)
    gr11 = line_merge(union_all([pyrenees[root][0] for root in GR11_STAGES]))
    versions = {key: value for root, _roles in pyrenees_specs
                for key, value in pyrenees[root][1].items()}
    prepare('gr10-gr11-pyrenees', EDITIONS['gr10-gr11-pyrenees'],
            (('GR10', pyrenees[GR10][0]), ('GR11', gr11),
             ('HRP', pyrenees[HRP][0])), versions, PYRENEES)
    register()
    print('Prepared nine standalone trail editions with Garmin families 5153–5161.')


if __name__ == '__main__':
    main()
