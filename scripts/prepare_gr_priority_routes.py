#!/usr/bin/env python3
"""Prepare ten formal GR and GR-equivalent route-corridor maps."""

from datetime import datetime, timezone
import json
from math import ceil, floor

from pyproj import Transformer
from shapely import box, line_merge, transform, union_all

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import feature_collection, relation_geometries
from regions import GR_PRIORITY_ROUTES
from stage_mountain_editions import preview_url


BUFFER_METRES = 10_000
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'

EUROPE_BASE = 'https://download.geofabrik.de/europe/'
FRANCE_BASE = EUROPE_BASE + 'france/'
SPAIN_BASE = EUROPE_BASE + 'spain/'
ITALY_BASE = EUROPE_BASE + 'italy/'


def edition(label, bundle, family, route, country, zone, date, sources, cache,
            base, roots, reference, coverage, stops, *, overrides=None,
            group='Western Europe', require_summits=True):
    return {
        'label': label, 'bundle': bundle, 'family': family, 'route': route,
        'country': country, 'zone': zone, 'date': date, 'sources': sources,
        'cache': cache, 'base': base, 'roots': roots, 'reference': reference,
        'coverage': coverage, 'stops': stops, 'overrides': overrides or {},
        'group': group, 'requireSummitFeatures': require_summits,
    }


