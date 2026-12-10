#!/usr/bin/env python3
"""Prepare the next European formal-route batch as 42 route-corridor maps."""

from collections import OrderedDict
from datetime import datetime, timezone
import json
from math import ceil, floor
from pathlib import Path

from pyproj import Transformer
from shapely import Point, box, line_interpolate_point, transform, union_all
from shapely.geometry import LineString, mapping
from shapely.ops import nearest_points

from openbaremap import ROOT, digest, write
from prepare_eight_map_release import prepare as prepare_profile
from prepare_german_pyrenees_trails import relation_geometries
from prepare_oceania_trails import split_route_axis
from regions import (GR4, GR6, GR7_FRANCE, GR9, GR99, MAIN_BESKID_TRAIL,
                     NEXT_EUROPEAN_ROUTES, NEXT_EUROPEAN_SUMMIT_REQUIRED,
                     PIETERPAD,
                     SLOVENIAN_MOUNTAIN_TRAIL)
from stage_mountain_editions import preview_url


BUFFER_METRES = 10_000
OSM_ATTRIBUTION = 'OpenStreetMap contributors, ODbL'
SNAPSHOT = '2026-12-10'
GEOFABRIK_SNAPSHOT = '2026-12-09'
ROUTE_SOURCES = ROOT / 'work/next-european-routes/route-sources'
EUROPE = 'https://download.geofabrik.de/europe/'
FRANCE = EUROPE + 'france/'
GERMANY = EUROPE + 'germany/'
UK = EUROPE + 'united-kingdom/'
GLYPHS = (
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    'ÀÂÄÆÇÉÈÊËÎÏÔÖŒÙÛÜŸàâäæçéèêëîïôöœùûüÿ'
    'ÁĆČĐÉĘÍŁŃÓŘŚŠÚÝŹŻŽáćčđéęíłńóřśšúýźżž’'
)


SOURCE_PROFILES = {
    'france': {
        'date': GEOFABRIK_SNAPSHOT, 'sources': (), 'base': FRANCE,
        'cache': 'next-european-routes-inputs', 'language': 'fr',
    },
    'france_andorra': {
        'date': GEOFABRIK_SNAPSHOT, 'sources': (), 'base': FRANCE,
        'overrides': {'andorra': EUROPE},
        'cache': 'next-european-routes-inputs', 'language': 'fr',
    },
    'spain': {
        'date': '2026-11-22', 'sources': ('spain',), 'base': EUROPE,
        'cache': 'camino-frances', 'language': 'es',
    },
    'netherlands': {
        'date': GEOFABRIK_SNAPSHOT, 'sources': ('netherlands',), 'base': EUROPE,
        'cache': 'next-european-routes-inputs', 'language': 'nl',
    },
    'poland': {
        'date': GEOFABRIK_SNAPSHOT, 'sources': ('poland',), 'base': EUROPE,
        'cache': 'next-european-routes-inputs', 'language': 'pl',
    },
    'slovenia': {
        'date': '2026-12-06', 'sources': ('slovenia',), 'base': EUROPE,
        'cache': 'pending-polyline-trails-inputs', 'language': 'sl',
    },
    'lechweg': {
        'date': '2026-12-07', 'sources': ('austria', 'bayern'),
        'base': EUROPE, 'overrides': {'bayern': GERMANY},
        'cache': 'german-pyrenees-trails-inputs', 'language': 'de',
    },
    'england': {
        'date': '2026-12-05', 'sources': ('england',), 'base': UK,
        'cache': 'uk-ireland-national-parks-inputs', 'language': 'en',
    },
    'ireland': {
        'date': '2026-12-05',
        'sources': ('ireland-and-northern-ireland',), 'base': EUROPE,
        'cache': 'uk-ireland-national-parks-inputs', 'language': 'en',
    },
}

