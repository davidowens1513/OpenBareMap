#!/usr/bin/env python3
"""Prepare six North America walking editions from the US park coverage review."""

import json

from openbaremap import ROOT, write
from prepare_eight_map_release import prepare
from regions import US_PARK_WALKING
from stage_mountain_editions import preview_url


US = 'https://download.geofabrik.de/north-america/us/'
CACHE = 'us-park-walking-inputs'
SNAPSHOT = '2026-11-29'
UTAH = {'date': '2026-11-20', 'sources': ['utah'], 'cache': 'us-national-parks',
        'base': US + 'utah/', 'zone': 12}
GROUPS = {'north-america': ('North America', US_PARK_WALKING)}

EDITIONS = {
    'us-canyonlands-needles': {
        **UTAH, 'label': 'Canyonlands – The Needles', 'bundle': 'US-Canyonlands-Needles', 'family': 4955,
        'bounds': [-110.19, 37.97, -109.45, 38.31], 'centre': 'visitor-center',
        'coverage': 'The Needles district of Canyonlands, including the UT-211 approach, Elephant Hill, the Needles campground, Chesler Park, the Joint Trail and Confluence Overlook.',
        'reference': 'https://www.nps.gov/cany/planyourvisit/needles.htm',
        'inspection': ['Elephant Hill'],
        'destinations': {
            'visitor-center': ('Needles Visitor Center', -109.75945, 38.16810),
            'campground': ('Needles Campground', -109.803, 38.147),
            'elephant-hill': ('Elephant Hill trailhead', -109.827597, 38.141685),
            'chesler': ('Chesler Park', -109.849247, 38.108780),
            'joint': ('Joint Trail trailhead', -109.866407, 38.103593),
            'druid': ('Druid Arch', -109.831842, 38.088457),
            'confluence': ('Confluence Overlook', -109.880988, 38.181887),
            'newspaper': ('Newspaper Rock', -109.519, 37.988),
        },
    },
    'us-capitol-reef': {
        **UTAH, 'label': 'Capitol Reef National Park', 'bundle': 'US-Capitol-Reef', 'family': 4956,
        'bounds': [-111.53, 37.67, -110.69, 38.67], 'centre': 'fruita',
        'coverage': 'Fruita and the Scenic Drive, the main canyon trailheads and the Waterpocket Fold walks including the Burr Trail, Strike Valley and Halls Creek.',
        'reference': 'https://www.nps.gov/care/planyourvisit/trailguide.htm',
        'inspection': ['Torrey'],
        'destinations': {
            'torrey': ('Torrey', -111.418, 38.298), 'fruita': ('Fruita', -111.246836, 38.285536),
            'hickman': ('Hickman Bridge trailhead', -111.227607, 38.288726),
            'grand-wash': ('Grand Wash trailhead', -111.192470, 38.278227),
            'cassidy': ('Cassidy Arch', -111.225490, 38.261083),
            'capitol-gorge': ('Capitol Gorge trailhead', -111.168607, 38.209540),
            'cathedral': ('Cathedral Valley', -111.360107, 38.488663),
            'burr-trail': ('Burr Trail switchbacks', -111.025121, 37.849473),
            'strike-valley': ('Strike Valley Overlook', -111.041951, 37.883110),
            'halls-creek': ('Halls Creek Overlook', -110.930269, 37.717869),
        },
    },
    'us-big-bend': {
        'date': SNAPSHOT, 'sources': ['texas'], 'base': US+'texas/', 'zone': 13,
        'label': 'Big Bend National Park', 'bundle': 'US-Big-Bend', 'family': 4957,
        'bounds': [-104.02, 28.95, -102.80, 29.75], 'centre': 'chisos',
        'coverage': 'Big Bend’s Chisos Mountains, South Rim, Emory Peak and the main desert and river approaches, including Santa Elena Canyon, Panther Junction and Rio Grande Village.',
        'reference': 'https://www.nps.gov/bibe/planyourvisit/maps.htm',
        'inspection': ['Emory Peak'],
        'destinations': {
            'study-butte': ('Study Butte', -103.534268, 29.328193),
            'panther': ('Panther Junction', -103.205173, 29.328533),
            'chisos': ('Chisos Basin', -103.301086, 29.270279),
            'lost-mine': ('Lost Mine trailhead', -103.286410, 29.274426),
            'emory': ('Emory Peak', -103.305100, 29.245900),
            'south-rim': ('South Rim', -103.302843, 29.226024),
            'santa-elena': ('Santa Elena Canyon trailhead', -103.610339, 29.167346),
            'rio-grande': ('Rio Grande Village', -102.960723, 29.182474),
            'maverick': ('Maverick Entrance', -103.518, 29.302),
            'persimmon': ('Persimmon Gap', -103.173319, 29.660022),
        },
    },
    'us-guadalupe-mountains': {
        'date': SNAPSHOT, 'sources': ['texas', 'new-mexico'], 'base': US, 'zone': 13,
        'overrides': {s: US+s+'/' for s in ('texas','new-mexico')},
        'label': 'Guadalupe Mountains National Park', 'bundle': 'US-Guadalupe-Mountains', 'family': 4958,
        'bounds': [-105.05, 31.77, -104.50, 32.20], 'centre': 'pine-springs',
        'coverage': 'Guadalupe Peak, the Bowl, McKittrick Canyon, Dog Canyon and the Pine Springs, Salt Basin and adjoining New Mexico approaches.',
        'reference': 'https://www.nps.gov/thingstodo/mckittrick-canyon-to-dog-canyon.htm',
        'inspection': ['Guadalupe Peak'],
        'destinations': {
            'pine-springs': ('Pine Springs trailhead', -104.828191, 31.896661),
            'peak': ('Guadalupe Peak', -104.860672, 31.891457),
            'el-capitan': ('El Capitan', -104.858003, 31.877338),
            'bowl': ('The Bowl', -104.833038, 31.920323),
            'mckittrick': ('McKittrick Canyon trailhead', -104.752122, 31.977531),
            'dog-canyon': ('Dog Canyon trailhead', -104.834001, 31.993710),
            'salt-basin': ('Salt Basin Dunes trailhead', -105.006308, 31.923491),
            'slaughter': ('Slaughter Canyon trailhead', -104.562933, 32.110574),
        },
    },
    'us-isle-royale': {
        'date': SNAPSHOT, 'sources': ['michigan'], 'base': US+'michigan/', 'zone': 16,
        'label': 'Isle Royale National Park', 'bundle': 'US-Isle-Royale', 'family': 4959,
        'bounds': [-89.35, 47.79, -88.36, 48.26], 'centre': 'desor',
        'coverage': 'Isle Royale from Windigo/Ozaagaateng to Rock Harbor, including Greenstone Ridge, Mount Desor, the campgrounds and the island ferry landings.',
        'reference': 'https://www.nps.gov/isro/planyourvisit/maps.htm',
        'inspection': ['Mount Desor'],
        'optional_layers': ['natural_line'],
        'destinations': {
            'windigo': ('Windigo / Ozaagaateng ferry landing', -89.158537, 47.912120),
            'desor': ('Mount Desor', -89.01148, 47.95565),
            'hatchet': ('Hatchet Lake trail junction', -88.843939, 48.017345),
            'chickenbone': ('Chickenbone Lake trail junction', -88.722377, 48.062204),
            'mccargoe': ('McCargoe Cove Campground', -88.708931, 48.087988),
            'rock-harbor': ('Rock Harbor ferry landing', -88.486307, 48.145627),
            'hidden-lake': ('Hidden Lake', -88.474662, 48.158780),
            'lookout': ('Lookout Louise', -88.482671, 48.164335),
        },
        'overview_land': {'desor': [-89.01148, 47.95565], 'ridge': [-88.843939, 48.017345]},
    },
    'us-denali-park-road': {
        'date': SNAPSHOT, 'sources': ['alaska'], 'base': US+'alaska/', 'zone': 6,
        'label': 'Denali – Park Road & Entrance Trails', 'bundle': 'US-Denali-Park-Road', 'family': 4960,
        'bounds': [-150.30, 63.53, -148.66, 63.94], 'centre': 'visitor-center',
        'coverage': 'Denali’s entrance trail network and the eastern Park Road corridor, including Horseshoe Lake, Mount Healy, Savage River, Teklanika and the East Fork River.',
        'reference': 'https://home.nps.gov/places/east-fork-river.htm',
        'inspection': ['Healy'],
        'destinations': {
            'healy': ('Healy', -149.019186, 63.869643),
            'visitor-center': ('Denali Visitor Center', -148.917206, 63.730876),
            'horseshoe': ('Horseshoe Lake', -148.911741, 63.741284),
            'mount-healy': ('Mount Healy Overlook', -148.960854, 63.752886),
            'mountain-vista': ('Mountain Vista', -149.255103, 63.715546),
            'savage': ('Savage River trailhead', -149.293371, 63.739440),
            'sanctuary': ('Sanctuary River campground', -149.472684, 63.722262),
            'teklanika': ('Teklanika River campground', -149.579942, 63.669988),
            'east-fork': ('East Fork River bridge', -149.794405, 63.558992),
        },
    },
}