EDITIONS = {
    'gr54-oisans-ecrins': edition(
        'GR54 Tour de l’Oisans et des Écrins',
        'GR54-Tour-de-l-Oisans-et-des-Ecrins', 5184, 'GR54', 'France', 32,
        '2026-12-06', ('rhone-alpes', 'provence-alpes-cote-d-azur'),
        'pending-polyline-trails-inputs', FRANCE_BASE,
        ((2909096, {'', 'alternative'}),),
        'https://www.mongr.fr/trouver-prochaine-randonnee/itineraire/gr-54-tour-de-l-oisans-et-des-ecrins',
        ('The complete GR54 Tour de l’Oisans et des Écrins and its formal '
         'alternatives, with 10 km of offline topographic coverage on each '
         'side of the mapped routes.'),
        {
            'bourg-oisans': ('Bourg-d’Oisans', 6.0317, 45.0543),
            'la-grave': ('La Grave', 6.3067, 45.0454),
            'vallouise': ('Vallouise', 6.4892, 44.8450),
            'valgaudemar': ('La Chapelle-en-Valgaudemar', 6.1950, 44.8167),
        }, group='European Alps'),
    'gr58-tour-du-queyras': edition(
        'GR58 Tour du Queyras', 'GR58-Tour-du-Queyras', 5185, 'GR58',
        'France', 32, '2026-12-06', ('provence-alpes-cote-d-azur',),
        'pending-polyline-trails-inputs', FRANCE_BASE, ((9711201, {''}),),
        'https://www.mongr.fr/trouver-prochaine-randonnee/itineraire/gr-58-le-tour-du-queyras-a-pied',
        ('The complete GR58 Tour du Queyras circuit, with 10 km of offline '
         'topographic coverage on each side of the formal route.'),
        {
            'ceillac': ('Ceillac', 6.7766, 44.6682),
            'saint-veran': ('Saint-Véran', 6.8692, 44.7006),
            'abries': ('Abriès', 6.9272, 44.7954),
        }, group='European Alps'),
    'gr52-traversee-du-mercantour': edition(
        'GR52 Traversée du Mercantour', 'GR52-Traversee-du-Mercantour',
        5186, 'GR52', 'France', 32, '2026-12-06',
        ('provence-alpes-cote-d-azur', 'monaco', 'nord-ovest'),
        'pending-polyline-trails-inputs', FRANCE_BASE, ((3315112, {''}),),
        'https://www.mongr.fr/trouver-prochaine-randonnee/itineraire/gr-52-la-vallee-des-merveilles-dans-le-parc-national-du-mercantour',
        ('The complete formally mapped GR52 Traversée du Mercantour from '
         'Entraunes to Menton via the Vallée des Merveilles, with 10 km of '
         'offline topographic coverage on each side of the route.'),
        {
            'entraunes': ('Entraunes', 6.7422, 44.1874),
            'merveilles': ('Vallée des Merveilles', 7.4500, 44.0750),
            'menton': ('Menton', 7.5040, 43.7745),
        }, overrides={'monaco': EUROPE_BASE, 'nord-ovest': ITALY_BASE},
        group='European Alps'),
    'gr738-belledonne': edition(
        'GR738 Haute Traversée de Belledonne',
        'GR738-Haute-Traversee-de-Belledonne', 5187, 'GR738', 'France', 31,
        '2026-12-06', ('rhone-alpes',), 'pending-polyline-trails-inputs',
        FRANCE_BASE, ((11999802, {''}),),
        'https://www.mongr.fr/trouver-prochaine-randonnee/itineraire/gr-738-haute-traversee-de-belledonne',
        ('The complete eleven-stage GR738 Haute Traversée de Belledonne from '
         'Aiguebelle to Vizille, with 10 km of offline topographic coverage '
         'on each side of the formal route.'),
        {
            'aiguebelle': ('Aiguebelle', 6.3063, 45.5430),
            'allevard': ('Allevard', 6.0747, 45.3933),
            'vizille': ('Vizille', 5.7722, 45.0783),
        }, group='European Alps'),
    'gr30-lacs-auvergne': edition(
        'GR30 Tour des Volcans et Lacs d’Auvergne',
        'GR30-Tour-des-Volcans-et-Lacs-d-Auvergne', 5188, 'GR30',
        'France', 31, '2026-12-04', ('auvergne',), 'via-podiensis',
        FRANCE_BASE, ((10699408, {''}),),
        'https://www.mongr.fr/sinspirer/mon-gr-prefere-saison-4/gr-30-tour-des-lacs-d-auvergne',
        ('The complete GR30 Tour des Volcans et Lacs d’Auvergne circuit, with '
         '10 km of offline topographic coverage on each side of the route.'),
        {
            'bourboule': ('La Bourboule', 2.7390, 45.5882),
            'sancy': ('Puy de Sancy', 2.8144, 45.5285),
            'pavin': ('Lac Pavin', 2.8875, 45.4961),
        }),
    'gr15-sendero-prepirenaico': edition(
        'GR15 Sendero Prepirenaico', 'GR15-Sendero-Prepirenaico', 5189,
        'GR15', 'Spain', 31, '2026-12-07', ('aragon', 'cataluna'),
        'german-pyrenees-trails-inputs', SPAIN_BASE,
        ((2916867, {'', 'alternative'}),),
        'https://senderosturisticos.turismodearagon.com/senderos/gr15',
        ('The complete GR15 Sendero Prepirenaico and its formal variants from '
         'Pont de Suert to the Navarre boundary, with 10 km of offline '
         'topographic coverage on each side of the mapped routes.'),
        {
            'pont-suert': ('Pont de Suert', 0.7411, 42.4070),
            'broto': ('Broto', -0.1239, 42.6045),
            'anso': ('Ansó', -0.9053, 42.7570),
        }),
    'gr107-cami-dels-bons-homes': edition(
        'GR107 Camí dels Bons Homes', 'GR107-Cami-dels-Bons-Homes', 5190,
        'GR107', 'Spain & France', 31, '2026-12-07',
        ('cataluna', 'midi-pyrenees', 'languedoc-roussillon'),
        'german-pyrenees-trails-inputs', SPAIN_BASE, ((1181120, {''}),),
        'https://www.camidelsbonshomes.com/en/',
        ('The complete cross-border GR107 Camí dels Bons Homes from the '
         'Santuari de Queralt to Foix, with 10 km of offline topographic '
         'coverage on each side of the formal route.'),
        {
            'queralt': ('Santuari de Queralt', 1.8271, 42.1057),
            'bellver': ('Bellver de Cerdanya', 1.7744, 42.3708),
            'foix': ('Foix', 1.6051, 42.9653),
        }, overrides={
            'midi-pyrenees': FRANCE_BASE,
            'languedoc-roussillon': FRANCE_BASE,
        }),
    'gr13-via-algarviana': edition(
        'GR13 Via Algarviana', 'GR13-Via-Algarviana', 5191, 'GR13',
        'Portugal', 29, '2026-12-04', ('portugal',), 'fatima-ways',
        EUROPE_BASE, ((2438730, {''}),),
        'https://almargem.org/site/index.php?Itemid=15&id=14&option=com_content&view=article',
        ('The complete GR13 Via Algarviana from Alcoutim to Cabo de São '
         'Vicente, with 10 km of offline topographic coverage on each side '
         'of the formal route.'),
        {
            'alcoutim': ('Alcoutim', -7.4708, 37.4713),
            'monchique': ('Monchique', -8.5553, 37.3178),
            'cabo-vicente': ('Cabo de São Vicente', -8.9941, 37.0238),
        }, require_summits=False),
    'gr50-peneda-geres': edition(
        'GR50 Peneda-Gerês', 'GR50-Peneda-Geres', 5192, 'GR50',
        'Portugal', 29, '2026-12-04', ('portugal',), 'fatima-ways',
        EUROPE_BASE, ((11168716, {''}),),
        'https://www.walkingpenedageres.pt/pt/grande-rota/',
        ('The complete GR50 Peneda-Gerês from Ameijoeira to Tourém, with 10 '
         'km of offline topographic coverage on each side of the formal route.'),
        {
            'ameijoeira': ('Ameijoeira', -8.1833, 42.0442),
            'geres': ('Gerês', -8.1667, 41.7285),
            'tourem': ('Tourém', -7.8975, 41.9200),
        }),
    'grp-volta-andorra': edition(
        'GRP Volta a Andorra', 'GRP-Volta-a-Andorra', 5193,
        'GRP', 'Andorra', 31, '2026-12-07', ('andorra',),
        'german-pyrenees-trails-inputs', EUROPE_BASE, ((5511920, {''}),),
        'https://fam.ad/senders/',
        ('The complete GRP Volta a Andorra circuit, with 10 km of offline '
         'topographic coverage on each side of the formal route.'),
        {
            'aixovall': ('Aixovall', 1.4824, 42.4764),
            'comapedrosa': ('Comapedrosa', 1.4428, 42.5914),
            'juclar': ('Estanys de Juclà', 1.7160, 42.6110),
        }),
}


