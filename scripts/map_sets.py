"""Map-set metadata and website rendering for related OpenBareMap editions."""

from html import escape
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata

from openbaremap import ROOT
from site_rails import openbaremap_footer, openbaremap_header
from national_park_routes import SECTION_NATIONAL_PARKS, with_national_parks
from route_narratives import (route_link, route_section_card_narrative,
                              route_set_narrative, route_set_opening)

from regions import (ALPE_ADRIA_TRAIL, APPALACHIAN_TRAIL, ARIZONA_TRAIL,
                     BALTIC_COASTAL_TRAIL, BALTIC_FOREST_TRAIL, BOHUSLEDEN,
                     AUSTRALIAN_ALPS_WALKING_TRACK, BIBBULMUN_TRACK,
                     BRUCE_TRAIL, COLORADO_TRAIL, CONTINENTAL_DIVIDE_TRAIL,
                     FULL_JORDAN_TRAIL, GREAT_DIVIDE_TRAIL, GR5, GR131,
                     HAERVEJEN, HEYSEN_TRAIL, KOM_EMINE, LONG_TRAIL,
                     GR4, GR6, GR7_FRANCE, GR9, GR34, GR92, GR99,
                     INTERNATIONAL_APPALACHIAN_TRAIL, JIRISAN_DULLE_GIL,
                     BENTON_MACKAYE_TRAIL, MOUNTAINS_TO_SEA_TRAIL,
                     MAIN_BESKID_TRAIL,
                     MAIN_SUDETES_TRAIL, NATIONAL_BLUE_TRAIL, NORTH_COUNTRY_TRAIL,
                     NEW_ZEALAND_GREAT_WALKS, OFFAS_DYKE_PATH,
                     NORDKALOTTLEDEN, PACIFIC_CREST_TRAIL,
                     PACIFIC_NORTHWEST_TRAIL, PENNINE_WAY,
                     PIETERPAD, SENTIERO_ITALIA, SLOVENIAN_MOUNTAIN_TRAIL,
                     SKANELEDEN, SNP_TRAIL, SUPERIOR_HIKING_TRAIL,
                     PEKOE_TRAIL, SOUTHERN_UPLAND_WAY, ST_OLAV_WAYS, TE_ARAROA,
                     TRANS_BHUTAN_TRAIL, ST_PAUL_TRAIL, CARIAN_TRAIL,
                     FLORIDA_TRAIL, ICE_AGE_TRAIL,
                     ISRAEL_NATIONAL_TRAIL, VIA_ADRIATICA, TOKAI_NATURE_TRAIL,
                     TORRES_DEL_PAINE_TREKS, TRANSCAUCASIAN_TRAIL,
                     UK_IRELAND_NATIONAL_PARKS, VIA_CZECHIA_NORTH,
                     VIA_DINARICA_WHITE,
                     US_PARK_REGIONS, VIA_ALPINA_RED_TRAIL, VIA_FRANCIGENA,
                     WALES_COAST_PATH, WESTERN_WAY, profile)


VIA_DE_LA_PLATA = (
    'via-de-la-plata-1-seville-zafra',
    'via-de-la-plata-2-zafra-caceres',
    'via-de-la-plata-3-caceres-salamanca',
    'via-de-la-plata-4-salamanca-granja-de-moreruela',
)

CAMINO_MOZARABE = (
    'camino-mozarabe-1-almeria-granada',
    'camino-mozarabe-2-granada-malaga-jaen-cordoba',
    'camino-mozarabe-3-cordoba-merida',
)

KUNGSLEDEN = ('northern-kungsleden', 'central-kungsleden', 'southern-kungsleden')
UK_NATIONAL_PARKS = UK_IRELAND_NATIONAL_PARKS[:15]
IRELAND_NATIONAL_PARKS = UK_IRELAND_NATIONAL_PARKS[15:]
US_NATIONAL_PARKS = US_PARK_REGIONS + (
    'mount-rainier', 'north-cascades', 'us-sequoia-kings-canyon', 'us-shenandoah',
    'us-canyonlands-needles', 'us-capitol-reef', 'us-big-bend',
    'us-guadalupe-mountains', 'us-isle-royale', 'us-denali-park-road',
)

MAP_SET_PACKAGE_VERSION = '1.0.0'


@lru_cache(maxsize=1)
def published_package_records():
    path = ROOT / 'distribution/map-sets-v1.json'
    if not path.is_file():
        raise ValueError('Published map-set package manifest is missing')
    manifest = json.loads(path.read_text())
    if manifest.get('format') != 'openbaremap-map-sets-v1':
        raise ValueError('Unsupported map-set package manifest')
    return manifest['sets']


def package_size_label(item, platform):
    try:
        record = published_package_records()[item['slug']]['packages'][platform]
    except KeyError as error:
        raise ValueError(f'{item["slug"]}: published {platform} map-set package is missing') from error
    if record['url'] != item['packages'][platform]:
        raise ValueError(f'{item["slug"]}: {platform} package URL differs from the published manifest')
    return f'{record["bytes"] / 1_000_000:,.0f} MB'


def package_urls(slug, package_name, version=MAP_SET_PACKAGE_VERSION):
    base = f'https://downloads.appsbyonzy.dev/OpenBareMap/map-sets/{slug}/{version}'
    return {
        platform: f'{base}/OpenBareMap-{package_name}-{platform}.zip'
        for platform in ('iOS', 'Android', 'Garmin')
    }