def prepare_collection():
    registry_path = ROOT / 'garmin/map-identities.json'
    registry = json.loads(registry_path.read_text())
    for slug, edition in EDITIONS.items():
        family = edition['family']
        identity = {'familyId': family, 'productId': 1,
                    'tileEndId': family*10_000+9_999, 'tileStartId': family*10_000+1}
        if registry.get(slug, identity) != identity or any(
                other != slug and entry['familyId'] == family for other, entry in registry.items()):
            raise ValueError(f'{slug}: Garmin identity already assigned')
        registry[slug] = identity
        west, south, east, north = edition['bounds']
        for name, lon, lat in edition['destinations'].values():
            if not (west < lon < east and south < lat < north):
                raise ValueError(f'{slug}: profile excludes {name}')
        prepare(slug, {'language':'en', 'cache':CACHE, 'terrain_cache':CACHE, 'ice':True, **edition})
        path = ROOT/'regions'/slug/'region.json'
        profile = json.loads(path.read_text())
        profile['destinations']['island'] = [*profile['destinations'][edition['centre']][:2], 9]
        profile['repairClippedCoastline'] = True
        profile['optionalBasemapLayers'].extend(edition.get('optional_layers', ()))
        write(path, profile)
    registry_path.write_text(json.dumps(registry, indent=2)+'\n')

    path = ROOT/'config/preview-region-groups.json'
    groups = json.loads(path.read_text())
    group = next(row for row in groups if row['label']=='North America')
    group['regions'].extend(slug for slug in EDITIONS if slug not in group['regions'])
    lines = ['  '+json.dumps(row,ensure_ascii=False,separators=(',',':')) for row in groups]
    path.write_text('[\n'+',\n'.join(lines)+'\n]\n')
    path = ROOT/'config/preview-regions.json'
    catalogue = {item['id']:item for item in json.loads(path.read_text())}
    for slug, edition in EDITIONS.items():
        catalogue[slug] = {'id':slug,'label':edition['label'],'url':preview_url(slug)}
    path.write_text(json.dumps(list(catalogue.values()),indent=2)+'\n')


if __name__ == '__main__':
    if tuple(EDITIONS) != US_PARK_WALKING:
        raise ValueError('Profiles and release region order differ')
    prepare_collection()