def source_paths(spec):
    stamp = spec['date'].replace('-', '')[2:]
    return tuple(
        ROOT / 'data/regions' / spec['cache'] / f'{slug}-{stamp}.osm.pbf'
        for slug in spec['sources']
    )


def source_url(spec, slug, path):
    return spec['overrides'].get(slug, spec['base']) + path.name


def prepare(slug, spec, geometry, relation_versions):
    crs = f'EPSG:326{spec["zone"]}'
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False)
    if metric.is_empty or metric.length < 50_000:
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

    sources = []
    for source_slug, path in zip(spec['sources'], source_paths(spec)):
        sources.append({
            'url': source_url(spec, source_slug, path),
            'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
            'sha256': digest(path), 'attribution': OSM_ATTRIBUTION,
        })
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'sources': sources, 'routeRelations': relation_versions,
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

    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'],
        'family': spec['family'], 'zone': spec['zone'],
        'bounds': list(corridor.bounds), 'date': spec['date'],
        'sources': list(spec['sources']), 'base': spec['base'],
        'overrides': spec['overrides'], 'cache': spec['cache'],
        'terrain_cache': spec['cache'],
        'language': ('fr' if spec['country'] == 'France' else
                     'pt' if spec['country'] == 'Portugal' else 'es'),
        'glyphs': ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                   'ÀÂÇÉÈÊËÎÏÔÙÛÜŸŒàâçéèêëîïôùûüÿœ'
                   'ÁÍÑÓãõÃÕ·’'),
        'coverage': spec['coverage'], 'destinations': spec['stops'],
        'inspection': [],
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    # Use a point on the route rather than the bounding geometry's centroid.
    # A long, concave route can have its centroid across a national border,
    # which makes the otherwise harmless overview anchor fail source checks.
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
    if tuple(EDITIONS) != GR_PRIORITY_ROUTES:
        raise ValueError('Priority GR specifications and registry differ')
    missing = [
        str(path) for spec in EDITIONS.values()
        for path in source_paths(spec) if not path.is_file()
    ]
    if missing:
        raise FileNotFoundError('Missing pinned extracts: ' + ', '.join(missing))
    for slug, spec in EDITIONS.items():
        routes = relation_geometries(
            source_paths(spec), tuple(spec['roots']))
        geometry = line_merge(union_all([
            routes[root][0] for root, _roles in spec['roots']]))
        versions = {
            key: value for root, _roles in spec['roots']
            for key, value in routes[root][1].items()
        }
        prepare(slug, spec, geometry, versions)
    register()
    print('Prepared ten formal GR and GR-equivalent route editions.')


if __name__ == '__main__':
    main()
