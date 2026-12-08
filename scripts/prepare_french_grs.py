#!/usr/bin/env python3
"""Prepare the GR34 map set and four standalone French GR trail maps."""

from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path

from pyproj import Transformer
from shapely import box, line_interpolate_point, line_merge, transform, union_all
from shapely.geometry import mapping

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import feature_collection, relation_geometries
from regions import FRENCH_GRS, GR34
from stage_mountain_editions import preview_url


SNAPSHOT = '2026-12-07'
BUFFER_METRES = 10_000
CACHE = 'french-gr-inputs'
FRANCE_BASE = 'https://download.geofabrik.de/europe/france/'
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
STAMP = SNAPSHOT.replace('-', '')[2:]


def source(slug):
    return ROOT / 'data/regions' / CACHE / f'{slug}-{STAMP}.osm.pbf'


SOURCE_PATHS = {
    slug: source(slug) for slug in (
        'auvergne', 'basse-normandie', 'bretagne', 'haute-normandie',
        'languedoc-roussillon', 'midi-pyrenees', 'pays-de-la-loire',
        'rhone-alpes',
    )
}

GR34_CHILDREN = (
    12981336, 12981542, 12981381, 12484378, 12979541, 12488053,
    12492650, 11859831, 12505848, 12933936, 12933911, 12505383,
    11859879, 11859830, 12981337, 12467866, 12545241, 12545240,
    12545239, 12471029, 17561386, 3637613, 12471030,
)
GR34_STAGES = (
    GR34_CHILDREN[0:3], GR34_CHILDREN[3:5], GR34_CHILDREN[5:7],
    GR34_CHILDREN[7:13], GR34_CHILDREN[13:15], GR34_CHILDREN[15:20],
    GR34_CHILDREN[20:23],
)
GR34_LABELS = (
    'GR34 1/7 Mont Saint-Michel–Erquy',
    'GR34 2/7 Erquy–Keriec',
    'GR34 3/7 Keriec–Portsall',
    'GR34 4/7 Portsall–Pointe du Raz',
    'GR34 5/7 Pointe du Raz–Le Magouëro',
    'GR34 6/7 Le Magouëro–Le Tour-du-Parc',
    'GR34 7/7 Le Tour-du-Parc–Saint-Nazaire',
)
GR34_BUNDLES = (
    'GR34-1-Mont-Saint-Michel-Erquy', 'GR34-2-Erquy-Keriec',
    'GR34-3-Keriec-Portsall', 'GR34-4-Portsall-Pointe-du-Raz',
    'GR34-5-Pointe-du-Raz-Le-Magouero',
    'GR34-6-Le-Magouero-Le-Tour-du-Parc',
    'GR34-7-Le-Tour-du-Parc-Saint-Nazaire',
)


def edition(label, bundle, family, sources, route, reference, coverage, roots):
    return {
        'label': label, 'bundle': bundle, 'family': family,
        'sources': sources, 'route': route, 'reference': reference,
        'coverage': coverage, 'roots': roots,
    }


EDITIONS = {
    slug: edition(
        label, bundle, 5162 + index,
        ('basse-normandie', 'bretagne', 'pays-de-la-loire'), 'GR34',
        'https://www.ffrandonnee.fr/randonner/sentiers/gr-34-le-sentier-des-douaniers',
        (f'The GR34 Sentier des Douaniers section shown on this map, with 10 km of '
         'offline topographic coverage on each side of the formal route.'),
        tuple((root, None) for root in GR34_STAGES[index]),
    )
    for index, (slug, label, bundle) in enumerate(zip(GR34, GR34_LABELS, GR34_BUNDLES))
}
EDITIONS.update({
    'gr70-stevenson': edition(
        'GR70 Stevenson', 'GR70-Stevenson', 5169,
        ('auvergne', 'rhone-alpes', 'languedoc-roussillon'), 'GR70',
        'https://www.ffrandonnee.fr/randonner/sentiers/gr-70-le-chemin-de-stevenson',
        ('The complete GR70 Chemin de Stevenson, with 10 km of offline topographic '
         'coverage on each side of the formal route.'), ((223039, {''}),)),
    'gr367-sentier-cathare': edition(
        'GR367 Sentier Cathare', 'GR367-Sentier-Cathare', 5170,
        ('languedoc-roussillon', 'midi-pyrenees'), 'GR367',
        'https://www.ffrandonnee.fr/s-informer/actualites/le-sentier-cathare-gr-367-en-itinerance',
        ('The complete GR367 Sentier Cathare and its formal alternative, with 10 km '
         'of offline topographic coverage on each side of the mapped routes.'),
        ((3394595, {'', 'alternative'}),)),
    'gr21-littoral-normandie': edition(
        'GR21 Littoral de la Normandie', 'GR21-Littoral-de-la-Normandie', 5171,
        ('haute-normandie',), 'GR21',
        'https://seine-maritime.ffrandonnee.fr/html/4651/gr-21-littoral-de-la-normandie',
        ('The complete GR21 Littoral de la Normandie, with 10 km of offline '
         'topographic coverage on each side of the formal route.'), ((14868379, {''}),)),
    'gr400-volcan-cantalien': edition(
        'GR400 Tour du Volcan Cantalien', 'GR400-Tour-du-Volcan-Cantalien', 5172,
        ('auvergne',), 'GR400',
        'https://www.ffrandonnee.fr/randonner/sentiers/gr-400-le-tour-du-volcan-cantalien',
        ('All five formal GR400 Tour du Volcan Cantalien loops, with 10 km of '
         'offline topographic coverage on each side of the mapped routes.'),
        ((3728295, {''}),)),
})


