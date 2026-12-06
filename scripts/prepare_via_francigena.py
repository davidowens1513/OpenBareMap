#!/usr/bin/env python3
"""Prepare the complete nine-map Via Francigena collection."""

from collections import Counter
import json
from math import ceil, floor
import re

from pyproj import Transformer
from shapely import Point, box, force_2d, transform, union_all
from shapely.geometry import LineString, shape

from fetch_region import verify
from openbaremap import ROOT, digest, write
from prepare_iberian_caminos import feature, save_collection
from regions import VIA_FRANCIGENA
from stage_mountain_editions import preview_url


SOURCE_LOCK = ROOT / 'data/regions/via-francigena-inputs/sources.lock.json'
ROUTE_CRS = 'EPSG:3035'
SOURCE_DATE = '2026-12-04'
ROUTE_CREDIT = 'European Association of the Via Francigena Ways (EAVF)'
OFFICIAL_ROUTE = 'https://www.viefrancigene.org/en/about'
CORE_SECTIONS = {'England', 'France', 'Switzerland', 'Italy'}
VARIANT_ASSIGNMENTS = {
    4: {'Italy - Variant of Val di Susa'},
    8: {'Italy - Variant Monte S.Angelo', 'Italy - Variant Litoranea',
        'Italy - Variant Bradanica'},
}
SPLITS = (
    ('canterbury', 'Canterbury', 0),
    ('reims', 'Reims', 21),
    ('langres', 'Langres', 38),
    ('lausanne', 'Lausanne', 52),
    ('vercelli', 'Vercelli', 68),
    ('lucca', 'Lucca', 86),
    ('rome', 'Rome', 104),
    ('benevento', 'Benevento', 123),
    ('bari', 'Bari', 136),
    ('leuca', 'Santa Maria di Leuca', 149),
)

SOURCE_BASES = {
    'kent': 'https://download.geofabrik.de/europe/united-kingdom/england/kent/',
    'nord-pas-de-calais': 'https://download.geofabrik.de/europe/france/nord-pas-de-calais/',
    'picardie': 'https://download.geofabrik.de/europe/france/picardie/',
    'champagne-ardenne': 'https://download.geofabrik.de/europe/france/champagne-ardenne/',
    'franche-comte': 'https://download.geofabrik.de/europe/france/franche-comte/',
    'switzerland': 'https://download.geofabrik.de/europe/',
    'nord-ovest': 'https://download.geofabrik.de/europe/italy/nord-ovest/',
    'nord-est': 'https://download.geofabrik.de/europe/italy/nord-est/',
    'centro': 'https://download.geofabrik.de/europe/italy/centro/',
    'sud': 'https://download.geofabrik.de/europe/italy/sud/',
}