MAP_SETS = (
    {
        'slug': 'via-francigena',
        'title': 'Via Francigena',
        'kind': 'Route set',
        'flags': '🇬🇧 🇫🇷 🇨🇭 🇮🇹',
        'country': 'United Kingdom / France / Switzerland / Italy',
        'description': 'The complete pilgrimage route from Canterbury to Santa Maria di Leuca, via Reims, Lausanne, Rome, Benevento and Bari.',
        'members': VIA_FRANCIGENA,
        'packageName': 'Via-Francigena',
        'packageVersion': '1.0.0',
        'packages': package_urls('via-francigena', 'Via-Francigena'),
    },
    {
        'slug': 'via-de-la-plata',
        'title': 'Vía de la Plata',
        'kind': 'Route set',
        'flags': '🇪🇸',
        'country': 'Spain',
        'description': 'The route from Seville to Granja de Moreruela via Mérida, Cáceres, Salamanca and Zamora. The Camino Sanabrés continues west from Granja de Moreruela to Santiago de Compostela.',
        'members': VIA_DE_LA_PLATA,
        'packageName': 'Via-de-la-Plata',
        'packageVersion': '1.0.0',
        'packages': package_urls('via-de-la-plata', 'Via-de-la-Plata'),
    },
    {
        'slug': 'camino-mozarabe',
        'title': 'Camino Mozárabe',
        'kind': 'Route set',
        'flags': '🇪🇸',
        'country': 'Spain',
        'description': 'Routes from Almería, Granada, Málaga and Jaén converge before continuing through Córdoba to Mérida, where the Camino Mozárabe meets the Vía de la Plata.',
        'members': CAMINO_MOZARABE,
        'packageName': 'Camino-Mozarabe',
        'packageVersion': '1.0.0',
        'packages': package_urls('camino-mozarabe', 'Camino-Mozarabe'),
    },
    {
        'slug': 'kungsleden',
        'title': 'Kungsleden',
        'kind': 'Map collection',
        'flags': '🇸🇪',
        'country': 'Sweden',
        'description': 'Northern, central and southern Kungsleden coverage presented as three adjoining offline map areas.',
        'members': KUNGSLEDEN,
        'packageName': 'Kungsleden',
        'packageVersion': '1.0.0',
        'packages': package_urls('kungsleden', 'Kungsleden'),
    },
    {
        'slug': 'appalachian-trail',
        'title': 'Appalachian Trail',
        'kind': 'Route set',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'The complete Appalachian Trail from Springer Mountain in Georgia to Katahdin in Maine.',
        'members': APPALACHIAN_TRAIL,
        'packageName': 'Appalachian-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('appalachian-trail', 'Appalachian-Trail'),
    },
    {
        'slug': 'pacific-crest-trail',
        'title': 'Pacific Crest Trail',
        'kind': 'Route set',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'The complete Pacific Crest Trail from Campo at the Mexican border to the Canadian border.',
        'members': PACIFIC_CREST_TRAIL,
        'packageName': 'Pacific-Crest-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('pacific-crest-trail', 'Pacific-Crest-Trail'),
    },
    {
        'slug': 'transcaucasian-trail',
        'title': 'Transcaucasian Trail',
        'kind': 'Map collection',
        'flags': '🇦🇲 🇬🇪 🇦🇿',
        'country': 'Armenia / Georgia / Azerbaijan',
        'description': 'A collection of the twelve officially published implemented sections: three in Armenia, three in Georgia and six in Azerbaijan. The sections are not presented as one continuous ordered route; unpublished and still-evolving connections are excluded.',
        'members': TRANSCAUCASIAN_TRAIL,
        'packageName': 'Transcaucasian-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('transcaucasian-trail', 'Transcaucasian-Trail'),
    },
    {
        'slug': 'bibbulmun-track',
        'title': 'Bibbulmun Track',
        'kind': 'Route set',
        'flags': '🇦🇺',
        'country': 'Australia',
        'description': 'The complete 1,003 km route from Kalamunda to Albany, presented as four adjoining numbered maps.',
        'members': BIBBULMUN_TRACK,
        'packageName': 'Bibbulmun-Track',
        'packageVersion': '1.0.0',
        'packages': package_urls('bibbulmun-track', 'Bibbulmun-Track'),
    },
    {
        'slug': 'australian-alps-walking-track',
        'title': 'Australian Alps Walking Track',
        'kind': 'Route set',
        'flags': '🇦🇺',
        'country': 'Australia',
        'description': 'The complete Australian Alps Walking Track from Walhalla to Tharwa, presented as three adjoining numbered maps.',
        'members': AUSTRALIAN_ALPS_WALKING_TRACK,
        'packageName': 'Australian-Alps-Walking-Track',
        'packageVersion': '1.0.0',
        'packages': package_urls('australian-alps-walking-track', 'Australian-Alps-Walking-Track'),
    },
    {
        'slug': 'te-araroa',
        'title': 'Te Araroa',
        'kind': 'Route set',
        'flags': '🇳🇿',
        'country': 'New Zealand',
        'description': 'The complete trail from Cape Reinga to Bluff, presented as eleven numbered maps following the official 2026–27 regions.',
        'members': TE_ARAROA,
        'packageName': 'Te-Araroa',
        'packageVersion': '1.0.0',
        'packages': package_urls('te-araroa', 'Te-Araroa'),
    },
    {
        'slug': 'continental-divide-trail',
        'title': 'Continental Divide Trail',
        'kind': 'Route set',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'The complete Continental Divide Trail from Crazy Cook at the Mexican border to the Canadian border, presented as ten numbered maps.',
        'members': CONTINENTAL_DIVIDE_TRAIL,
        'packageName': 'Continental-Divide-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('continental-divide-trail', 'Continental-Divide-Trail'),
    },
    {
        'slug': 'via-alpina-red-trail',
        'title': 'Via Alpina Red Trail',
        'kind': 'Route set',
        'flags': '🇮🇹 🇸🇮 🇦🇹 🇩🇪 🇱🇮 🇨🇭 🇫🇷 🇲🇨',
        'country': 'Italy / Slovenia / Austria / Germany / Liechtenstein / Switzerland / France / Monaco',
        'description': 'The complete Via Alpina Red Trail from Muggia to Monaco, presented as eight numbered maps.',
        'members': VIA_ALPINA_RED_TRAIL,
        'packageName': 'Via-Alpina-Red-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('via-alpina-red-trail', 'Via-Alpina-Red-Trail'),
    },
    {
        'slug': 'gr34',
        'title': 'GR34',
        'kind': 'Route set',
        'flags': '🇫🇷',
        'country': 'France',
        'description': 'The complete Sentier des Douaniers from Mont Saint-Michel to Saint-Nazaire, presented as seven adjoining numbered maps.',
        'members': GR34,
        'packageName': 'GR34',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr34', 'GR34'),
    },
    {
        'slug': 'gr92',
        'title': 'GR92',
        'kind': 'Route set',
        'flags': '🇪🇸',
        'country': 'Spain',
        'description': 'The formally mapped GR92 sections from Portbou to Les Cases d’Alcanar, Guardamar to Pilar de la Horadada, across Murcia, and from Nerja to Tarifa. Unmapped gaps are not bridged.',
        'members': GR92,
        'packageName': 'GR92',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr92', 'GR92'),
    },
    {
        'slug': 'gr5',
        'title': 'GR5',
        'kind': 'Route set',
        'flags': '🇫🇷',
        'country': 'France',
        'description': 'The Alpine GR5 from Saint-Gingolph on Lake Geneva to Nice on the Mediterranean, presented as five numbered maps.',
        'members': GR5,
        'packageName': 'GR5-Alpine-Traverse',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr5', 'GR5-Alpine-Traverse'),
    },
    {
        'slug': 'gr131',
        'title': 'GR131',
        'kind': 'Map collection',
        'flags': '🇪🇸',
        'country': 'Spain',
        'description': 'A collection of the seven independent GR131 island routes across Lanzarote, Fuerteventura, Gran Canaria, Tenerife, La Gomera, La Palma and El Hierro.',
        'members': GR131,
        'packageName': 'GR131-Canary-Islands',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr131', 'GR131-Canary-Islands'),
    },
    {
        'slug': 'wales-coast-path',
        'title': 'Wales Coast Path',
        'kind': 'Route set',
        'flags': '🇬🇧',
        'country': 'Wales',
        'description': 'The complete Wales Coast Path from Chester to Chepstow, presented as four numbered maps.',
        'members': WALES_COAST_PATH,
        'packageName': 'Wales-Coast-Path',
        'packageVersion': '1.0.0',
        'packages': package_urls('wales-coast-path', 'Wales-Coast-Path'),
    },
    {
        'slug': 'arizona-trail',
        'title': 'Arizona Trail',
        'kind': 'Route set',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'The complete Arizona Trail from the Mexican border to Utah, presented as three numbered maps.',
        'members': ARIZONA_TRAIL,
        'packageName': 'Arizona-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('arizona-trail', 'Arizona-Trail'),
    },
    {
        'slug': 'pacific-northwest-trail',
        'title': 'Pacific Northwest Trail',
        'kind': 'Route set',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'The complete Pacific Northwest Trail from Chief Mountain to Cape Alava, presented as five numbered maps.',
        'members': PACIFIC_NORTHWEST_TRAIL,
        'packageName': 'Pacific-Northwest-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('pacific-northwest-trail', 'Pacific-Northwest-Trail'),
    },
    {
        'slug': 'new-zealand-great-walks',
        'title': 'New Zealand Great Walks',
        'kind': 'Map collection',
        'flags': '🇳🇿',
        'country': 'New Zealand',
        'description': 'All ten walking Great Walks, including Lake Waikaremoana, Tongariro, Abel Tasman, Milford, Routeburn, Paparoa and Hump Ridge. The paddling-only Whanganui Journey is excluded.',
        'members': NEW_ZEALAND_GREAT_WALKS,
        'packageName': 'New-Zealand-Great-Walks',
        'packageVersion': '1.0.0',
        'packages': package_urls('new-zealand-great-walks', 'New-Zealand-Great-Walks'),
    },
    {
        'slug': 'st-olav-ways',
        'title': 'St Olav Ways',
        'kind': 'Map collection',
        'flags': '🇳🇴 🇸🇪',
        'country': 'Norway / Sweden',
        'description': 'Eight land-based St Olav pilgrimage routes. Gudbrandsdalsleden and St. Olavsleden each use three maps, and Østerdalsleden uses two. The mixed land-and-sea Kystpilegrimsleia is excluded.',
        'members': ST_OLAV_WAYS,
        'packageName': 'St-Olav-Ways',
        'packageVersion': '1.0.0',
        'packages': package_urls('st-olav-ways', 'St-Olav-Ways'),
    },
    {
        'slug': 'heysen-trail',
        'title': 'Heysen Trail',
        'kind': 'Route set',
        'flags': '🇦🇺',
        'country': 'Australia',
        'description': 'The complete Heysen Trail from Cape Jervis to Parachilna Gorge, presented in eight map-sheet sections.',
        'members': HEYSEN_TRAIL,
        'packageName': 'Heysen-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('heysen-trail', 'Heysen-Trail'),
    },
    {
        'slug': 'pennine-way',
        'title': 'Pennine Way',
        'kind': 'Route set',
        'flags': '🇬🇧',
        'country': 'England / Scotland',
        'description': 'The complete Pennine Way from Edale to Kirk Yetholm, presented as two adjoining numbered maps.',
        'members': PENNINE_WAY,
        'packageName': 'Pennine-Way',
        'packageVersion': '1.0.0',
        'packages': package_urls('pennine-way', 'Pennine-Way'),
    },
    {
        'slug': 'offas-dyke-path',
        'title': 'Offa’s Dyke Path',
        'kind': 'Route set',
        'flags': '🇬🇧',
        'country': 'England / Wales',
        'description': 'The complete Offa’s Dyke Path from Chepstow to Prestatyn, presented as two adjoining numbered maps.',
        'members': OFFAS_DYKE_PATH,
        'packageName': 'Offas-Dyke-Path',
        'packageVersion': '1.0.0',
        'packages': package_urls('offas-dyke-path', 'Offas-Dyke-Path'),
    },
    {
        'slug': 'southern-upland-way',
        'title': 'Southern Upland Way',
        'kind': 'Route set',
        'flags': '🇬🇧',
        'country': 'Scotland',
        'description': 'The complete Southern Upland Way from Portpatrick to Cockburnspath, presented as two adjoining numbered maps.',
        'members': SOUTHERN_UPLAND_WAY,
        'packageName': 'Southern-Upland-Way',
        'packageVersion': '1.0.0',
        'packages': package_urls('southern-upland-way', 'Southern-Upland-Way'),
    },
    {
        'slug': 'western-way',
        'title': 'Western Way',
        'kind': 'Route set',
        'flags': '🇮🇪',
        'country': 'Ireland',
        'description': 'The Western Way from Oughterard through Connemara and County Mayo, presented as separate Galway and Mayo route editions.',
        'members': WESTERN_WAY,
        'packageName': 'Western-Way',
        'packageVersion': '1.0.0',
        'packages': package_urls('western-way', 'Western-Way'),
    },
    {
        'slug': 'colorado-trail', 'title': 'Colorado Trail',
        'kind': 'Route set', 'flags': '🇺🇸', 'country': 'United States',
        'description': 'The complete Colorado Trail, including both formally mapped Collegiate routes, presented as three adjoining maps.',
        'members': COLORADO_TRAIL, 'packageName': 'Colorado-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('colorado-trail', 'Colorado-Trail'),
    },
    {
        'slug': 'great-divide-trail', 'title': 'Great Divide Trail',
        'kind': 'Route set', 'flags': '🇨🇦', 'country': 'Canada',
        'description': 'The complete Canadian Great Divide Trail from Waterton Lakes to Kakwa, presented as four adjoining section maps.',
        'members': GREAT_DIVIDE_TRAIL, 'packageName': 'Great-Divide-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('great-divide-trail', 'Great-Divide-Trail'),
    },
    {
        'slug': 'bruce-trail', 'title': 'Bruce Trail',
        'kind': 'Route set', 'flags': '🇨🇦', 'country': 'Canada',
        'description': 'The complete Bruce Trail main route from Niagara to Tobermory, presented as three adjoining maps; side-trail relations are excluded.',
        'members': BRUCE_TRAIL, 'packageName': 'Bruce-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('bruce-trail', 'Bruce-Trail'),
    },
    {
        'slug': 'nordkalottleden', 'title': 'Nordkalottleden',
        'kind': 'Route set', 'flags': '🇳🇴 🇸🇪 🇫🇮',
        'country': 'Norway / Sweden / Finland',
        'description': 'The complete mapped Nordkalottleden, including the formal Sulitjelma and Kvikkjokk branches, presented as three adjoining maps.',
        'members': NORDKALOTTLEDEN, 'packageName': 'Nordkalottleden',
        'packageVersion': '1.0.0',
        'packages': package_urls('nordkalottleden', 'Nordkalottleden'),
    },
    {
        'slug': 'alpe-adria-trail', 'title': 'Alpe-Adria Trail',
        'kind': 'Route set', 'flags': '🇦🇹 🇸🇮 🇮🇹',
        'country': 'Austria / Slovenia / Italy',
        'description': 'The complete 43-stage Alpe-Adria Trail from the Grossglockner to Muggia, including its formal circular stages, presented as three adjoining maps.',
        'members': ALPE_ADRIA_TRAIL, 'packageName': 'Alpe-Adria-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('alpe-adria-trail', 'Alpe-Adria-Trail'),
    },
    {
        'slug': 'trans-bhutan-trail', 'title': 'Trans Bhutan Trail',
        'kind': 'Route set', 'flags': '🇧🇹', 'country': 'Bhutan',
        'description': 'The complete Trans Bhutan Trail from Haa to Trashigang, presented as two adjoining maps.',
        'members': TRANS_BHUTAN_TRAIL, 'packageName': 'Trans-Bhutan-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('trans-bhutan-trail', 'Trans-Bhutan-Trail'),
    },
    {
        'slug': 'long-trail', 'title': 'Long Trail',
        'kind': 'Route set', 'flags': '🇺🇸', 'country': 'United States',
        'description': 'The complete Long Trail along Vermont’s Green Mountains from the Massachusetts border to Canada, presented as two adjoining maps.',
        'members': LONG_TRAIL, 'packageName': 'Long-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('long-trail', 'Long-Trail'),
    },
    {
        'slug': 'jordan-trail', 'title': 'Jordan Trail',
        'kind': 'Route set', 'flags': '🇯🇴', 'country': 'Jordan',
        'description': 'The complete Jordan Trail from Um Qais to Aqaba, including the formally mapped Salt/Fuheis alternatives, presented as three adjoining maps.',
        'members': FULL_JORDAN_TRAIL, 'packageName': 'Jordan-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('jordan-trail', 'Jordan-Trail'),
    },
    {
        'slug': 'pekoe-trail', 'title': 'Pekoe Trail',
        'kind': 'Route set', 'flags': '🇱🇰', 'country': 'Sri Lanka',
        'description': 'All 22 stages of Sri Lanka’s Pekoe Trail through the Central Highlands, presented as two adjoining maps.',
        'members': PEKOE_TRAIL, 'packageName': 'Pekoe-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('pekoe-trail', 'Pekoe-Trail'),
    },
    {
        'slug': 'uk-national-parks',
        'title': 'UK National Parks',
        'kind': 'Map collection',
        'flags': '🇬🇧',
        'country': 'United Kingdom',
        'description': 'All fifteen UK national parks, from the South Downs and Pembrokeshire Coast to the Lake District, Cairngorms and Loch Lomond & The Trossachs.',
        'members': UK_NATIONAL_PARKS,
        'packageName': 'UK-National-Parks',
        'packageVersion': '1.0.0',
        'packages': package_urls('uk-national-parks', 'UK-National-Parks'),
    },
    {
        'slug': 'ireland-national-parks',
        'title': 'Ireland National Parks',
        'kind': 'Map collection',
        'flags': '🇮🇪',
        'country': 'Ireland',
        'description': 'All eight Irish national parks, including Killarney, Connemara, the Burren, Wicklow Mountains and the newly designated parks.',
        'members': IRELAND_NATIONAL_PARKS,
        'packageName': 'Ireland-National-Parks',
        'packageVersion': '1.0.0',
        'packages': package_urls('ireland-national-parks', 'Ireland-National-Parks'),
    },
    {
        'slug': 'sentiero-italia',
        'title': 'Sentiero Italia',
        'kind': 'Route set',
        'flags': '🇮🇹',
        'country': 'Italy',
        'description': 'The complete official Sentiero Italia CAI route across Sardinia, Sicily, the Apennines and the Alpine arc to the Adriatic, presented as 21 numbered maps.',
        'members': SENTIERO_ITALIA,
        'packageName': 'Sentiero-Italia',
        'packageVersion': '1.0.0',
        'packages': package_urls('sentiero-italia', 'Sentiero-Italia'),
    },
    {
        'slug': 'pieterpad',
        'title': 'Pieterpad',
        'kind': 'Route set',
        'flags': '🇳🇱',
        'country': 'Netherlands',
        'description': 'The complete Pieterpad from Pieterburen to Sint Pietersberg, presented as two adjoining numbered maps.',
        'members': PIETERPAD,
        'packageName': 'Pieterpad',
        'packageVersion': '1.0.0',
        'packages': package_urls('pieterpad', 'Pieterpad'),
    },
    {
        'slug': 'slovenian-mountain-trail',
        'title': 'Slovenian Mountain Trail',
        'kind': 'Route set',
        'flags': '🇸🇮',
        'country': 'Slovenia',
        'description': 'The complete Slovenian Mountain Trail from Maribor across the high mountains and Karst to Debeli Rtič, presented as three numbered maps.',
        'members': SLOVENIAN_MOUNTAIN_TRAIL,
        'packageName': 'Slovenian-Mountain-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('slovenian-mountain-trail', 'Slovenian-Mountain-Trail'),
    },
    {
        'slug': 'main-beskid-trail',
        'title': 'Main Beskid Trail',
        'kind': 'Route set',
        'flags': '🇵🇱',
        'country': 'Poland',
        'description': 'The complete Main Beskid Trail from Ustroń to Wołosate, presented as three adjoining numbered maps.',
        'members': MAIN_BESKID_TRAIL,
        'packageName': 'Main-Beskid-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('main-beskid-trail', 'Main-Beskid-Trail'),
    },
    {
        'slug': 'gr99',
        'title': 'GR99 Camino Natural del Ebro',
        'kind': 'Route set',
        'flags': '🇪🇸',
        'country': 'Spain',
        'description': 'The formally mapped Camino Natural del Ebro from Fontibre to the Ebro Delta at Riumar, presented as four adjoining numbered maps.',
        'members': GR99,
        'packageName': 'GR99-Camino-Natural-del-Ebro',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr99', 'GR99-Camino-Natural-del-Ebro'),
    },
    {
        'slug': 'gr4',
        'title': 'GR4',
        'kind': 'Route set',
        'flags': '🇫🇷',
        'country': 'France',
        'description': 'The complete formally mapped GR4 from Royan on the Atlantic to Grasse near the Mediterranean, presented as five numbered maps.',
        'members': GR4,
        'packageName': 'GR4',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr4', 'GR4'),
    },
    {
        'slug': 'gr6',
        'title': 'GR6',
        'kind': 'Route set',
        'flags': '🇫🇷',
        'country': 'France',
        'description': 'The complete formally mapped GR6 from Arcachon to Saint-Paul-sur-Ubaye, presented as six numbered maps.',
        'members': GR6,
        'packageName': 'GR6',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr6', 'GR6'),
    },
    {
        'slug': 'gr7-france',
        'title': 'GR7 France',
        'kind': 'Route set',
        'flags': '🇫🇷 🇦🇩',
        'country': 'France / Andorra',
        'description': 'The complete formally mapped French GR7 from the Ballon d’Alsace to Andorra la Vella, presented as five numbered maps.',
        'members': GR7_FRANCE,
        'packageName': 'GR7-France',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr7-france', 'GR7-France'),
    },
    {
        'slug': 'gr9',
        'title': 'GR9',
        'kind': 'Route set',
        'flags': '🇫🇷',
        'country': 'France',
        'description': 'The complete formally mapped GR9 from Saint-Amour in the Jura to Port Grimaud on the Mediterranean, presented as four numbered maps.',
        'members': GR9,
        'packageName': 'GR9',
        'packageVersion': '1.0.0',
        'packages': package_urls('gr9', 'GR9'),
    },
    {
        'slug': 'israel-national-trail',
        'title': 'Israel National Trail',
        'kind': 'Route set',
        'flags': '🇮🇱',
        'country': 'Israel',
        'description': 'The complete mapped Israel National Trail from Mount Hermon to Eilat, presented as four adjoining north-to-south maps.',
        'members': ISRAEL_NATIONAL_TRAIL,
        'packageName': 'Israel-National-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('israel-national-trail', 'Israel-National-Trail'),
    },
    {
        'slug': 'via-adriatica',
        'title': 'Via Adriatica',
        'kind': 'Route set',
        'flags': '🇭🇷',
        'country': 'Croatia',
        'description': 'The complete Via Adriatica from Kamenjak to Prevlaka, presented as four adjoining maps following the thirteen published sections.',
        'members': VIA_ADRIATICA,
        'packageName': 'Via-Adriatica',
        'packageVersion': '1.0.0',
        'packages': package_urls('via-adriatica', 'Via-Adriatica'),
    },
    {
        'slug': 'tokai-nature-trail',
        'title': 'Tōkai Nature Trail',
        'kind': 'Route set',
        'flags': '🇯🇵',
        'country': 'Japan',
        'description': 'The complete Ministry of the Environment Tōkai Nature Trail dataset from Minoo near Osaka to Mount Takao near Tokyo, including official branches, presented as six maps.',
        'members': TOKAI_NATURE_TRAIL,
        'packageName': 'Tokai-Nature-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('tokai-nature-trail', 'Tokai-Nature-Trail'),
    },
    {
        'slug': 'florida-trail',
        'title': 'Florida Trail',
        'kind': 'Route set',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'The complete mapped Florida National Scenic Trail from Fort Pickens through the Panhandle and central Florida to Big Cypress, including mapped branches and disconnected excursion sections, presented as eight maps.',
        'members': FLORIDA_TRAIL,
        'packageName': 'Florida-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('florida-trail', 'Florida-Trail'),
    },
    {
        'slug': 'ice-age-trail',
        'title': 'Ice Age Trail',
        'kind': 'Route set',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'The complete mapped Ice Age National Scenic Trail across Wisconsin, with completed trail and unfinished road connections distinguished, presented as six west-to-east maps.',
        'members': ICE_AGE_TRAIL,
        'packageName': 'Ice-Age-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('ice-age-trail', 'Ice-Age-Trail'),
    },
    {
        'slug': 'st-paul-trail',
        'title': 'St Paul Trail',
        'kind': 'Route set',
        'flags': '🇹🇷',
        'country': 'Türkiye',
        'description': 'The complete mapped St Paul Trail network from the Perge and Aspendos approaches near Antalya through the Taurus Mountains to Yalvaç, presented as two numbered maps.',
        'members': ST_PAUL_TRAIL,
        'packageName': 'St-Paul-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('st-paul-trail', 'St-Paul-Trail'),
    },
    {
        'slug': 'carian-trail',
        'title': 'Carian Trail',
        'kind': 'Map collection',
        'flags': '🇹🇷',
        'country': 'Türkiye',
        'description': 'A collection of the mapped Carian Trail networks across the Bozburun and Datça peninsulas, Dalyan, the Gulf of Gökova, Inner Caria and Muğla, presented as three regional maps rather than one ordered route.',
        'members': CARIAN_TRAIL,
        'packageName': 'Carian-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('carian-trail', 'Carian-Trail'),
    },
    {
        'slug': 'us-national-parks',
        'title': 'US National Parks',
        'kind': 'Map collection',
        'flags': '🇺🇸',
        'country': 'United States',
        'description': 'All nineteen currently published US national-park map editions, from Acadia and Shenandoah to Yellowstone, Yosemite, Denali and the desert parks of Utah and Texas.',
        'members': US_NATIONAL_PARKS,
        'packageName': 'US-National-Parks',
        'packageVersion': '1.1.0',
        'packages': package_urls('us-national-parks', 'US-National-Parks', '1.1.0'),
    },
    {
        'slug': 'national-blue-trail', 'title': 'National Blue Trail',
        'kind': 'Route set', 'flags': '🇭🇺', 'country': 'Hungary',
        'description': 'Hungary’s complete National Blue Trail from Írott-kő to Hollóháza, presented as four adjoining numbered maps.',
        'members': NATIONAL_BLUE_TRAIL, 'packageName': 'National-Blue-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('national-blue-trail', 'National-Blue-Trail'),
    },
    {
        'slug': 'snp-trail', 'title': 'SNP Trail', 'kind': 'Route set',
        'flags': '🇸🇰 🇨🇿', 'country': 'Slovakia / Czechia',
        'description': 'The complete mapped Cesta hrdinov SNP from Devín to Dukla, presented as three adjoining numbered maps.',
        'members': SNP_TRAIL, 'packageName': 'SNP-Trail',
        'packageVersion': '1.0.0', 'packages': package_urls('snp-trail', 'SNP-Trail'),
    },
    {
        'slug': 'kom-emine', 'title': 'Kom–Emine', 'kind': 'Route set',
        'flags': '🇧🇬', 'country': 'Bulgaria',
        'description': 'The classic Kom–Emine traverse along Bulgaria’s Balkan Mountains to Cape Emine, presented as three adjoining numbered maps.',
        'members': KOM_EMINE, 'packageName': 'Kom-Emine',
        'packageVersion': '1.0.0', 'packages': package_urls('kom-emine', 'Kom-Emine'),
    },
    {
        'slug': 'haervejen', 'title': 'Hærvejen', 'kind': 'Route set',
        'flags': '🇩🇰', 'country': 'Denmark',
        'description': 'The mapped Hærvejen walking network from Padborg through Jelling and Viborg to both northern branches, presented as four numbered maps.',
        'members': HAERVEJEN, 'packageName': 'Haervejen',
        'packageVersion': '1.0.0', 'packages': package_urls('haervejen', 'Haervejen'),
    },
    {
        'slug': 'baltic-forest-trail', 'title': 'Baltic Forest Trail',
        'kind': 'Route set', 'flags': '🇱🇹 🇱🇻 🇪🇪',
        'country': 'Lithuania / Latvia / Estonia',
        'description': 'The complete 102-stage Baltic Forest Trail from Lazdijai through Rīga to Tallinn, presented as eight adjoining numbered maps.',
        'members': BALTIC_FOREST_TRAIL, 'packageName': 'Baltic-Forest-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('baltic-forest-trail', 'Baltic-Forest-Trail'),
    },
    {
        'slug': 'skaneleden', 'title': 'Skåneleden', 'kind': 'Map collection',
        'flags': '🇸🇪', 'country': 'Sweden',
        'description': 'A collection of seven official sub-trails spanning Skåne’s coasts, ridges, lakes, beech forests, wetlands and farmland, preserved as a branched walking network rather than presented as one continuous ordered route.',
        'members': SKANELEDEN, 'packageName': 'Skaneleden',
        'packageVersion': '1.0.0',
        'packages': package_urls('skaneleden', 'Skaneleden'),
    },
    {
        'slug': 'baltic-coastal-hiking', 'title': 'Baltic Coastal Hiking',
        'kind': 'Route set', 'flags': '🇱🇹 🇱🇻 🇪🇪',
        'country': 'Lithuania / Latvia / Estonia',
        'description': 'The mapped Baltic Coastal Hiking route from Nida in Lithuania through Latvia to Tallinn, presented as six adjoining numbered maps with genuine mapped gaps preserved.',
        'members': BALTIC_COASTAL_TRAIL, 'packageName': 'Baltic-Coastal-Hiking',
        'packageVersion': '1.0.0',
        'packages': package_urls('baltic-coastal-hiking', 'Baltic-Coastal-Hiking'),
    },
    {
        'slug': 'via-czechia-north', 'title': 'Via Czechia North',
        'kind': 'Route set', 'flags': '🇨🇿', 'country': 'Czechia',
        'description': 'The complete mapped northern Via Czechia traverse from the country’s westernmost to easternmost points, presented as four adjoining numbered maps.',
        'members': VIA_CZECHIA_NORTH, 'packageName': 'Via-Czechia-North',
        'packageVersion': '1.0.0',
        'packages': package_urls('via-czechia-north', 'Via-Czechia-North'),
    },
    {
        'slug': 'main-sudetes-trail', 'title': 'Main Sudetes Trail',
        'kind': 'Route set', 'flags': '🇵🇱 🇨🇿', 'country': 'Poland / Czechia',
        'description': 'The complete mapped Main Sudetes Trail from Świeradów-Zdrój to Prudnik, presented as two adjoining numbered maps.',
        'members': MAIN_SUDETES_TRAIL, 'packageName': 'Main-Sudetes-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('main-sudetes-trail', 'Main-Sudetes-Trail'),
    },
    {
        'slug': 'bohusleden', 'title': 'Bohusleden', 'kind': 'Route set',
        'flags': '🇸🇪', 'country': 'Sweden',
        'description': 'The complete mapped Bohusleden from Älvsåker to Strömstad, presented as two adjoining numbered maps.',
        'members': BOHUSLEDEN, 'packageName': 'Bohusleden',
        'packageVersion': '1.0.0',
        'packages': package_urls('bohusleden', 'Bohusleden'),
    },
    {
        'slug': 'via-dinarica-white-trail', 'title': 'Via Dinarica White Trail',
        'kind': 'Route set', 'flags': '🇸🇮 🇭🇷 🇧🇦 🇲🇪',
        'country': 'Slovenia / Croatia / Bosnia and Herzegovina / Montenegro',
        'description': 'The verified mapped White Trail from Slovenia through the Dinaric Alps to Montenegro, presented as five numbered maps without invented continuation geometry.',
        'members': VIA_DINARICA_WHITE, 'packageName': 'Via-Dinarica-White-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('via-dinarica-white-trail', 'Via-Dinarica-White-Trail'),
    },
    {
        'slug': 'torres-del-paine-treks', 'title': 'Torres del Paine W & O Treks',
        'kind': 'Map collection', 'flags': '🇨🇱', 'country': 'Chile',
        'description': 'Two separately downloadable 10 km route-corridor editions for the W Trek and O Circuit, also supplied together as one complete collection package. The broader whole-park edition remains a separate map.',
        'members': TORRES_DEL_PAINE_TREKS,
        'packageName': 'Torres-del-Paine-W-and-O-Treks',
        'packageVersion': '1.0.0',
        'packages': package_urls('torres-del-paine-treks', 'Torres-del-Paine-W-and-O-Treks'),
    },
    {
        'slug': 'north-country-trail', 'title': 'North Country Trail',
        'kind': 'Route set', 'flags': '🇺🇸', 'country': 'United States',
        'description': 'The complete mapped North Country National Scenic Trail from North Dakota through the Great Lakes states and New York to Vermont, presented as thirteen adjoining numbered maps.',
        'members': NORTH_COUNTRY_TRAIL, 'packageName': 'North-Country-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('north-country-trail', 'North-Country-Trail'),
    },
    {
        'slug': 'superior-hiking-trail', 'title': 'Superior Hiking Trail',
        'kind': 'Route set', 'flags': '🇺🇸', 'country': 'United States',
        'description': 'The complete mapped Superior Hiking Trail along Minnesota’s North Shore, presented as two adjoining numbered maps from the southern terminus to the 270° Overlook.',
        'members': SUPERIOR_HIKING_TRAIL, 'packageName': 'Superior-Hiking-Trail',
        'packageVersion': '1.0.0',
        'packages': package_urls('superior-hiking-trail', 'Superior-Hiking-Trail'),
    },
    {
        'slug': 'international-appalachian-trail',
        'title': 'International Appalachian Trail',
        'kind': 'Route set', 'flags': '🇺🇸 🇨🇦',
        'country': 'United States / Canada',
        'description': 'The original connected International Appalachian Trail from Katahdin Woods and Waters through Maine and New Brunswick to Cap Gaspé in Québec, presented as four adjoining numbered maps.',
        'members': INTERNATIONAL_APPALACHIAN_TRAIL,
        'packageName': 'International-Appalachian-Trail-Maine-New-Brunswick-Quebec',
        'packageVersion': '1.0.0',
        'packages': package_urls(
            'international-appalachian-trail',
            'International-Appalachian-Trail-Maine-New-Brunswick-Quebec'),
    },
    {
        'slug': 'jirisan-dulle-gil', 'title': 'Jirisan Dulle-gil',
        'kind': 'Route set', 'flags': '🇰🇷', 'country': 'South Korea',
        'description': 'The complete mapped 295 km Jirisan Dulle-gil circuit and official Hadong branch, presented as two adjoining numbered maps around Jirisan National Park.',
        'members': JIRISAN_DULLE_GIL, 'packageName': 'Jirisan-Dulle-gil',
        'packageVersion': '1.0.0',
        'packages': package_urls('jirisan-dulle-gil', 'Jirisan-Dulle-gil'),
    },
    {
        'slug': 'benton-mackaye-trail', 'title': 'Benton MacKaye Trail',
        'kind': 'Route set', 'flags': '🇺🇸', 'country': 'United States',
        'description': 'The complete mapped 287.6-mile Benton MacKaye Trail from Springer Mountain through Georgia, Tennessee and North Carolina to Big Creek in Great Smoky Mountains National Park, presented as two adjoining numbered maps.',
        'members': BENTON_MACKAYE_TRAIL,
        'packageName': 'Benton-MacKaye-Trail', 'packageVersion': '1.0.0',
        'packages': package_urls('benton-mackaye-trail', 'Benton-MacKaye-Trail'),
    },
    {
        'slug': 'mountains-to-sea-trail', 'title': 'Mountains-to-Sea Trail',
        'kind': 'Route set', 'flags': '🇺🇸', 'country': 'United States',
        'description': 'The official current hiking route of North Carolina’s Mountains-to-Sea Trail from Kuwohi to Jockey’s Ridge, presented as six adjoining numbered maps. Road walks and long-term temporary links are included; the separate Neuse River paddle alternative is not.',
        'members': MOUNTAINS_TO_SEA_TRAIL,
        'packageName': 'Mountains-to-Sea-Trail', 'packageVersion': '1.0.0',
        'packages': package_urls('mountains-to-sea-trail', 'Mountains-to-Sea-Trail'),
    },
)