FRANCE_SOURCES = {
    'gr53-vosges-du-nord': ('lorraine', 'alsace'),
    'gr68-tour-du-mont-lozere': ('rhone-alpes', 'languedoc-roussillon'),
    'gr91-traversee-du-vercors': (
        'rhone-alpes', 'provence-alpes-cote-d-azur'),
    'gr4-1-royan-abjat-sur-bandiat': (
        'poitou-charentes', 'limousin', 'aquitaine'),
    'gr4-2-abjat-sur-bandiat-pontaumur': (
        'poitou-charentes', 'auvergne', 'limousin', 'aquitaine'),
    'gr4-3-pontaumur-saint-alban-en-montagne': (
        'rhone-alpes', 'auvergne', 'languedoc-roussillon'),
    'gr4-4-saint-alban-en-montagne-carpentras': (
        'rhone-alpes', 'provence-alpes-cote-d-azur', 'auvergne',
        'languedoc-roussillon'),
    'gr4-5-carpentras-grasse': (
        'rhone-alpes', 'provence-alpes-cote-d-azur'),
    'gr6-1-arcachon-esclottes': ('aquitaine',),
    'gr6-2-esclottes-souillac': ('midi-pyrenees', 'aquitaine'),
    'gr6-3-souillac-espalion': ('midi-pyrenees', 'auvergne', 'aquitaine'),
    'gr6-4-espalion-cardet': (
        'midi-pyrenees', 'auvergne', 'languedoc-roussillon'),
    'gr6-5-cardet-saint-saturnin-les-apt': (
        'provence-alpes-cote-d-azur', 'languedoc-roussillon'),
    'gr6-6-saint-saturnin-les-apt-saint-paul-sur-ubaye': (
        'rhone-alpes', 'provence-alpes-cote-d-azur'),
    'gr7-france-1-ballon-alsace-reulle-vergy': (
        'franche-comte', 'bourgogne', 'champagne-ardenne', 'lorraine', 'alsace'),
    'gr7-france-2-reulle-vergy-villecheneve': ('rhone-alpes', 'bourgogne'),
    'gr7-france-3-villecheneve-mende': (
        'rhone-alpes', 'auvergne', 'languedoc-roussillon'),
    'gr7-france-4-mende-courniou': ('midi-pyrenees', 'languedoc-roussillon'),
    'gr7-france-5-courniou-andorra-la-vella': (
        'midi-pyrenees', 'languedoc-roussillon', 'andorra'),
    'gr9-1-saint-amour-loisieux': ('franche-comte', 'rhone-alpes', 'bourgogne'),
    'gr9-2-loisieux-saillans': ('rhone-alpes',),
    'gr9-3-saillans-apt': ('rhone-alpes', 'provence-alpes-cote-d-azur'),
    'gr9-4-apt-port-grimaud': ('provence-alpes-cote-d-azur',),
}


def route(title, source_name, root, country, group, source_profile, reference,
          points, members, *, roles=None, coverage_title=None):
    return {
        'title': title, 'sourceName': source_name, 'root': root,
        'country': country, 'group': group, 'sourceProfile': source_profile,
        'reference': reference, 'points': points, 'members': members,
        'roles': roles, 'coverageTitle': coverage_title or title,
    }