EDITIONS = (
    {'slug': VIA_FRANCIGENA[0], 'family': 4988, 'zone': 31,
     'sources': ('kent', 'nord-pas-de-calais', 'picardie', 'champagne-ardenne'),
     'bundle': 'Canterbury-Reims', 'language': 'fr',
     'stops': (('canterbury', 'Canterbury', 1, 'start'), ('dover', 'Dover', 2, 'end'),
               ('calais', 'Calais', 3, 'start'), ('arras', 'Arras', 13, 'end'),
               ('reims', 'Reims', 21, 'end')),
     'inspection': ('Canterbury', 'Calais')},
    {'slug': VIA_FRANCIGENA[1], 'family': 4989, 'zone': 31,
     'sources': ('champagne-ardenne',), 'bundle': 'Reims-Langres', 'language': 'fr',
     'stops': (('reims', 'Reims', 21, 'end'),
               ('chalons', 'Châlons-en-Champagne', 24, 'end'),
               ('vitry', 'Vitry-le-François', 27, 'end'),
               ('langres', 'Langres', 38, 'end')),
     'inspection': ('Reims', 'Langres')},
    {'slug': VIA_FRANCIGENA[2], 'family': 4990, 'zone': 31,
     'sources': ('champagne-ardenne', 'franche-comte', 'switzerland'),
     'bundle': 'Langres-Lausanne', 'language': 'fr',
     'stops': (('langres', 'Langres', 38, 'end'), ('besancon', 'Besançon', 45, 'end'),
               ('pontarlier', 'Pontarlier', 48, 'end'), ('lausanne', 'Lausanne', 52, 'end')),
     'inspection': ('Besançon', 'Lausanne')},
    {'slug': VIA_FRANCIGENA[3], 'family': 4991, 'zone': 32,
     'sources': ('switzerland', 'nord-ovest'), 'bundle': 'Lausanne-Vercelli',
     'language': 'it', 'ice': True,
     'stops': (('lausanne', 'Lausanne', 52, 'end'),
               ('saint-maurice', 'Saint-Maurice', 55, 'end'),
               ('great-st-bernard', 'Great St Bernard Pass', 59, 'end'),
               ('aosta', 'Aosta', 61, 'end'), ('ivrea', 'Ivrea', 65, 'end'),
               ('vercelli', 'Vercelli', 68, 'end')),
     'manualStops': {'turin': ('Turin', 7.6869, 45.0703)},
     'inspection': ('Lausanne', 'Aosta')},
    {'slug': VIA_FRANCIGENA[4], 'family': 4992, 'zone': 32,
     'sources': ('nord-ovest', 'nord-est', 'centro'),
     'bundle': 'Vercelli-Lucca', 'language': 'it',
     'stops': (('vercelli', 'Vercelli', 68, 'end'), ('pavia', 'Pavia', 72, 'end'),
               ('piacenza', 'Piacenza', 75, 'end'), ('fidenza', 'Fidenza', 77, 'end'),
               ('pontremoli', 'Pontremoli', 81, 'end'), ('lucca', 'Lucca', 86, 'end')),
     'inspection': ('Pavia', 'Lucca')},
    {'slug': VIA_FRANCIGENA[5], 'family': 4993, 'zone': 32,
     'sources': ('centro',), 'bundle': 'Lucca-Rome', 'language': 'it',
     'stops': (('lucca', 'Lucca', 86, 'end'), ('san-gimignano', 'San Gimignano', 90, 'end'),
               ('siena', 'Siena', 92, 'end'), ('radicofani', 'Radicofani', 95, 'end'),
               ('viterbo', 'Viterbo', 99, 'end'), ('rome', 'Rome', 104, 'end')),
     'inspection': ('Siena', 'Rome')},
    {'slug': VIA_FRANCIGENA[6], 'family': 4994, 'zone': 33,
     'sources': ('centro', 'sud'), 'bundle': 'Rome-Benevento', 'language': 'it',
     'stops': (('rome', 'Rome', 104, 'end'),
               ('castel-gandolfo', 'Castel Gandolfo', 105, 'end'),
               ('terracina', 'Terracina', 111, 'end'), ('teano', 'Teano', 117, 'end'),
               ('benevento', 'Benevento', 123, 'end')),
     'inspection': ('Rome', 'Benevento')},
    {'slug': VIA_FRANCIGENA[7], 'family': 4995, 'zone': 33,
     'sources': ('sud',), 'bundle': 'Benevento-Bari', 'language': 'it',
     'stops': (('benevento', 'Benevento', 123, 'end'), ('troia', 'Troia', 126, 'end'),
               ('cerignola', 'Cerignola', 130, 'end'), ('canosa', 'Canosa di Puglia', 131, 'end'),
               ('bari', 'Bari', 136, 'end')),
     'manualStops': {'monte-sant-angelo': ('Monte Sant’Angelo', 15.958, 41.707),
                     'matera': ('Matera', 16.606, 40.666)},
     'inspection': ('Benevento', 'Bari')},
    {'slug': VIA_FRANCIGENA[8], 'family': 4996, 'zone': 34,
     'sources': ('sud',), 'bundle': 'Bari-Santa-Maria-di-Leuca', 'language': 'it',
     'stops': (('bari', 'Bari', 136, 'end'), ('monopoli', 'Monopoli', 139, 'end'),
               ('brindisi', 'Brindisi', 142, 'end'), ('lecce', 'Lecce', 144, 'end'),
               ('otranto', 'Otranto', 146, 'end'),
               ('leuca', 'Santa Maria di Leuca', 149, 'end')),
     'inspection': ('Brindisi', 'Santa Maria di Leuca')},
)