REVISED_PACKAGE_VERSIONS = {
    'pacific-crest-trail': '1.0.1',
    'transcaucasian-trail': '1.0.1',
    'continental-divide-trail': '1.0.1',
    'via-alpina-red-trail': '1.0.1',
    'wales-coast-path': '1.0.1',
    'arizona-trail': '1.0.1',
    'pacific-northwest-trail': '1.0.2',
    'gr5': '1.0.1',
    'new-zealand-great-walks': '1.0.1',
    'st-olav-ways': '1.0.1',
    'heysen-trail': '1.0.1',
}
for _item in MAP_SETS:
    if _item['slug'] in REVISED_PACKAGE_VERSIONS:
        _item['packageVersion'] = REVISED_PACKAGE_VERSIONS[_item['slug']]
        _item['packages'] = package_urls(
            _item['slug'], _item['packageName'], _item['packageVersion'])

MAP_SETS_BY_SLUG = {item['slug']: item for item in MAP_SETS}
MAP_SET_URLS = ('/sets/', *(f'/sets/{item["slug"]}/' for item in MAP_SETS))


def alphabetical_regions(regions):
    """Sort map-directory entries A–Z while retaining complete map-set blocks."""
    def natural_key(value):
        normalized = ''.join(
            character for character in unicodedata.normalize('NFKD', value)
            if not unicodedata.combining(character)
        ).casefold()
        return tuple(
            int(part) if part.isdigit() else part
            for part in re.split(r'(\d+)', normalized)
        )

    requested = tuple(regions)
    requested_set = set(requested)
    if len(requested) != len(requested_set):
        raise ValueError('Map-directory regions contain duplicates')

    sets_by_member = {
        region: item
        for item in MAP_SETS
        for region in item['members']
    }
    blocks = []
    added = set()
    for region in requested:
        if region in added:
            continue
        item = sets_by_member.get(region)
        if item:
            members = tuple(member for member in item['members'] if member in requested_set)
            if set(members) != (set(item['members']) & requested_set):
                raise ValueError(f'{item["slug"]}: incomplete map-directory set block')
            if item['kind'] == 'Map collection':
                members = tuple(sorted(members, key=lambda member: natural_key(profile(member)['label'])))
            blocks.append((item['title'], members))
            added.update(members)
        else:
            blocks.append((profile(region)['label'], (region,)))
            added.add(region)

    blocks.sort(key=lambda block: natural_key(block[0]))
    return tuple(region for _title, members in blocks for region in members)