ROUTES = OrderedDict((item['sourceName'], item) for item in (
    route('GR53 Vosges du Nord', 'gr53', 2603124, 'France', 'Western Europe',
          'france', 'https://www.ffrandonnee.fr/s-informer/actualites/la-traversee-des-vosges-du-nord-le-gr-53',
          (('Wissembourg', 7.946, 49.037), ('Donon', 7.164, 48.512)),
          ('gr53-vosges-du-nord',), roles={''}),
    route('GR68 Tour du Mont Lozère', 'gr68', 5869504, 'France',
          'Western Europe', 'france',
          'https://www.ffrandonnee.fr/randonner/sentiers/gr-68-le-tour-du-mont-lozere',
          (('Villefort', 3.927, 44.440), ('Villefort', 3.927, 44.440)),
          ('gr68-tour-du-mont-lozere',)),
    route('GR91 Traversée du Vercors', 'gr91', 9920921, 'France',
          'European Alps', 'france',
          'https://isere.ffrandonnee.fr/html/4415/le-gr-91-la-traversee-du-vercors',
          (('Saint-Nizier-du-Moucherotte', 5.630, 45.171),
           ('Châtillon-en-Diois', 5.485, 44.695)),
          ('gr91-traversee-du-vercors',)),
    route('Lechweg', 'lechweg', 4728034, 'Austria & Germany',
          'European Alps', 'lechweg',
          'https://www.lechweg.com/en/',
          (('Formarinsee', 10.011, 47.169), ('Füssen', 10.701, 47.569)),
          ('lechweg',)),
    route('Beara Way', 'beara-way', 2989585, 'Ireland',
          'Ireland & British Isles', 'ireland',
          'https://www.sportireland.ie/outdoors/walking/trails/beara-way',
          (('Glengarriff', -9.552, 51.751), ('Kenmare', -9.584, 51.880)),
          ('beara-way',)),
    route('Cotswold Way', 'cotswold-way', 65239, 'England',
          'Ireland & British Isles', 'england',
          'https://www.nationaltrail.co.uk/en_GB/trails/cotswold-way/',
          (('Chipping Campden', -1.776, 52.051), ('Bath', -2.359, 51.381)),
          ('cotswold-way',)),
    route('Cleveland Way', 'cleveland-way', 4087652, 'England',
          'Ireland & British Isles', 'england',
          'https://www.nationaltrail.co.uk/en_GB/trails/cleveland-way/',
          (('Helmsley', -1.059, 54.246), ('Filey', -0.288, 54.210)),
          ('cleveland-way',)),
    route('Thames Path', 'thames-path', 20469, 'England',
          'Ireland & British Isles', 'england',
          'https://www.nationaltrail.co.uk/en_GB/trails/thames-path/',
          (('Thames Head', -2.030, 51.694), ('Woolwich', 0.063, 51.493)),
          ('thames-path',)),
    route('The Ridgeway', 'ridgeway', 8879, 'England',
          'Ireland & British Isles', 'england',
          'https://www.nationaltrail.co.uk/en_GB/trails/the-ridgeway/',
          (('Overton Hill', -1.850, 51.410), ('Ivinghoe Beacon', -0.607, 51.843)),
          ('ridgeway',)),
    route('South Downs Way', 'south-downs-way', 77976, 'England',
          'Ireland & British Isles', 'england',
          'https://www.nationaltrail.co.uk/en_GB/trails/south-downs-way/',
          (('Winchester', -1.316, 51.063), ('Eastbourne', 0.291, 50.762)),
          ('south-downs-way',)),
    route('Pieterpad', 'pieterpad', 7973533, 'Netherlands', 'Western Europe',
          'netherlands', 'https://pieterpad.nl/',
          (('Pieterburen', 6.255, 53.400), ('Vorden', 6.309, 52.105),
           ('Sint Pietersberg', 5.692, 50.818)), PIETERPAD),
    route('Slovenian Mountain Trail', 'slovenian-mountain-trail', 6443086,
          'Slovenia', 'European Alps', 'slovenia',
          'https://www.slovenia.info/en/stories/slovenian-mountain-trail',
          (('Maribor', 15.646, 46.559), ('Ljubno', 14.810456, 46.417812),
           ('Kranjska Gora', 13.848865, 46.389590),
           ('Debeli Rtič', 13.704, 45.590)), SLOVENIAN_MOUNTAIN_TRAIL),
    route('Main Beskid Trail', 'main-beskid-trail', 545421, 'Poland',
          'Eastern Europe', 'poland', 'https://cotg.pttk.pl/odznaki/gsb/',
          (('Ustroń', 18.812, 49.719), ('Łopuszna', 20.121594, 49.545094),
           ('Krempna', 21.496108, 49.532399), ('Wołosate', 22.680, 49.066)),
          MAIN_BESKID_TRAIL),
    route('GR99 Camino Natural del Ebro', 'gr99', 1439946, 'Spain',
          'Western Europe', 'spain',
          'https://www.mapa.gob.es/es/desarrollo-rural/temas/caminos-naturales/caminos-naturales/sector-noreste/ebro/default.aspx',
          (('Fontibre', -4.147, 43.019), ('Briones', -2.789530, 42.550696),
           ('Ribaforada', -1.508752, 42.006509),
           ('Sástago', -0.357156, 41.322162), ('Riumar', 0.838, 40.727)), GR99),
    route('GR4', 'gr4', 7457566, 'France', 'Western Europe', 'france',
          'https://www.ffrandonnee.fr/randonner/sentiers/gr-4-de-la-mediterranee-a-l-ocean',
          (('Royan', -1.030, 45.629), ('Abjat-sur-Bandiat', 0.734700, 45.576218),
           ('Pontaumur', 2.678245, 45.870360),
           ('Saint-Alban-en-Montagne', 3.904883, 44.711912),
           ('Carpentras', 5.374153, 44.097302), ('Grasse', 6.925, 43.659)), GR4),
    route('GR6', 'gr6', 9870817, 'France', 'Western Europe', 'france',
          'https://www.ffrandonnee.fr/randonner/sentiers/gr-6-des-alpes-a-la-nouvelle-aquitaine',
          (('Arcachon', -1.168, 44.658), ('Esclottes', 0.150721, 44.730021),
           ('Souillac', 1.476142, 44.893256), ('Espalion', 2.789325, 44.503997),
           ('Cardet', 4.080580, 44.026472),
           ('Saint-Saturnin-lès-Apt', 5.382397, 43.932881),
           ('Saint-Paul-sur-Ubaye', 6.751, 44.515)), GR6),
    route('GR7 France', 'gr7', 2748977, 'France & Andorra', 'Western Europe', 'france_andorra',
          'https://www.ffrandonnee.fr/',
          (("Ballon d’Alsace", 6.845, 47.822), ('Reulle-Vergy', 4.894654, 47.184323),
           ('Villechenève', 4.401303, 45.825805), ('Mende', 3.740973, 44.561439),
           ('Courniou', 2.674264, 43.510061), ('Andorra la Vella', 1.522, 42.507)),
          GR7_FRANCE),
    route('GR9', 'gr9', 10670467, 'France', 'Western Europe', 'france',
          'https://www.ffrandonnee.fr/randonner/sentiers/gr-9-du-jura-au-var',
          (('Saint-Amour', 5.342, 46.436), ('Loisieux', 5.709022, 45.657407),
           ('Saillans', 5.195173, 44.696662), ('Apt', 5.400365, 43.882370),
           ('Port Grimaud', 6.579, 43.273)), GR9),
))