GLYPHS = ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
          'ÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸàâæçéèêëîïôœùûüÿ'
          'ÁÍÓÚáíóúÄÖäöß’')


def projected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(4326, crs, always_xy=True).transform
    return transform(force_2d(geometry), fn, interleaved=False)


def unprojected(geometry, crs=ROUTE_CRS):
    fn = Transformer.from_crs(crs, 4326, always_xy=True).transform
    return transform(geometry, fn, interleaved=False)


def stage_number(name, principal=False):
    suffix = r'\s+-' if principal else r'(?:_|\s)'
    match = re.match(r'^VF[EFIS]-(\d{3})' + suffix, name)
    return int(match.group(1)) if match else None


def orient_principal(features):
    records = {}
    for candidate in features:
        properties = candidate['properties']
        if properties['sectionName'] not in CORE_SECTIONS:
            continue
        number = stage_number(properties['trackName'], principal=True)
        if number is not None:
            records[number] = candidate
    if set(records) != set(range(1, 150)):
        raise ValueError('Pinned official feed no longer contains principal stages 001–149')
    result, previous = {}, None
    gaps = []
    for number in range(1, 150):
        source = force_2d(shape(records[number]['geometry']))
        coordinates = list(source.coords)
        if number in (1, 3):
            target = Point(1.080, 51.280) if number == 1 else Point(1.850, 50.950)
            if Point(coordinates[-1]).distance(target) < Point(coordinates[0]).distance(target):
                coordinates.reverse()
        elif previous is not None:
            if Point(coordinates[-1]).distance(Point(previous)) < Point(coordinates[0]).distance(Point(previous)):
                coordinates.reverse()
            gap = projected(LineString((previous, coordinates[0]))).length
            if gap > 1:
                gaps.append({'nextStage': number, 'metres': round(gap, 1)})
        line = LineString(coordinates)
        result[number] = line
        previous = coordinates[-1]
    return result, gaps


def stop_coordinates(stages, edition):
    result = {}
    for key, name, number, endpoint in edition['stops']:
        line = stages[number]
        coordinate = line.coords[0 if endpoint == 'start' else -1]
        result[key] = (name, coordinate[0], coordinate[1])
    result.update(edition.get('manualStops', {}))
    return result