def map_set(slug):
    try:
        return MAP_SETS_BY_SLUG[slug]
    except KeyError as error:
        raise ValueError(f'Unknown map set: {slug}') from error


def sets_for_member(region):
    """Return every route set or collection containing an individual map."""
    return tuple(item for item in MAP_SETS if region in item['members'])


def member_set_links(region):
    """Render set backlinks and ordered navigation on individual map pages."""
    rows = []
    for item in sets_for_member(region):
        main = f'<a href="/sets/{item["slug"]}/">Main page</a>'
        if item['kind'] != 'Route set':
            rows.append(
                f'<p class="map-set-membership">{escape(item["title"])} {main}</p>'
            )
            continue

        members = item['members']
        index = members.index(region)

        def control(label, target, *, current=False):
            if target is None:
                return f'<span class="map-set-disabled" aria-disabled="true">{label}</span>'
            if current:
                return f'<span class="map-set-current" aria-current="page">{label}</span>'
            return f'<a href="/maps/{target}/">{label}</a>'

        controls = (
            main,
            control('Start', members[0], current=index == 0),
            control('Previous', members[index - 1] if index > 0 else None),
            control('Next', members[index + 1] if index + 1 < len(members) else None),
            control('End', members[-1], current=index == len(members) - 1),
        )
        navigation = (
            '<span class="map-set-separator" aria-hidden="true"> | </span>'.join(controls)
        )
        rows.append(
            f'<nav class="map-set-membership" aria-label="{escape(item["title"], quote=True)} '
            f'route navigation"><span class="map-set-title">{escape(item["title"])}</span> '
            f'{navigation}</nav>'
        )
    rows = ''.join(rows)
    return (
        '<!-- map-memberships:start -->' + rows + '<!-- map-memberships:end -->'
        if rows else ''
    )