def slug_bundle(slug):
    return '-'.join(part.capitalize() for part in slug.split('-'))


EDITIONS = OrderedDict()
family = 5234
for route_spec in ROUTES.values():
    members = route_spec['members']
    points = route_spec['points']
    for index, slug in enumerate(members):
        if len(members) == 1:
            label = route_spec['title']
        else:
            label = (f'{route_spec["title"]} {index + 1}/{len(members)} '
                     f'{points[index][0]}–{points[index + 1][0]}')
        EDITIONS[slug] = {
            **route_spec, 'slug': slug, 'label': label,
            'family': family, 'index': index,
            'bundle': slug_bundle(slug),
            'sourceSlugs': FRANCE_SOURCES.get(
                slug, SOURCE_PROFILES[route_spec['sourceProfile']]['sources']),
        }
        family += 1


def feature_collection(name, geometry):
    return {'type': 'FeatureCollection', 'features': [{
        'type': 'Feature', 'properties': {'name': name},
        'geometry': mapping(geometry),
    }]}


def metric_crs(geometry):
    longitude = geometry.centroid.x
    zone = max(1, min(60, int((longitude + 180) // 6) + 1))
    return zone, f'EPSG:{32600 + zone}'


def snapped_point(geometry, lon, lat, crs):
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False)
    candidate = Point(*Transformer.from_crs(4326, crs, always_xy=True).transform(lon, lat))
    snapped = nearest_points(metric, candidate)[0]
    return transform(snapped, unproject, interleaved=False)


def route_middle(geometry):
    parts = geometry.geoms if geometry.geom_type == 'MultiLineString' else [geometry]
    longest = max(parts, key=lambda item: item.length)
    return line_interpolate_point(longest, 0.5, normalized=True)


def prepare(slug, spec, geometry, relation_versions):
    if geometry.is_empty:
        raise ValueError(f'{slug}: empty route geometry')
    zone, crs = metric_crs(geometry)
    project = Transformer.from_crs(4326, crs, always_xy=True).transform
    unproject = Transformer.from_crs(crs, 4326, always_xy=True).transform
    metric = transform(geometry, project, interleaved=False).simplify(
        5, preserve_topology=True)
    if metric.length < 25_000:
        raise ValueError(f'{slug}: implausibly short route geometry')
    corridor_metric = metric.buffer(BUFFER_METRES, quad_segs=16)
    corridor = transform(corridor_metric, unproject, interleaved=False)
    display = transform(metric, unproject, interleaved=False)
    directory = ROOT / 'regions' / slug
    directory.mkdir(parents=True, exist_ok=True)
    write(directory / 'trail-route.geojson',
          feature_collection(spec['title'], display))
    write(directory / 'coverage.geojson',
          feature_collection('10 km map coverage limit', corridor))
    write(directory / 'coverage-mask.geojson', feature_collection(
        'Outside map coverage', box(-180, -85, 180, 85).difference(corridor)))
    write(directory / 'park-boundary.geojson',
          {'type': 'FeatureCollection', 'features': []})

    source_path = ROUTE_SOURCES / f'{spec["sourceName"]}.osm'
    write(directory / 'boundary-source.json', {
        'format': 'openbaremap-route-corridor-v1',
        'accessedUTC': datetime.now(timezone.utc).isoformat(),
        'routeRelations': relation_versions,
        'routeSources': [{
            'url': (f'https://api.openstreetmap.org/api/0.6/relation/'
                    f'{spec["root"]}/full'),
            'sha256': digest(source_path), 'bytes': source_path.stat().st_size,
            'attribution': OSM_ATTRIBUTION,
        }],
        'reference': {'url': spec['reference'],
                      'purpose': 'Official route scope and status'},
        'attribution': OSM_ATTRIBUTION, 'bufferMetres': BUFFER_METRES,
        'bufferCRS': crs,
        'routeLengthKilometres': round(metric.length / 1000, 2),
        'coverageSquareKilometres': round(corridor_metric.area / 1e6, 1),
        'routeSHA256': digest(directory / 'trail-route.geojson'),
        'coverageSHA256': digest(directory / 'coverage.geojson'),
        'note': ('The route overlay expands a pinned OpenStreetMap relation '
                 'family. No straight route connectors are invented across gaps.'),
    })

    points = spec['points']
    start_name, start_lon, start_lat = points[spec['index']]
    finish_name, finish_lon, finish_lat = points[spec['index'] + 1]
    start = snapped_point(display, start_lon, start_lat, crs)
    finish = snapped_point(display, finish_lon, finish_lat, crs)
    middle = route_middle(display)
    destinations = {
        'start': (start_name, start.x, start.y),
        'middle': (spec['title'], middle.x, middle.y),
        'finish': (finish_name, finish.x, finish.y),
    }
    source = SOURCE_PROFILES[spec['sourceProfile']]
    prepare_profile(slug, {
        'label': spec['label'], 'bundle': spec['bundle'],
        'family': spec['family'], 'zone': zone,
        'bounds': list(corridor.bounds), 'date': source['date'],
        'sources': list(spec['sourceSlugs']), 'base': source['base'],
        'overrides': source.get('overrides', {}), 'cache': source['cache'],
        'terrain_cache': 'next-european-routes-inputs',
        'language': source['language'], 'glyphs': GLYPHS,
        'coverage': (f'{spec["coverageTitle"]} from {start_name} to '
                     f'{finish_name}, with 10 km of offline topographic '
                     'coverage on each side of every formally mapped line.'),
        'destinations': destinations, 'inspection': [], 'ice': True,
        'ice_note': ('Glacier and permanent-snow polygons in the locked '
                     'OpenStreetMap source are included and audit-counted.'),
    })
    profile_path = directory / 'region.json'
    profile = json.loads(profile_path.read_text())
    xmin, ymin, xmax, ymax = corridor_metric.bounds
    profile.update({
        'country': spec['country'], 'clipSource': True,
        'clipBasemap': True, 'ignoreSourceHeaderBounds': True,
        'routeCorridor': True, 'routeBufferMetres': BUFFER_METRES,
        'coverageBoundary': True,
        'coverageBoundaryLabel': '10 km map coverage limit',
        'routeOverlayId': 'trail-route',
        'routeOverlayLabel': spec['title'],
        'boundaryAttribution': OSM_ATTRIBUTION,
        'garminUseSourceOutline': True,
        'terrainProvider': 'copernicus-glo30',
        'repairClippedCoastline': True,
        'requireSummitFeatures': slug in NEXT_EUROPEAN_SUMMIT_REQUIRED,
        'requireIndexContours': slug not in PIETERPAD,
        'overviewLandAnchors': {'route centre': [middle.x, middle.y]},
        'destinations': {**profile['destinations'],
                         'island': [middle.x, middle.y, 8]},
        'garminName': ('OpenBareMap ' + spec['label'])[:50],
        'gridExtent': [floor(xmin / 10_000) * 10_000,
                       ceil(xmax / 10_000) * 10_000,
                       floor(ymin / 10_000) * 10_000,
                       ceil(ymax / 10_000) * 10_000],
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
        family_id = spec['family']
        identity = {
            'familyId': family_id, 'productId': 1,
            'tileStartId': family_id * 10_000 + 1,
            'tileEndId': family_id * 10_000 + 9_999,
        }
        if identities.get(slug, identity) != identity or any(
                other != slug and row['familyId'] == family_id
                for other, row in identities.items()):
            raise ValueError(f'{slug}: Garmin family ID {family_id} is in use')
        identities[slug] = identity
    write(identities_path, identities)

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {row['id']: row for row in json.loads(previews_path.read_text())}
    for slug, spec in EDITIONS.items():
        previews[slug] = {'id': slug, 'label': spec['label'],
                          'url': preview_url(slug)}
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
    if tuple(EDITIONS) != NEXT_EUROPEAN_ROUTES:
        raise ValueError('European route specifications and registry differ')
    master_geometries = {}
    master_versions = {}
    for name, spec in ROUTES.items():
        path = ROUTE_SOURCES / f'{name}.osm'
        if not path.is_file():
            raise FileNotFoundError(path)
        geometry, versions = relation_geometries(
            (path,), ((spec['root'], spec['roles']),))[spec['root']]
        master_geometries[name] = geometry
        master_versions[name] = versions

    section_geometries = {}
    for name, spec in ROUTES.items():
        members = spec['members']
        geometry = master_geometries[name]
        if len(members) == 1:
            section_geometries[members[0]] = geometry
            continue
        zone, crs = metric_crs(geometry)
        del zone
        section_geometries.update(zip(
            members, split_route_axis(geometry, spec['points'], crs),
            strict=True))

    for slug, spec in EDITIONS.items():
        prepare(slug, spec, section_geometries[slug],
                master_versions[spec['sourceName']])
    register()
    print(f'Prepared {len(EDITIONS)} European route editions with Garmin '
          f'families 5234–{5233 + len(EDITIONS)}.')


if __name__ == '__main__':
    main()