def registry_updates():
    identity_path = ROOT / 'garmin/map-identities.json'
    identities = json.loads(identity_path.read_text())
    for edition in EDITIONS:
        slug, family = edition['slug'], edition['family']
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
    for slug in VIA_FRANCIGENA:
        if slug not in western['regions']:
            western['regions'].append(slug)
    groups_path.write_text('[\n' + ',\n'.join(
        '  ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in groups) + '\n]\n')

    previews_path = ROOT / 'config/preview-regions.json'
    previews = {entry['id']: entry for entry in json.loads(previews_path.read_text())}
    for index, edition in enumerate(EDITIONS):
        start, end = SPLITS[index][1], SPLITS[index + 1][1]
        label = f'Via Francigena {index + 1}/9 {start}–{end}'
        previews[edition['slug']] = {'id': edition['slug'], 'label': label,
                                     'url': preview_url(edition['slug'])}
    previews_path.write_text(json.dumps(list(previews.values()), indent=2) + '\n')


def main():
    if not SOURCE_LOCK.exists():
        raise FileNotFoundError('Run scripts/acquire_via_francigena.py first')
    lock = json.loads(SOURCE_LOCK.read_text())
    verify([lock['walkingTracks'], lock['apiDefinition']])
    collection = json.loads((ROOT / lock['walkingTracks']['path']).read_text())
    features = collection['features']
    stages, gaps = orient_principal(features)
    principal_length = sum(projected(line).length for line in stages.values())
    if not 3_190_000 <= principal_length <= 3_225_000:
        raise ValueError(f'Unexpected Via Francigena length: {principal_length / 1000:.1f} km')

    template = json.loads((ROOT / 'regions/camino-sanabres/region.json').read_text())
    results = []
    for index, edition in enumerate(EDITIONS):
        number = index + 1
        start, end = SPLITS[index], SPLITS[index + 1]
        label = f'Via Francigena {number}/9 {start[1]}–{end[1]}'
        first_stage, last_stage = start[2] + 1, end[2]
        selected = []
        for candidate in features:
            properties = candidate['properties']
            section, name = properties['sectionName'], properties['trackName']
            stage = stage_number(name)
            include = section in CORE_SECTIONS and stage is not None and first_stage <= stage <= last_stage
            include = include or section in VARIANT_ASSIGNMENTS.get(number, set())
            if include:
                selected.append((name, projected(shape(candidate['geometry']))))
        if not selected:
            raise ValueError(f'{label}: no official route tracks selected')
        main_length = sum(projected(stages[stage]).length
                          for stage in range(first_stage, last_stage + 1))
        display = [(name, line.simplify(10, preserve_topology=True)) for name, line in selected]
        corridor = union_all([line.buffer(10_000, quad_segs=16) for _, line in display])
        coverage = unprojected(corridor)
        if not coverage.is_valid or not 4_500 <= corridor.area / 1e6 <= 11_000:
            raise ValueError(f'{label}: unexpected corridor area {corridor.area / 1e6:,.1f} km²')
        stops = stop_coordinates(stages, edition)
        for key, (name, lon, lat) in stops.items():
            if not coverage.covers(Point(lon, lat)):
                raise ValueError(f'{label}: {name} is outside the official-route corridor')

        out = ROOT / 'regions' / edition['slug']
        out.mkdir(parents=True, exist_ok=True)
        route_path, coverage_path = out / 'camino-route.geojson', out / 'coverage.geojson'
        save_collection(route_path, [feature(name, unprojected(line)) for name, line in display])
        save_collection(coverage_path, [feature('10 km Via Francigena route corridor', coverage)])
        save_collection(out / 'coverage-mask.geojson',
                        [feature('Outside map coverage', box(-180, -85, 180, 85).difference(coverage))])
        save_collection(out / 'park-boundary.geojson', [])
        included_sections = sorted({candidate['properties']['sectionName'] for candidate in features
                                    if any(candidate['properties']['trackName'] == name
                                           for name, _ in selected)})
        write(out / 'boundary-source.json', {
            'format': 'openbaremap-route-corridor-v1',
            'attribution': ROUTE_CREDIT,
            'authoritativeWalkingTracks': lock['walkingTracks'],
            'apiDefinition': lock['apiDefinition'],
            'officialRouteReference': OFFICIAL_ROUTE,
            'routeSnapshot': 'Pinned official EAVF walking-track feed acquired 5 December 2026',
            'splitStart': start[1], 'splitEnd': end[1],
            'principalStageRange': [first_stage, last_stage],
            'includedSections': included_sections,
            'francigenaBritannicaExcluded': True,
            'francigenaBritannicaReason': 'The collection begins at Canterbury; the separate '
                                           'Francigena Britannica extension ends there.',
            'englishChannelConnectionExcluded': True,
            'englishChannelNote': 'The official walking line ends at Dover and resumes at Calais. '
                                  'No artificial line is drawn across the sea.',
            'officialSourceGapAudit': {
                'countOverOneMetre': len(gaps),
                'countOverOneHundredMetres': sum(row['metres'] > 100 for row in gaps),
                'largestMetres': max(row['metres'] for row in gaps),
                'note': 'The displayed overlay preserves official stage geometries and does not '
                        'invent straight connectors between their endpoints.',
            },
            'bufferMetres': 10_000, 'bufferCRS': ROUTE_CRS,
            'displaySimplificationMetres': 10,
            'principalRouteLengthKilometres': round(main_length / 1000, 2),
            'routeLengthKilometres': round(main_length / 1000, 2),
            'displayedTrackLengthKilometres': round(sum(line.length for _, line in selected) / 1000, 2),
            'coverageSquareKilometres': round(corridor.area / 1e6, 1),
            'coverageSHA256': digest(coverage_path), 'routeSHA256': digest(route_path),
            'note': 'Consult current EAVF alerts before travel. The overlay contains the permanent '
                    'official walking tracks in the pinned feed, not temporary operational detours.',
        })

        west, south, east, north = coverage.bounds
        terrain = [floor(west), floor(south), ceil(east), ceil(north)]
        zone = edition['zone']
        grid_crs = f'EPSG:{32600 + zone}'
        grid = projected(coverage, grid_crs)
        xmin, ymin, xmax, ymax = grid.bounds
        midpoint = stages[(first_stage + last_stage) // 2].interpolate(.5, normalized=True)
        midpoint = midpoint.coords[0]
        profile = dict(template)
        profile.update(
            id=edition['slug'], label=label, name='OpenBareMap ' + label,
            appBundleName=f'Via-Francigena-{number}-of-9-{edition["bundle"]}',
            coverage=f'The Via Francigena from {start[1]} to {end[1]}, with a 10 km corridor.' +
                     (' Includes the official Val di Susa variant.' if number == 4 else '') +
                     (' Includes the official Monte Sant’Angelo, coastal and Bradanica variants.'
                      if number == 8 else ''),
            bounds=list(coverage.bounds), terrainBounds=terrain,
            coastContextBounds=[terrain[0] - 1, terrain[1] - 1, terrain[2] + 1, terrain[3] + 1],
            garminContextBounds=list(coverage.bounds), projectedCRS=grid_crs, gridCRS=grid_crs,
            gridName=f'WGS 84 / UTM zone {zone}N',
            gridExtent=[floor(xmin / 10_000) * 10_000, ceil(xmax / 10_000) * 10_000,
                        floor(ymin / 10_000) * 10_000, ceil(ymax / 10_000) * 10_000],
            sourceDate=SOURCE_DATE, sourceSlugs=list(edition['sources']),
            sourceBaseURL='https://download.geofabrik.de/europe/',
            sourceBaseOverrides={slug: SOURCE_BASES[slug] for slug in edition['sources']},
            sourceCacheRegion='via-francigena-inputs',
            terrainCacheRegion='via-francigena-inputs',
            terrainNotice=template['terrainNotice'].replace('Camino Sanabrés', label),
            garminFamilyId=edition['family'], garminTileStartId=edition['family'] * 10_000 + 1,
            garminFilename=f'OpenBareMap-Via-Francigena-{number}-of-9.img',
            garminName=f'OpenBareMap VF {number}-9 {start[1]}-{end[1]}',
            styleRevision=f'2.0.0-via-francigena-{number}-r1', routeOverlayLabel='Via Francigena',
            boundaryAttribution=ROUTE_CREDIT, nativeLanguage=edition['language'],
            labelGlyphs=GLYPHS, inspectionNames=list(edition['inspection']),
            permanentIce=edition.get('ice', False),
            destinations={
                'island': [*midpoint, 7],
                **{key: [lon, lat, 12] for key, (_, lon, lat) in stops.items()},
            },
            destinationLabels={'island': label,
                               **{key: name for key, (name, _, _) in stops.items()}},
            overviewLandAnchors={start[0]: list(stages[first_stage].coords[0]),
                                 end[0]: list(stages[last_stage].coords[-1])},
            validationAnchors={key: [lon, lat] for key, (_, lon, lat) in stops.items()},
        )
        if len(edition['sources']) > 1:
            profile['sourceOutputStem'] = edition['slug']
        else:
            profile.pop('sourceOutputStem', None)
        write(out / 'region.json', profile)
        results.append((label, main_length / 1000, sum(line.length for _, line in selected) / 1000,
                        corridor.area / 1e6))

    registry_updates()
    for label, main_length, displayed, area in results:
        print(f'{label}: {main_length:,.1f} km principal, {displayed:,.1f} km displayed, '
              f'{area:,.1f} km²')
    sections = Counter(feature['properties']['sectionName'] for feature in features)
    print(f'Validated {principal_length / 1000:,.1f} km across 149 principal stages; '
          f'{sum(sections[name] for names in VARIANT_ASSIGNMENTS.values() for name in names)} '
          'tracks from all four official variant sections are included.')


if __name__ == '__main__':
    main()