def update_member_set_links(path, region):
    """Replace the generated set-navigation block on one published map page."""
    path = Path(path)
    source = path.read_text()
    source = re.sub(
        r'\s*<!-- map-memberships:start -->.*?<!-- map-memberships:end -->',
        '', source, flags=re.S,
    )
    links = member_set_links(region)
    if links:
        marker = '</div>'
        hero = source.find('<div class="hero-actions">')
        if hero == -1:
            raise ValueError(f'Map-set member page lacks hero actions: {region}')
        closing = source.find(marker, hero)
        if closing == -1:
            raise ValueError(f'Map-set member page has unclosed hero actions: {region}')
        closing += len(marker)
        source = source[:closing] + '\n        ' + links + source[closing:]
    path.write_text(source)


def available_set(item, available):
    return set(item['members']) <= set(available)


def country_line(item):
    return (
        '<p class="explore-country"><span class="country-flags" aria-hidden="true">'
        f'{escape(item["flags"])}</span> {escape(item["country"])}</p>'
    )


def member_title(region, countries):
    title = profile(region)['label']
    country = countries[region]
    suffix = ' · ' + country
    if title.endswith(suffix):
        title = title[:-len(suffix)]
    return f'{title} · {country}'


def render_set_card(item):
    count = len(item['members'])
    description = route_set_opening(item) if item['kind'] == 'Route set' else item['description']
    return (
        '<article class="explore-card map-set-card">'
        f'<p class="map-set-kind">{escape(item["kind"])}</p>'
        f'<h3>{escape(item["title"])}</h3>{country_line(item)}'
        f'<p>{escape(description)}</p>'
        f'<a class="explore-map-link" href="/sets/{item["slug"]}/">'
        f'View all {count} maps in this set</a></article>'
    )