def prepare(slug, spec, geometry, relation_versions):
    crs = 'EPSG:32630' if slug in GR34 else 'EPSG:32631'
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

    used_paths = tuple(SOURCE_PATHS[item] for item in spec['sources'])
    sources = [{
        'url': FRANCE_BASE + path.name,
        'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
        'sha256': digest(path), 'attribution': OSM_ATTRIBUTION,
    } for path in used_paths]
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(), 'sources': sources,
        'routeRelations': relation_versions,
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope and status'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs, 'routeLengthsKilometres': {
            spec['route']: round(metric.length / 1000, 2)},
        'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('The route overlay expands pinned OpenStreetMap relations. '
                 'No straight route connectors are invented.'),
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
    if slug == 'gr367-sentier-cathare':
        stops.update({
            'start': ('Port-la-Nouvelle', 3.0473579, 43.0143336),
            'finish': ('Foix', 1.6404601, 42.9383077),
        })
    elif slug == 'gr400-volcan-cantalien':
        stops.update({
            'start': ('Northern loops', 2.6502631, 45.1655469),
            'finish': ('Southern loops', 2.6969252, 45.0008380),
        })
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'], 'family': spec['family'],
        'zone': 30 if slug in GR34 else 31, 'bounds': list(corridor.bounds),
        'date': SNAPSHOT, 'sources': list(spec['sources']), 'base': FRANCE_BASE,
        'overrides': {}, 'cache': CACHE, 'terrain_cache': CACHE,
        'language': 'fr',
        'glyphs': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzÀÂÇÉÈÊËÎÏÔÙÛÜŸŒàâçéèêëîïôùûüÿœ',
        'coverage': spec['coverage'], 'destinations': stops, 'inspection': [],
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    midpoint = points[1]
    profile.update({
        'country': 'France', 'clipSource': True, 'clipBasemap': True,
        'ignoreSourceHeaderBounds': True, 'routeCorridor': True,
        'routeBufferMetres': BUFFER_METRES, 'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route', 'routeOverlayLabel': spec['route'],
        'boundaryAttribution': OSM_ATTRIBUTION, 'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30', 'repairClippedCoastline': True,
        'requireSummitFeatures': slug not in {*GR34, 'gr21-littoral-normandie'},
        'overviewLandAnchors': {'route midpoint': [midpoint.x, midpoint.y]},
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


def main():
    if tuple(EDITIONS) != FRENCH_GRS:
        raise ValueError('French GR specifications and registry differ')
    paths = tuple(SOURCE_PATHS.values())
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError('Missing dated Geofabrik extracts: ' + ', '.join(missing))
    root_specs = tuple((root, roles) for spec in EDITIONS.values()
                       for root, roles in spec['roots'])
    routes = relation_geometries(paths, root_specs)
    for slug, spec in EDITIONS.items():
        geometry = line_merge(union_all([routes[root][0] for root, _roles in spec['roots']]))
        versions = {key: value for root, _roles in spec['roots']
                    for key, value in routes[root][1].items()}
        if slug in GR34:
            versions['7790332'] = 706
        prepare(slug, spec, geometry, versions)
    register()
    print('Prepared the seven-map GR34 set and four standalone French GR editions.')


if __name__ == '__main__':
    main()