def page_shell(title, description, canonical, eyebrow, heading, lede, content):
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(description, quote=True)}">
  <meta name="theme-color" content="#f7f8f2">
  <link rel="canonical" href="https://openbaremap.com{canonical}">
  <link rel="icon" href="/assets/openbaremap.png">
  <link rel="stylesheet" href="/maps/area.css?v=20261221-route-navigation">
  <link rel="stylesheet" href="/explore.css?v=20261221-route-navigation">
  <title>{escape(title)} | OpenBareMap</title>
</head>
<body>
{openbaremap_header()}
  <main class="wrap explore-page map-set-page" id="main">
    <header class="explore-header"><p class="eyebrow">{escape(eyebrow)}</p><h1>{escape(heading)}</h1><p class="lede">{escape(lede)}</p></header>
    {content}
  </main>
{openbaremap_footer()}
</body>
</html>
'''


def render_set_index(available):
    items = [item for item in MAP_SETS if available_set(item, available)]
    routes = ''.join(render_set_card(item) for item in items if item['kind'] == 'Route set')
    collections = ''.join(render_set_card(item) for item in items if item['kind'] == 'Map collection')
    content = (
        '<section class="explore-group"><h2>Long routes</h2><div class="explore-grid">'
        f'{routes}</div></section>'
        '<section class="explore-group"><h2>Collections</h2><div class="explore-grid">'
        f'{collections}</div></section>'
    )
    return page_shell(
        'Offline hiking map sets',
        'Browse complete long-distance routes and related OpenBareMap collections without losing access to each individual map.',
        '/sets/', 'Explore · Map sets', 'Map sets',
        'Complete routes and related collections assembled from individual OpenBareMap editions.', content,
    )


def render_set_page(item, countries, route_gpx=None):
    rows = ''.join(
        '<li class="card"><div><span class="map-set-number" aria-hidden="true">'
        f'{index}</span><h2>{escape(member_title(region, countries))}</h2>'
        f'<p>{escape(route_section_card_narrative(region, family=item["slug"], route_title=item["title"]) if item["kind"] == "Route set" else with_national_parks(profile(region)["coverage"], SECTION_NATIONAL_PARKS.get(region, ()), section=True))}</p></div>'
        f'<a href="/maps/{region}/">View map details</a></li>'
        for index, region in enumerate(item['members'], 1)
    )
    packages = item.get('packages', {})
    downloads = ''
    developer_bundles = ''
    if packages:
        bundle_links = ''.join(
            f'<li><a href="{escape(url, quote=True)}">Download complete {escape(platform)} map set</a> · '
            f'{package_size_label(item, platform)}</li>'
            for platform, url in packages.items() if platform in ('iOS', 'Android')
        )
        downloads = (
            '<section class="explore-group map-set-downloads"><h2>Download the complete map set</h2>'
            '<p class="map-set-download-description">These combined packages contain all maps in this collection. '
            'The individual map pages remain available below.</p>'
            f'<p class="map-set-garmin-download"><a href="{escape(packages["Garmin"], quote=True)}">'
            f'Download complete Garmin map set</a> · {package_size_label(item, "Garmin")}</p></section>'
        )
        developer_bundles = (
            '<details class="card developers map-set-developer-bundles">'
            '<summary>iOS and Android bundles for app developers</summary>'
            f'<ul>{bundle_links}</ul></details>'
        )
    route_length = ''
    route_details = ''
    route_overview = ''
    if route_gpx:
        asset = route_gpx['asset']
        size = (f'{max(1, round(asset["bytes"] / 1_000)):,} KB' if asset['bytes'] < 1_000_000
                else f'{asset["bytes"] / 1_000_000:,.1f} MB')
        route_length = (
            f'<p class="map-set-route-length">Total route length is '
            f'{round(route_gpx["lengthKm"]):,} km.</p>'
        )
        narrative = escape(
            route_set_narrative(item) if item['kind'] == 'Route set'
            else item['description']
        )
        source = route_link(item['members'][0], item['slug'])
        source_link = (
            f'<p class="route-source"><a href="{escape(source, quote=True)}">'
            'Route information and updates</a></p>' if source else ''
        )
        route_overview = (
            '<section class="map-set-overview" aria-label="Route overview">'
            f'<p>{narrative}</p>{source_link}{route_length}</section>'
        )
        route_kind = 'Complete route.' if item['kind'] == 'Route set' else 'Combined route collection.'
        route_details = (
            '<section class="explore-group map-set-gpx"><h2>GPX Files</h2>'
            f'<p><a href="{escape(asset["url"], quote=True)}">Download combined bare .gpx file for '
            f'{escape(route_gpx["title"])}</a> · {size}</p>'
            f'<p class="map-set-download-description">{route_kind} Individual map GPX files remain '
            'available from each map page. Route gaps and branches are kept as separate track segments.</p></section>'
        )
    count = len(item['members'])
    content = (
        f'<div class="map-set-summary">{country_line(item)}<p class="map-set-count">{count} maps</p></div>'
        f'{route_overview}{downloads}{route_details}{developer_bundles}'
        '<section class="explore-group"><h2>Maps in this set</h2>'
        f'<ol class="map-set-list">{rows}</ol></section>'
    )
    lede = route_set_opening(item) if item['kind'] == 'Route set' else item['description']
    return page_shell(
        f'{item["title"]} offline map set', lede, f'/sets/{item["slug"]}/',
        f'{item["kind"]} · {count} maps', item['title'], lede, content,
    )


def homepage_set_links(available, countries):
    links = []
    for item in MAP_SETS:
        if not available_set(item, available):
            continue
        search = ' '.join((
            item['title'], item['country'], item['description'],
            *(member_title(region, countries) for region in item['members']),
        ))
        count = len(item['members'])
        result = f'{item["title"]} · {item["country"]} · {count}-map set'
        links.append(
            f'<a class="map-set-link" href="/sets/{item["slug"]}/" '
            f'data-search="{escape(search, quote=True)}" data-result-title="{escape(result, quote=True)}">'
            f'<span>{escape(item["title"])}</span><small>{count} maps</small></a>'
        )
    return (
        '<!-- map-sets:start -->\n'
        '<div id="map-set-search-data" hidden>' + ''.join(links) + '</div>\n'
        '<!-- map-sets:end -->'
    )


def update_homepage_sets(path, available, countries):
    page = Path(path).read_text()
    block = homepage_set_links(available, countries)
    pattern = re.compile(r'\s*<!-- map-sets:start -->.*?<!-- map-sets:end -->', re.S)
    if pattern.search(page):
        page = pattern.sub('\n        ' + block, page)
    else:
        marker = '        <p class="finder-divider"><span>or browse by region</span></p>'
        if marker not in page:
            raise ValueError('Homepage lacks the map-finder insertion point')
        page = page.replace(marker, '        ' + block + '\n' + marker)
    Path(path).write_text(page)


def render_map_set_pages(site, available, countries, route_gpx=None):
    site = Path(site)
    sets = site / 'sets'
    index = sets / 'index.html'
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(render_set_index(available))
    paths = [index]
    for item in MAP_SETS:
        if not available_set(item, available):
            continue
        destination = sets / item['slug'] / 'index.html'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(render_set_page(item, countries, (route_gpx or {}).get(item['slug'])))
        paths.append(destination)
    update_homepage_sets(site / 'index.html', available, countries)
    return paths
