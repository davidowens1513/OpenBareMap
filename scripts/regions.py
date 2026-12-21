"""Edition settings, keeping the established Ireland paths as the default."""
import copy
import json
from pathlib import Path
from openbaremap import ROOT

ALPS_REGIONS = ('alps-west', 'alps-central', 'alps-tyrol-bavaria', 'alps-east')
US_PARK_REGIONS = tuple(json.loads((ROOT/'config/us-national-parks.json').read_text()))
CANADIAN_ROCKIES_REGIONS = tuple(json.loads((ROOT/'config/canadian-rockies.json').read_text()))
ICELAND_PATAGONIA_REGIONS = ('iceland-southern-highlands', 'patagonia-torres-del-paine', 'patagonia-el-chalten')
NEPAL_REGIONS = ('nepal-everest', 'nepal-annapurna')
EUROPEAN_WALKING_REGIONS = ('camino-frances', 'cinque-terre')
WORLDWIDE_TREKKING_REGIONS = ('cusco-inca-trail', 'kilimanjaro', 'fiordland')
COAST_AND_ATLAS_REGIONS = ('rota-vicentina', 'high-atlas-toubkal', 'lycian-way')
BALKANS_REGIONS = ('peaks-of-the-balkans', 'durmitor', 'zagori-vikos-gorge', 'mount-olympus', 'menalon-trail')
EIGHT_MAP_RELEASE_REGIONS = ('gran-sasso', 'northern-drakensberg', 'cape-peninsula', 'mount-rainier',
                             'vancouver-island-west-coast-trail', 'garibaldi-whistler',
                             'cotopaxi-quilotoa', 'aconcagua')
NINE_MAP_RELEASE_REGIONS = ('north-cascades', 'white-mountains', 'san-juan-mountains',
                            'aoraki-mount-cook-westland', 'upper-svaneti',
                            'jordan-trail-dana-petra-wadi-rum', 'cordillera-blanca',
                            'cordillera-huayhuash', 'cerro-castillo')
FIVE_MAP_RELEASE_REGIONS = ('northern-japan-alps', 'cradle-mountain-overland-track',
                            'us-sequoia-kings-canyon', 'us-shenandoah',
                            'tasman-peninsula-three-capes')
NEXT_WALKING_MAPS = ('tongariro', 'saxon-bohemian-switzerland', 'hornstrandir', 'abel-tasman-coast-track',
                     'blue-mountains', 'larapinta-trail', 'chianti-via-romea-sanese', 'manaslu-circuit')
WORLDWIDE_WALKING_BATCH = ('reunion', 'gros-morne', 'chapada-diamantina', 'northern-kungsleden',
                          'kumano-kodo', 'grampians-gariwerd', 'heaphy-northwest-kahurangi', 'rila-bulgaria')
MEDITERRANEAN_ISLANDS_BATCH = (
    'tuscan-archipelago', 'pontine-islands', 'tremiti-islands', 'dalmatian-islands',
    'kvarner-islands', 'ionian-islands', 'cyclades', 'dodecanese', 'evia-sporades',
    'saronic-islands', 'north-east-aegean-islands', 'kythira-antikythira',
)
WESTERN_EUROPE_WALKING = ('camino-ingles', 'camino-de-invierno', 'serra-da-estrela',
                          'montserrat-sant-llorenc-del-munt', 'vosges-hautes-chaumes')
BALKANS_EASTERN_EUROPE = (
    'via-dinarica-bosnia', 'velebit-paklenica', 'llogara-karaburun', 'kackar-mountains',
    'pirin', 'fagaras-mountains', 'bucegi-piatra-craiului', 'via-transilvanica-terra-saxonum',
)
US_PARK_WALKING = (
    'us-canyonlands-needles', 'us-capitol-reef', 'us-big-bend',
    'us-guadalupe-mountains', 'us-isle-royale', 'us-denali-park-road',
)
NORDIC_ATLANTIC_WALKING = (
    'central-kungsleden', 'southern-kungsleden', 'sarek-padjelanta', 'oulanka-karhunkierros',
    'east-iceland-viknaslodir', 'trollaskagi', 'greenland-arctic-circle-trail',
)
CAMINO_SANABRES = ('camino-sanabres',)
APPALACHIAN_TRAIL = (
    'appalachian-trail-1-springer-davenport',
    'appalachian-trail-2-davenport-damascus',
    'appalachian-trail-3-damascus-daleville',
    'appalachian-trail-4-daleville-harpers-ferry',
    'appalachian-trail-5-harpers-ferry-delaware-water-gap',
    'appalachian-trail-6-delaware-water-gap-north-adams',
    'appalachian-trail-7-north-adams-gorham',
    'appalachian-trail-8-gorham-katahdin',
)
PACIFIC_CREST_TRAIL = (
    'pacific-crest-trail-1-campo-cajon',
    'pacific-crest-trail-2-cajon-walker',
    'pacific-crest-trail-3-walker-tuolumne',
    'pacific-crest-trail-4-tuolumne-donner',
    'pacific-crest-trail-5-donner-burney',
    'pacific-crest-trail-6-burney-ashland',
    'pacific-crest-trail-7-ashland-willamette',
    'pacific-crest-trail-8-willamette-cascade-locks',
    'pacific-crest-trail-9-cascade-locks-snoqualmie',
    'pacific-crest-trail-10-snoqualmie-canada-border',
)
JOHN_MUIR_TRAIL = ('john-muir-trail',)
VIA_FRANCIGENA = (
    'via-francigena-1-canterbury-reims',
    'via-francigena-2-reims-langres',
    'via-francigena-3-langres-lausanne',
    'via-francigena-4-lausanne-vercelli',
    'via-francigena-5-vercelli-lucca',
    'via-francigena-6-lucca-rome',
    'via-francigena-7-rome-benevento',
    'via-francigena-8-benevento-bari',
    'via-francigena-9-bari-leuca',
)
IBERIAN_CAMINO_EXPANSION = (
    'camino-finisterre-muxia',
    'via-de-la-plata-1-seville-zafra',
    'via-de-la-plata-2-zafra-caceres',
    'via-de-la-plata-3-caceres-salamanca',
    'via-de-la-plata-4-salamanca-granja-de-moreruela',
    'camino-mozarabe-1-almeria-granada',
    'camino-mozarabe-2-granada-malaga-jaen-cordoba',
    'camino-mozarabe-3-cordoba-merida',
    'camino-lebaniego-vadiniense',
)
PILGRIMAGE_AND_AREA_MAPS = (
    'via-podiensis',
    'via-tolosana-camino-aragones',
    'via-di-francesco',
    'camino-ignaciano',
    'fatima-ways',
    'quebrada-de-humahuaca',
    'mount-kenya',
    'mount-fuji-five-lakes',
    'tiger-leaping-gorge',
)
UK_IRELAND_NATIONAL_PARKS = (
    'uk-lake-district', 'uk-peak-district', 'uk-yorkshire-dales',
    'uk-north-york-moors', 'uk-northumberland', 'uk-dartmoor', 'uk-exmoor',
    'uk-new-forest', 'uk-south-downs', 'uk-broads', 'uk-eryri',
    'uk-bannau-brycheiniog', 'uk-pembrokeshire-coast', 'uk-cairngorms',
    'uk-loch-lomond-trossachs', 'ie-burren', 'ie-connemara', 'ie-glenveagh',
    'ie-killarney', 'ie-wicklow-mountains', 'ie-wild-nephin',
    'ie-dowth-bru-na-boinne', 'ie-mara-ciarrai',
)
UK_IRELAND_TRAILS = (
    'south-west-coast-path', 'west-highland-way',
    'kerry-way', 'dingle-way', 'wicklow-way',
)
PENNINE_WAY = (
    'pennine-way-1-edale-middleton',
    'pennine-way-2-middleton-kirk-yetholm',
)
OFFAS_DYKE_PATH = (
    'offas-dyke-path-1-chepstow-knighton',
    'offas-dyke-path-2-knighton-prestatyn',
)
SOUTHERN_UPLAND_WAY = (
    'southern-upland-way-1-portpatrick-melrose',
    'southern-upland-way-2-melrose-cockburnspath',
)
BRITISH_LONG_ROUTES = (
    'hadrians-wall-path', 'coast-to-coast-path', *PENNINE_WAY,
    *OFFAS_DYKE_PATH, 'great-glen-way', *SOUTHERN_UPLAND_WAY,
)
WESTERN_WAY = ('western-way-galway', 'western-way-mayo')
IRELAND_UK_TRAIL_TRANCHE = (
    'north-downs-way', 'speyside-way', 'burren-way', 'sheeps-head-way',
    'glyndwrs-way', 'peddars-way-norfolk-coast-path', *WESTERN_WAY,
    'causeway-coast-way',
)
UK_IRELAND_NEXT_TRAILS = (
    'yorkshire-wolds-way', 'pennine-bridleway', 'john-muir-way',
    'fife-coastal-path', 'rob-roy-way', 'st-cuthberts-way',
    'mourne-way', 'national-famine-way',
)
UK_IRELAND_ROUTE_EXPANSION = (
    'kintyre-way', 'arran-coastal-way', 'loch-lomond-cowal-way',
    'borders-abbeys-way', 'romans-reivers-route', 'barrow-way',
    'royal-canal-way', 'sligo-way', 'south-leinster-way', 'blackwater-way',
)
EUROPE_COMPACT_ROUTES = ('mullerthal-trail',)
NATIONAL_BLUE_TRAIL = (
    'national-blue-trail-1-irottko-nagyvazsony',
    'national-blue-trail-2-nagyvazsony-budapest',
    'national-blue-trail-3-budapest-szarvasko',
    'national-blue-trail-4-szarvasko-hollohaza',
)
SNP_TRAIL = (
    'snp-trail-1-devin-trencin', 'snp-trail-2-trencin-telgart',
    'snp-trail-3-telgart-dukla',
)
KOM_EMINE = (
    'kom-emine-1-kom-zlatitsa', 'kom-emine-2-zlatitsa-vratnik',
    'kom-emine-3-vratnik-cape-emine',
)
HAERVEJEN = (
    'haervejen-1-padborg-jelling', 'haervejen-2-jelling-viborg',
    'haervejen-3-viborg-aars', 'haervejen-4-northern-branches',
)
BALTIC_FOREST_TRAIL = tuple(
    f'baltic-forest-trail-{index}-{section}'
    for index, section in enumerate((
        'lazdijai-kaunas', 'kaunas-gaulenai', 'pavandene-kalvene',
        'kalvene-riga', 'riga-gaujiena', 'gaujiena-varnja',
        'varnja-mahu', 'mahu-tallinn',
    ), 1)
)
EUROPE_ROADMAP_ROUTES = (
    *NATIONAL_BLUE_TRAIL, *SNP_TRAIL, *KOM_EMINE, *HAERVEJEN,
    *BALTIC_FOREST_TRAIL,
)
NEXT_ROUTE_PROGRAMME_UK_IRELAND = (
    'cateran-trail', 'great-trossachs-path', 'moray-coast-trail',
    'dava-way', 'forth-clyde-union-canal-towpath', 'grand-canal-way',
    'east-munster-way', 'sli-gaeltacht-mhuscrai',
    'miners-way-historical-trail', 'lough-derg-way',
)
SKANELEDEN = tuple(
    f'skaneleden-{index}-{section}'
    for index, section in enumerate((
        'kust-till-kust', 'nord-till-syd', 'as-till-as', 'osterlen',
        'oresund', 'vattenriket', 'sydkust',
    ), 1)
)
NEXT_ROUTE_PROGRAMME = (
    *NEXT_ROUTE_PROGRAMME_UK_IRELAND, *SKANELEDEN, 'corfu-trail',
)
BALTIC_COASTAL_TRAIL = (
    'baltic-coastal-trail-1-nida-latvia-border',
    'baltic-coastal-trail-2-latvia-border-riga',
    'baltic-coastal-trail-3-riga-ikla',
    'baltic-coastal-trail-4-ikla-parnu',
    'baltic-coastal-trail-5-parnu-haapsalu',
    'baltic-coastal-trail-6-haapsalu-tallinn',
)
VIA_CZECHIA_NORTH = tuple(
    f'via-czechia-north-{index}-{section}'
    for index, section in enumerate((
        'westernmost-decin', 'decin-broumov', 'broumov-krnov',
        'krnov-easternmost',
    ), 1)
)
MAIN_SUDETES_TRAIL = (
    'main-sudetes-trail-1-swieradow-zdroj-klodzko',
    'main-sudetes-trail-2-klodzko-prudnik',
)
BOHUSLEDEN = (
    'bohusleden-1-alvsaker-uddevalla',
    'bohusleden-2-uddevalla-stromstad',
)
VIA_DINARICA_WHITE = tuple(
    f'via-dinarica-white-{index}-{section}'
    for index, section in enumerate((
        'postojna-velebit', 'velebit-dinara', 'dinara-prenj',
        'prenj-sutjeska', 'sutjeska-prokletije',
    ), 1)
)
TORRES_DEL_PAINE_TREKS = (
    'torres-del-paine-w-trek', 'torres-del-paine-o-circuit',
)
NEXT_ROUTE_WAVE_STANDALONE = (
    'sormlandsleden', 'rothaarsteig', 'camino-del-salvador',
)
NEXT_ROUTE_WAVE = (
    *BALTIC_COASTAL_TRAIL, *VIA_CZECHIA_NORTH, *MAIN_SUDETES_TRAIL,
    *BOHUSLEDEN, *NEXT_ROUTE_WAVE_STANDALONE, *VIA_DINARICA_WHITE,
    *TORRES_DEL_PAINE_TREKS,
)
ACATENANGO_RELEASE = ('acatenango-trail',)
NORTH_COUNTRY_TRAIL = tuple(
    f'north-country-trail-{index}-{section}'
    for index, section in enumerate((
        'north-dakota', 'minnesota-west', 'minnesota-east', 'wisconsin',
        'upper-michigan-west', 'upper-michigan-east', 'lower-michigan',
        'ohio-west', 'ohio-east', 'pennsylvania', 'new-york-west',
        'new-york-east', 'vermont',
    ), 1)
)
SUPERIOR_HIKING_TRAIL = (
    'superior-hiking-trail-1-southern-terminus-two-harbors',
    'superior-hiking-trail-2-two-harbors-270-overlook',
)
INTERNATIONAL_APPALACHIAN_TRAIL = (
    'international-appalachian-trail-1-maine',
    'international-appalachian-trail-2-new-brunswick',
    'international-appalachian-trail-3-quebec-inland',
    'international-appalachian-trail-4-quebec-coast',
)
NORTH_AMERICAN_ROUTE_WAVE = (
    *NORTH_COUNTRY_TRAIL, *SUPERIOR_HIKING_TRAIL,
    *INTERNATIONAL_APPALACHIAN_TRAIL,
)
JIRISAN_DULLE_GIL = (
    'jirisan-dulle-gil-1-jucheon-hadongho',
    'jirisan-dulle-gil-2-hadongho-jucheon',
)
WORLDWIDE_ROUTE_WAVE = (
    'sunshine-coast-trail', 'chilkoot-trail', *JIRISAN_DULLE_GIL,
    'camino-del-mayab',
)
BENTON_MACKAYE_TRAIL = (
    'benton-mackaye-trail-1-springer-tellico-river',
    'benton-mackaye-trail-2-tellico-river-big-creek',
)
MOUNTAINS_TO_SEA_TRAIL = tuple(
    f'mountains-to-sea-trail-{index}-{section}'
    for index, section in enumerate((
        'kuwohi-black-mountain', 'black-mountain-pilot-mountain',
        'pilot-mountain-eno-river', 'eno-river-suggs-mill-pond',
        'suggs-mill-pond-stella', 'stella-jockeys-ridge',
    ), 1)
)
NEXT_WORLDWIDE_ROUTE_WAVE_STANDALONE = (
    'south-coast-track', 'travessia-petropolis-teresopolis',
    'fish-river-canyon-trail',
)
NEXT_WORLDWIDE_REGIONAL_MAPS = (
    'southwest-tasmania', 'serra-dos-orgaos', 'el-cocuy-national-park',
)
NEXT_WORLDWIDE_ROUTE_WAVE = (
    *NEXT_WORLDWIDE_ROUTE_WAVE_STANDALONE, *BENTON_MACKAYE_TRAIL,
    *MOUNTAINS_TO_SEA_TRAIL, *NEXT_WORLDWIDE_REGIONAL_MAPS,
)
REGIONAL_MAPS_FIRST_SIX_NEW = (
    'los-nevados-cocora', 'nahuel-huapi-bariloche',
    'langtang-gosainkunda-helambu', 'yushan-national-park',
    'mount-rinjani-lombok',
)
REGIONAL_MAPS_SECOND_SIX_NEW = (
    'mount-elgon', 'kinabalu-park',
    'iztaccihuatl-popocatepetl', 'andringitra-national-park',
)
COLORADO_TRAIL = (
    'colorado-trail-1-waterton-canyon-twin-lakes',
    'colorado-trail-2-collegiate-routes',
    'colorado-trail-3-monarch-pass-durango',
)
GREAT_DIVIDE_TRAIL = tuple(
    f'great-divide-trail-{index}-sections-{sections}'
    for index, sections in enumerate(('a-b', 'c-d', 'e-f', 'g'), 1)
)
BRUCE_TRAIL = (
    'bruce-trail-1-niagara-toronto',
    'bruce-trail-2-caledon-beaver-valley',
    'bruce-trail-3-sydenham-peninsula',
)
NORDKALOTTLEDEN = (
    'nordkalottleden-1-buletjavri-rostahytta',
    'nordkalottleden-2-daertahytta-sitashytta',
    'nordkalottleden-3-pauro-sulitjelma-kvikkjokk',
)
ALPE_ADRIA_TRAIL = (
    'alpe-adria-trail-1-grossglockner-noreia',
    'alpe-adria-trail-2-noreia-bovec',
    'alpe-adria-trail-3-bovec-muggia',
)
TRANS_BHUTAN_TRAIL = (
    'trans-bhutan-trail-1-haa-yotong-la',
    'trans-bhutan-trail-2-yotong-la-trashigang',
)
WORLDWIDE_FAMOUS_TRAILS = (
    *COLORADO_TRAIL, *GREAT_DIVIDE_TRAIL, *BRUCE_TRAIL,
    'east-coast-trail-newfoundland', 'walkers-haute-route',
    *NORDKALOTTLEDEN, *ALPE_ADRIA_TRAIL, *TRANS_BHUTAN_TRAIL,
)
WORLDWIDE_FAMOUS_GLACIER_REQUIRED = {
    COLORADO_TRAIL[0], *GREAT_DIVIDE_TRAIL, 'walkers-haute-route',
    *NORDKALOTTLEDEN, *ALPE_ADRIA_TRAIL,
}
LONG_TRAIL = (
    'long-trail-1-massachusetts-us-4',
    'long-trail-2-us-4-canada',
)
FULL_JORDAN_TRAIL = (
    'jordan-trail-1-um-qais-dana',
    'jordan-trail-dana-petra-wadi-rum',
    'jordan-trail-3-wadi-rum-aqaba',
)
PEKOE_TRAIL = (
    'pekoe-trail-1-hantana-udaweriya',
    'pekoe-trail-2-udaweriya-pedro-estate',
)
WORLDWIDE_TRAILS_7_14 = (
    *LONG_TRAIL, 'great-north-walk', FULL_JORDAN_TRAIL[0],
    FULL_JORDAN_TRAIL[2], 'tour-monte-rosa', 'tahoe-rim-trail',
    *PEKOE_TRAIL,
)
WORLDWIDE_TRAILS_7_14_GLACIER_REQUIRED = {'tour-monte-rosa'}
ST_PAUL_TRAIL = (
    'st-paul-trail-1-antalya-sutculer',
    'st-paul-trail-2-sutculer-yalvac',
)
CARIAN_TRAIL = (
    'carian-trail-1-bozburun-datca',
    'carian-trail-2-dalyan-gokova',
    'carian-trail-3-inner-caria-mugla',
)
FAMOUS_COMPLEX_NINE = (
    'e5-alpine-crossing-oberstdorf-meran', *ST_PAUL_TRAIL, *CARIAN_TRAIL,
    'salkantay-trek', 'choquequirao-trek', 'ausangate-circuit',
)
FAMOUS_COMPLEX_NINE_GLACIER_REQUIRED = {
    'e5-alpine-crossing-oberstdorf-meran', 'salkantay-trek',
    'choquequirao-trek', 'ausangate-circuit',
}
FLORIDA_TRAIL = tuple(
    f'florida-trail-{index}-{name}'
    for index, name in enumerate((
        'western-panhandle', 'eastern-panhandle', 'north-florida-west',
        'north-florida-east', 'central-florida-north',
        'central-florida-south', 'south-florida-north', 'big-cypress'), 1)
)
ICE_AGE_TRAIL = tuple(
    f'ice-age-trail-{index}-{name}'
    for index, name in enumerate((
        'western-terminus-st-croix', 'blue-hills-chippewa',
        'rib-lake-central-wisconsin', 'portage-south-central',
        'kettle-moraine-janesville', 'eastern-terminus-door-county'), 1)
)
FLORIDA_ICE_AGE_TRAILS = FLORIDA_TRAIL + ICE_AGE_TRAIL
ISRAEL_NATIONAL_TRAIL = (
    'israel-national-trail-1-hermon-tel-aviv',
    'israel-national-trail-2-tel-aviv-arad',
    'israel-national-trail-3-arad-mitzpe-ramon',
    'israel-national-trail-4-mitzpe-ramon-eilat',
)
VIA_ADRIATICA = (
    'via-adriatica-1-kamenjak-oltari',
    'via-adriatica-2-oltari-knin',
    'via-adriatica-3-knin-ploce',
    'via-adriatica-4-ploce-prevlaka',
)
TOKAI_NATURE_TRAIL = (
    'tokai-nature-trail-1-minoo-nabari',
    'tokai-nature-trail-2-nabari-kameyama',
    'tokai-nature-trail-3-kameyama-ibigawa',
    'tokai-nature-trail-4-ibigawa-shitara',
    'tokai-nature-trail-5-shitara-shizuoka',
    'tokai-nature-trail-6-shizuoka-mount-takao',
)
THREE_MAJOR_TRAILS = ISRAEL_NATIONAL_TRAIL + VIA_ADRIATICA + TOKAI_NATURE_TRAIL
TRANSCAUCASIAN_TRAIL = (
    'transcaucasian-dilijan', 'transcaucasian-gegham-mountains',
    'transcaucasian-vayots-dzor', 'transcaucasian-upper-svaneti',
    'transcaucasian-imereti-racha', 'transcaucasian-samtskhe-javakheti',
    'transcaucasian-siyazan', 'transcaucasian-guba',
    'transcaucasian-gabala-oghuz', 'transcaucasian-sheki',
    'transcaucasian-gakh', 'transcaucasian-zagatala',
)
BIBBULMUN_TRACK = (
    'bibbulmun-track-1-kalamunda-dwellingup',
    'bibbulmun-track-2-dwellingup-donnelly-river',
    'bibbulmun-track-3-donnelly-river-walpole',
    'bibbulmun-track-4-walpole-albany',
)
AUSTRALIAN_ALPS_WALKING_TRACK = (
    'australian-alps-walking-track-1-walhalla-hotham',
    'australian-alps-walking-track-2-hotham-dead-horse-gap',
    'australian-alps-walking-track-3-dead-horse-gap-tharwa',
)
TE_ARAROA = (
    'te-araroa-1-northland', 'te-araroa-2-auckland',
    'te-araroa-3-waikato', 'te-araroa-4-whanganui',
    'te-araroa-5-manawatu', 'te-araroa-6-wellington',
    'te-araroa-7-marlborough', 'te-araroa-8-tasman',
    'te-araroa-9-canterbury', 'te-araroa-10-otago',
    'te-araroa-11-southland',
)
OCEANIA_TRAILS = BIBBULMUN_TRACK + AUSTRALIAN_ALPS_WALKING_TRACK + TE_ARAROA + (
    'great-ocean-walk', 'cape-to-cape-track', 'paparoa-track',
    'lake-waikaremoana-track', 'rakiura-stewart-island', 'queen-charlotte-track',
)
CONTINENTAL_DIVIDE_TRAIL = (
    'continental-divide-trail-1-crazy-cook-gila-wilderness',
    'continental-divide-trail-2-gila-wilderness-cuba',
    'continental-divide-trail-3-cuba-wolf-creek-pass',
    'continental-divide-trail-4-wolf-creek-pass-leadville',
    'continental-divide-trail-5-leadville-rabbit-ears-pass',
    'continental-divide-trail-6-rabbit-ears-pass-wind-river-range',
    'continental-divide-trail-7-wind-river-range-west-yellowstone',
    'continental-divide-trail-8-west-yellowstone-big-hole',
    'continental-divide-trail-9-big-hole-helena',
    'continental-divide-trail-10-helena-canada-border',
)
VIA_ALPINA_RED_TRAIL = tuple(
    f'via-alpina-red-trail-{index}-{endpoints}'
    for index, endpoints in enumerate((
        'muggia-tarvisio', 'tarvisio-antholz',
        'antholz-garmisch-partenkirchen',
        'garmisch-partenkirchen-weisstannen', 'weisstannen-kandersteg',
        'kandersteg-sainte-foy-tarentaise',
        'sainte-foy-tarentaise-ceillac', 'ceillac-monaco',
    ), 1)
)
WALES_COAST_PATH = (
    'wales-coast-path-1-chester-caernarfon',
    'wales-coast-path-2-caernarfon-aberystwyth',
    'wales-coast-path-3-aberystwyth-tenby',
    'wales-coast-path-4-tenby-chepstow',
)
ARIZONA_TRAIL = (
    'arizona-trail-1-mexico-border-oracle',
    'arizona-trail-2-oracle-flagstaff',
    'arizona-trail-3-flagstaff-utah-border',
)
PACIFIC_NORTHWEST_TRAIL = (
    'pacific-northwest-trail-1-chief-mountain-bonners-ferry',
    'pacific-northwest-trail-2-bonners-ferry-republic',
    'pacific-northwest-trail-3-republic-ross-lake',
    'pacific-northwest-trail-4-ross-lake-deception-pass',
    'pacific-northwest-trail-5-deception-pass-cape-alava',
)
NEW_ZEALAND_GREAT_WALKS = (
    'lake-waikaremoana-track', 'tongariro-northern-circuit',
    'abel-tasman-coast-track', 'heaphy-track', 'routeburn-track',
    'milford-track', 'kepler-track', 'rakiura-track', 'paparoa-track',
    'hump-ridge-track',
)
ST_OLAV_WAYS = tuple(
    f'st-olav-ways-{index}-{section}'
    for index, section in enumerate((
        'oslo-lillehammer', 'lillehammer-dovrefjell',
        'dovrefjell-trondheim', 'selanger-ostersund',
        'ostersund-stiklestad', 'stiklestad-trondheim', 'borgleden',
        'tunsbergleden', 'osterdalsleden-south', 'osterdalsleden-north',
        'valldalsleden', 'romboleden', 'nordleden',
    ), 1)
)
HEYSEN_TRAIL = (
    'heysen-trail-1-cape-jervis-kuitpo-forest',
    'heysen-trail-2-kuitpo-forest-tanunda',
    'heysen-trail-3-tanunda-burra', 'heysen-trail-4-burra-spalding',
    'heysen-trail-5-spalding-wirrabara-forest',
    'heysen-trail-6-wirrabara-forest-dutchmans-stern',
    'heysen-trail-7-dutchmans-stern-mernmerna-creek',
    'heysen-trail-8-mernmerna-creek-parachilna-gorge',
)
PENDING_POLYLINE_TRAILS = (
    *CONTINENTAL_DIVIDE_TRAIL, 'gr20', *VIA_ALPINA_RED_TRAIL,
    *WALES_COAST_PATH, *ARIZONA_TRAIL, *PACIFIC_NORTHWEST_TRAIL,
    'tour-du-mont-blanc',
    *(region for region in NEW_ZEALAND_GREAT_WALKS
      if region not in {'lake-waikaremoana-track', 'paparoa-track'}),
    *ST_OLAV_WAYS, 'laugavegur-fimmvorduhals', *HEYSEN_TRAIL,
    'maclehose-trail',
)
GERMAN_PYRENEES_TRAILS = (
    'rheinsteig', 'moselsteig', 'eifelsteig', 'goldsteig',
    'westweg', 'malerweg', 'harzer-hexenstieg', 'rennsteig',
    'gr10-gr11-pyrenees',
)
GR34 = (
    'gr34-1-mont-saint-michel-erquy',
    'gr34-2-erquy-keriec',
    'gr34-3-keriec-portsall',
    'gr34-4-portsall-pointe-du-raz',
    'gr34-5-pointe-du-raz-le-magouero',
    'gr34-6-le-magouero-le-tour-du-parc',
    'gr34-7-le-tour-du-parc-saint-nazaire',
)
FRENCH_GRS = GR34 + ('gr70-stevenson', 'gr367-sentier-cathare',
                     'gr21-littoral-normandie', 'gr400-volcan-cantalien')
GR92 = (
    'gr92-1-portbou-baixador-vallvidrera',
    'gr92-2-baixador-vallvidrera-les-cases-alcanar',
    'gr92-3-guardamar-pilar-horadada',
    'gr92-4-san-pedro-pinatar-aguilas',
    'gr92-5-nerja-tarifa',
)
SPANISH_GRS = GR92 + (
    'gr221-ruta-pedra-en-sec', 'gr223-cami-de-cavalls', 'gr240-sulayr',
    'gr247-bosques-del-sur', 'gr249-gran-senda-de-malaga', 'gr48-sierra-morena',
)
GR_PRIORITY_ROUTES = (
    'gr54-oisans-ecrins', 'gr58-tour-du-queyras',
    'gr52-traversee-du-mercantour', 'gr738-belledonne',
    'gr30-lacs-auvergne', 'gr15-sendero-prepirenaico',
    'gr107-cami-dels-bons-homes', 'gr13-via-algarviana',
    'gr50-peneda-geres', 'grp-volta-andorra',
)
GR5 = (
    'gr5-1-saint-gingolph-les-houches',
    'gr5-2-les-houches-tignes',
    'gr5-3-tignes-briancon',
    'gr5-4-briancon-saint-etienne-de-tinee',
    'gr5-5-saint-etienne-de-tinee-nice',
)
GR131 = (
    'gr131-1-lanzarote', 'gr131-2-fuerteventura',
    'gr131-3-gran-canaria', 'gr131-4-tenerife',
    'gr131-5-la-gomera', 'gr131-6-la-palma',
    'gr131-7-el-hierro',
)
NEXT_GR_ROUTES = GR5 + (
    'gr130-la-palma',
) + GR131 + (
    'gr132-la-gomera', 'gr141-serrania-de-ronda',
    'gr93-sierras-de-la-rioja',
)
ITALIAN_ROUTE_TRAILS = ('alta-via-1', 'alta-via-2', 'via-degli-dei')
SENTIERO_ITALIA = tuple(
    f'sentiero-italia-{index}-{section}'
    for index, section in enumerate((
        'sardinia', 'sicily', 'calabria', 'basilicata', 'campania',
        'apulia-molise', 'molise-abruzzo', 'abruzzo-lazio',
        'lazio-abruzzo', 'umbria-marche', 'tuscany-emilia',
        'liguria-piedmont', 'aosta-piedmont', 'piedmont-west',
        'piedmont-lombardy', 'lombardy-west', 'lombardy-east',
        'trentino', 'trentino-veneto', 'veneto-friuli', 'friuli-julian',
    ), 1)
)
PIETERPAD = (
    'pieterpad-1-pieterburen-vorden',
    'pieterpad-2-vorden-sint-pietersberg',
)
SLOVENIAN_MOUNTAIN_TRAIL = (
    'slovenian-mountain-trail-1-maribor-ljubno',
    'slovenian-mountain-trail-2-ljubno-kranjska-gora',
    'slovenian-mountain-trail-3-kranjska-gora-debeli-rtic',
)
MAIN_BESKID_TRAIL = (
    'main-beskid-trail-1-ustron-lopuszna',
    'main-beskid-trail-2-lopuszna-krempna',
    'main-beskid-trail-3-krempna-wolosate',
)
GR99 = tuple(
    f'gr99-{index}-{section}'
    for index, section in enumerate((
        'fontibre-briones', 'briones-ribaforada',
        'ribaforada-sastago', 'sastago-riumar',
    ), 1)
)
GR4 = tuple(
    f'gr4-{index}-{section}'
    for index, section in enumerate((
        'royan-abjat-sur-bandiat', 'abjat-sur-bandiat-pontaumur',
        'pontaumur-saint-alban-en-montagne',
        'saint-alban-en-montagne-carpentras', 'carpentras-grasse',
    ), 1)
)
GR6 = tuple(
    f'gr6-{index}-{section}'
    for index, section in enumerate((
        'arcachon-esclottes', 'esclottes-souillac', 'souillac-espalion',
        'espalion-cardet', 'cardet-saint-saturnin-les-apt',
        'saint-saturnin-les-apt-saint-paul-sur-ubaye',
    ), 1)
)
GR7_FRANCE = tuple(
    f'gr7-france-{index}-{section}'
    for index, section in enumerate((
        'ballon-alsace-reulle-vergy', 'reulle-vergy-villecheneve',
        'villecheneve-mende', 'mende-courniou',
        'courniou-andorra-la-vella',
    ), 1)
)
GR9 = tuple(
    f'gr9-{index}-{section}'
    for index, section in enumerate((
        'saint-amour-loisieux', 'loisieux-saillans',
        'saillans-apt', 'apt-port-grimaud',
    ), 1)
)
NEXT_EUROPEAN_ROUTES = (
    'gr53-vosges-du-nord', 'gr68-tour-du-mont-lozere',
    'gr91-traversee-du-vercors', 'lechweg', 'beara-way',
    'cotswold-way', 'cleveland-way', 'thames-path', 'ridgeway',
    'south-downs-way', *PIETERPAD, *SLOVENIAN_MOUNTAIN_TRAIL,
    *MAIN_BESKID_TRAIL, *GR99, *GR4, *GR6, *GR7_FRANCE, *GR9,
)
NEXT_EUROPEAN_SUMMIT_REQUIRED = {
    'gr53-vosges-du-nord', 'gr68-tour-du-mont-lozere',
    'gr91-traversee-du-vercors', 'lechweg', 'beara-way',
    *SLOVENIAN_MOUNTAIN_TRAIL, *MAIN_BESKID_TRAIL,
    *GR4[1:], *GR6[2:], *GR7_FRANCE, *GR9,
}
GLOBAL_GAP_MAPS = (
    'camino-de-costa-rica', 'shikoku-henro', 'otter-trail',
    'dientes-de-navarino', 'hebridean-way', 'simien-mountains',
    'rwenzori-mountains', 'cordillera-real-condoriri-huayna-potosi',
)
GLOBAL_GAP_SUMMIT_REQUIRED = set(GLOBAL_GAP_MAPS)
PILGRIMAGE_ROUTES_2026 = (
    'caminho-da-fe', 'arbaeen-walk', 'mount-kailash-outer-kora',
    'vaishno-devi', 'sri-pada-adams-peak',
    'tochar-phadraig-croagh-patrick', 'warsaw-jasna-gora-pilgrimage',
)
PILGRIMAGE_ROUTES_2026_SUMMIT_REQUIRED = set(PILGRIMAGE_ROUTES_2026)
ALTA_VIA_VIA_DEGLI_DEI_HRP = ITALIAN_ROUTE_TRAILS + ('gr10-gr11-pyrenees',)
# BareGPS Worldwide 2.0.2 was released on 8 December 2026; no completed map is
# now held out of the app catalogues. Jeju Olle is not registered in REGIONS.
DEFERRED_APP_CATALOGUE_REGIONS = ()
PERMANENT_ICE = {
    'glacier': ('Glacier', '#badde9', '#709bab', '0x1010c'),
    'permanent_snow': ('Permanent snowfield', '#f0f8fc', '#93b3c3', '0x1010d'),
}

# Permanent-ice decisions are catalogue policy, not optional batch-script
# defaults.  Keeping them here means a preparation script cannot silently turn
# ice off again; run_full_region synchronises these fields into region.json
# before any release build.
_ALPINE_ICE = {
    'permanentIce': True,
    'requiredPermanentIce': ['glacier'],
    'permanentIceSourceNote': (
        'Permanent-ice polygons in the locked OpenStreetMap source were '
        'catalogue-audited on 9 December 2026 and are included.'),
}
_NORTH_AMERICAN_ICE = {
    'permanentIce': True,
    'requiredPermanentIce': ['glacier'],
    'permanentIceSourceNote': (
        'Glacier polygons in the locked OpenStreetMap source were '
        'catalogue-audited on 9 December 2026 and are included.'),
}
PERMANENT_ICE_POLICIES = {
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit was run on '
            '10 December 2026, including explicit zero-feature results.'),
    } for region in GLOBAL_GAP_MAPS},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit was run on '
            '10 December 2026, including explicit zero-feature results.'),
    } for region in NEXT_EUROPEAN_ROUTES},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit retains explicit '
            'zero-feature results.'),
    } for region in EUROPE_ROADMAP_ROUTES},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit retains explicit '
            'zero-feature results.'),
    } for region in NEXT_ROUTE_PROGRAMME},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit retains explicit '
            'zero-feature results.'),
    } for region in NEXT_ROUTE_WAVE},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit retains explicit '
            'zero-feature results.'),
    } for region in ACATENANGO_RELEASE},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit retains explicit '
            'zero-feature results.'),
    } for region in NORTH_AMERICAN_ROUTE_WAVE},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit retains explicit '
            'zero-feature results.'),
    } for region in WORLDWIDE_ROUTE_WAVE},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit retains explicit '
            'zero-feature results.'),
    } for region in NEXT_WORLDWIDE_ROUTE_WAVE},
    'el-cocuy-national-park': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Mapped glacier and permanent-snow polygons across the Sierra '
            'Nevada del Cocuy are retained and audit-counted.'),
    },
    'los-nevados-cocora': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Mapped glacier polygons on the Nevados del Ruiz, Santa Isabel '
            'and Tolima volcanic massif are retained and audit-counted.'),
    },
    'nahuel-huapi-bariloche': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Mapped glacier polygons around Tronador and the Nahuel Huapi '
            'high country are retained and audit-counted.'),
    },
    'langtang-gosainkunda-helambu': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier', 'permanent_snow'],
        'permanentIceSourceNote': (
            'Mapped Himalayan glacier and permanent-snow polygons across '
            'Langtang and its northern high-mountain catchments are retained '
            'and audit-counted.'),
    },
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory audit retains explicit '
            'zero-feature results.'),
    } for region in ('yushan-national-park', 'mount-rinjani-lombok')},
    'chilkoot-trail': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The locked Alaska and British Columbia sources include mapped '
            'glaciers in the Chilkoot corridor; all delivered features are '
            'retained and audit-counted.'),
    },
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit was run on '
            '10 December 2026, including explicit zero-feature results.'),
    } for region in WORLDWIDE_FAMOUS_TRAILS},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Glacier polygons in the locked OpenStreetMap source were '
            'catalogue-audited on 10 December 2026 and are included.'),
    } for region in WORLDWIDE_FAMOUS_GLACIER_REQUIRED},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit was run on '
            '11 December 2026, including explicit zero-feature results.'),
    } for region in (*WORLDWIDE_TRAILS_7_14, FULL_JORDAN_TRAIL[1])},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Glacier polygons in the locked OpenStreetMap source were '
            'catalogue-audited on 11 December 2026 and are included.'),
    } for region in WORLDWIDE_TRAILS_7_14_GLACIER_REQUIRED},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit was run on '
            '11 December 2026, including explicit zero-feature results.'),
    } for region in FAMOUS_COMPLEX_NINE},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Glacier polygons in the locked OpenStreetMap source were '
            'catalogue-audited on 11 December 2026 and are included.'),
    } for region in FAMOUS_COMPLEX_NINE_GLACIER_REQUIRED},
    'e5-alpine-crossing-oberstdorf-meran': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier', 'permanent_snow'],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source were catalogue-audited on 11 December 2026 and are included.'),
    },
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit was run on '
            '11 December 2026, including explicit zero-feature results.'),
    } for region in FLORIDA_ICE_AGE_TRAILS},
    **{region: {
        'permanentIce': True,
        'requiredPermanentIce': [],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source are included; the mandatory edition audit was run on '
            '11 December 2026, including explicit zero-feature results.'),
    } for region in THREE_MAJOR_TRAILS},
    'tour-monte-rosa': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier', 'permanent_snow'],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source were catalogue-audited on 11 December 2026 and are included.'),
    },
    'walkers-haute-route': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier', 'permanent_snow'],
        'permanentIceSourceNote': (
            'Glacier and permanent-snow polygons in the locked OpenStreetMap '
            'source were catalogue-audited on 10 December 2026 and are included.'),
    },
    'rwenzori-mountains': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The audited map includes fifty-three glacier polygons from the '
            'CC BY 4.0 Hinzmann et al. '
            '2021/2022 high-resolution Rwenzori inventory are included. This '
            'scientific inventory replaces stale OpenStreetMap outlines for '
            'vanished glaciers on Mounts Speke, Gessi and Emin.'),
    },
    'cordillera-real-condoriri-huayna-potosi': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The audited map includes one hundred ninety-eight glacier '
            'polygons intersecting this map from the CC BY 4.0 '
            'Pacheco-Ferrada and Seehaus '
            'Bolivian Tropical Andes inventory for 2024. The scientific '
            'inventory replaces older OpenStreetMap glacier outlines.'),
    },
    'lechweg': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier', 'permanent_snow'],
        'permanentIceSourceNote': (
            'The 10 December 2026 locked-source audit includes nine glacier '
            'polygons and one permanent snowfield: Vorderseeferner, Rote Wand '
            'Gletscher, Trittferner, Pazielferner, Hochgletscher, '
            'Braunarlspitz Gletscher and unnamed OSM ways 98885319, '
            '256612690, 627791458 and 1490249739.'),
    },
    'slovenian-mountain-trail-2-ljubno-kranjska-gora': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceExcludedOSMIds': [454008114],
        'permanentIceSourceNote': (
            'The 10 December 2026 locked-source audit includes Ledenik pod '
            'Skuto (OSM way 172825625). It excludes the stale Triglavski '
            'ledenik polygon (OSM way 454008114): the last visible ice '
            'melted in October 2026 after 80 years of monitoring.'),
    },
    'slovenian-mountain-trail-3-kranjska-gora-debeli-rtic': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceExcludedOSMIds': [454008114],
        'permanentIceSourceNote': (
            'The 10 December 2026 locked-source audit includes the unnamed '
            'permanent-ice polygon below Vevnica in the Fusine-Mangart group '
            '(OSM way 30339742), sourced from Regione Friuli Venezia Giulia. '
            'It excludes the stale Triglavski ledenik polygon (OSM way '
            '454008114), whose last visible ice melted in October 2026.'),
    },
    'gr6-6-saint-saturnin-les-apt-saint-paul-sur-ubaye': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The 10 December 2026 locked-source audit includes three named '
            'Ubaye glacier polygons: Glaciers de Marinet (OSM way '
            '251512013), Glaciers de Chauvet (OSM way 251512016) and the '
            'rock glacier Glacier de la Blanche (OSM way 1320343962).'),
    },
    **{region: dict(_ALPINE_ICE) for region in (
        'alta-via-1', 'alta-via-2', 'gr10-gr11-pyrenees',
        'gr15-sendero-prepirenaico', 'gr52-traversee-du-mercantour',
        'gr54-oisans-ecrins', 'gr58-tour-du-queyras', 'gr738-belledonne',
        'gr5-1-saint-gingolph-les-houches', 'gr5-2-les-houches-tignes',
        'gr5-3-tignes-briancon', 'gr5-4-briancon-saint-etienne-de-tinee',
        'gr5-5-saint-etienne-de-tinee-nice',
        'sentiero-italia-13-aosta-piedmont',
        'sentiero-italia-14-piedmont-west',
        'sentiero-italia-15-piedmont-lombardy',
        'sentiero-italia-16-lombardy-west',
        'sentiero-italia-17-lombardy-east',
        'sentiero-italia-18-trentino',
        'sentiero-italia-19-trentino-veneto',
        'sentiero-italia-20-veneto-friuli',
        'sentiero-italia-21-friuli-julian',
    )},
    **{region: {
        **_ALPINE_ICE, 'requiredPermanentIce': ['glacier', 'permanent_snow']}
       for region in (
           'sentiero-italia-16-lombardy-west',
           'sentiero-italia-17-lombardy-east',
           'sentiero-italia-18-trentino',
       )},
    **{region: dict(_NORTH_AMERICAN_ICE) for region in (
        'john-muir-trail',
        'pacific-crest-trail-3-walker-tuolumne',
        'pacific-crest-trail-4-tuolumne-donner',
        'pacific-crest-trail-5-donner-burney',
        'pacific-crest-trail-7-ashland-willamette',
        'pacific-crest-trail-8-willamette-cascade-locks',
        'pacific-crest-trail-9-cascade-locks-snoqualmie',
        'pacific-crest-trail-10-snoqualmie-canada-border',
        'pacific-northwest-trail-4-ross-lake-deception-pass',
        'pacific-northwest-trail-5-deception-pass-cape-alava',
    )},
    'pacific-crest-trail-10-snoqualmie-canada-border': {
        **_NORTH_AMERICAN_ICE, 'requiredPermanentIce': ['glacier', 'permanent_snow']},
    'pacific-northwest-trail-5-deception-pass-cape-alava': {
        **_NORTH_AMERICAN_ICE, 'requiredPermanentIce': ['glacier', 'permanent_snow']},
    'durmitor': {
        'permanentIce': True, 'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Debeli Namet is retained as a glacier after the 9 December 2026 '
            'catalogue audit; current research identifies it as Montenegro’s '
            'active glacier.'),
    },
    'peaks-of-the-balkans': {
        'permanentIce': True, 'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The mapped Prokletije permanent-ice polygon was retained after '
            'the 9 December 2026 catalogue audit and comparison with published '
            'research on the range’s small glaciers and firn ice.'),
    },
    'high-atlas-toubkal': {
        'permanentIce': True, 'requiredPermanentIce': ['permanent_snow'],
        'glaciersAsSnowfields': True,
        'permanentIceSourceNote': (
            'The locked OSM polygons are rendered as permanent snowfields, not '
            'glaciers: the 9 December 2026 audit found research confirming '
            'late-lying High Atlas snowpatches but no present-day glaciers.'),
    },
    'quebrada-de-humahuaca': {
        'permanentIce': True, 'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Mapped glacier polygons were retained after the 9 December 2026 '
            'audit against Argentina’s official National Glacier Inventory.'),
    },
    'tiger-leaping-gorge': {
        'permanentIce': True, 'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'Mapped glacier polygons on the Jade Dragon and Haba Snow Mountain '
            'massifs were retained in the 9 December 2026 catalogue audit.'),
    },
    'via-dinarica-white-5-sutjeska-prokletije': {
        'permanentIce': True, 'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The 21 December 2026 source audit retained Debeli Namet on '
            'Durmitor (OSM way 236073968). Current and peer-reviewed '
            'glaciological research identifies it as a surviving small '
            'glacier or microglacier in Montenegro.'),
    },
    'torres-del-paine-w-trek': {
        'permanentIce': True, 'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The 21 December 2026 audit retained 24 glacier polygons from '
            'the locked source, including Grey, Francés and Torres glaciers '
            'and the Southern Patagonian Ice Field. CONAF identifies Grey '
            'Glacier as a principal destination on the W route.'),
    },
    'torres-del-paine-o-circuit': {
        'permanentIce': True, 'requiredPermanentIce': ['glacier'],
        'permanentIceSourceNote': (
            'The 21 December 2026 audit retained 28 glacier polygons from '
            'the locked source, including Grey, Los Perros, Francés and '
            'Torres glaciers and the Southern Patagonian Ice Field. CONAF '
            'records the park’s glacier systems and the O circuit landmarks.'),
    },
    'picos-de-europa': {
        'permanentIce': False, 'permanentIceExcludedOSMIds': [1201814787],
        'permanentIceSourceNote': (
            'El Neverón (OSM way 1201814787) was reviewed on 9 December 2026 '
            'and excluded: it represents remnant seasonal ice patches rather '
            'than a confirmed perennial glacier or permanent snowfield.'),
    },
    'camino-lebaniego-vadiniense': {
        'permanentIce': False, 'permanentIceExcludedOSMIds': [1201814787],
        'permanentIceSourceNote': (
            'El Neverón (OSM way 1201814787) was reviewed on 9 December 2026 '
            'and excluded: it represents remnant seasonal ice patches rather '
            'than a confirmed perennial glacier or permanent snowfield.'),
    },
    'sentiero-italia-5-campania': {
        'permanentIce': False,
        'permanentIceExcludedOSMIds': [655776299, 1063690197],
        'permanentIceSourceNote': (
            'The 9 December 2026 source audit excluded Nevaio di Costa di '
            'Salvagnolo and Neviere: the former is a seasonal snow hollow '
            'rather than a confirmed present-day glacier, while the latter '
            'is an historic snow-storage locality in the Monti Picentini.'),
    },
    'sentiero-italia-10-umbria-marche': {
        'permanentIce': False,
        'permanentIceExcludedOSMIds': [1237574444],
        'permanentIceSourceNote': (
            'The unlabelled OSM glacier polygon near Monte Nerone was '
            'excluded in the 9 December 2026 audit. The Italian Glacier '
            'Inventory and current glaciological surveys identify Calderone '
            'in Abruzzo as the only surviving Apennine glacier.'),
    },
    'sentiero-italia-8-abruzzo-lazio': {
        'permanentIce': True,
        'requiredPermanentIce': ['glacier'],
        'permanentIceExcludedOSMIds': [1066223941],
        'permanentIceSourceNote': (
            'The Calderone glacial body is retained from the locked source '
            'after comparison with the Italian Glacier Inventory and the '
            '2025 national glaciological survey. The unrelated Conca del '
            'Sambuco polygon (OSM way 1066223941) was excluded.'),
    },
}
REGIONS = ('ireland', 'england-wales', 'scotland', 'sierra-nevada', 'pyrenees', 'dolomites', 'faroe-islands','norway-south','norway-central','norway-north', 'balearic-islands', 'corsica', 'sardinia', 'sicily', 'crete', 'cyprus', 'malta', 'canary-islands', 'madeira') + ALPS_REGIONS + US_PARK_REGIONS + ('picos-de-europa', 'high-tatras') + CANADIAN_ROCKIES_REGIONS + ICELAND_PATAGONIA_REGIONS + NEPAL_REGIONS + EUROPEAN_WALKING_REGIONS + ('amalfi-bay-of-naples',) + WORLDWIDE_TREKKING_REGIONS + COAST_AND_ATLAS_REGIONS + ('camino-portugues', 'camino-del-norte', 'camino-primitivo', 'azores') + BALKANS_REGIONS + EIGHT_MAP_RELEASE_REGIONS + NINE_MAP_RELEASE_REGIONS + FIVE_MAP_RELEASE_REGIONS + NEXT_WALKING_MAPS + WORLDWIDE_WALKING_BATCH + MEDITERRANEAN_ISLANDS_BATCH + WESTERN_EUROPE_WALKING + BALKANS_EASTERN_EUROPE + US_PARK_WALKING + NORDIC_ATLANTIC_WALKING + CAMINO_SANABRES + APPALACHIAN_TRAIL + PACIFIC_CREST_TRAIL + JOHN_MUIR_TRAIL + VIA_FRANCIGENA + IBERIAN_CAMINO_EXPANSION + PILGRIMAGE_AND_AREA_MAPS + UK_IRELAND_NATIONAL_PARKS + UK_IRELAND_TRAILS + BRITISH_LONG_ROUTES + IRELAND_UK_TRAIL_TRANCHE + UK_IRELAND_NEXT_TRAILS + UK_IRELAND_ROUTE_EXPANSION + EUROPE_COMPACT_ROUTES + EUROPE_ROADMAP_ROUTES + NEXT_ROUTE_PROGRAMME + NEXT_ROUTE_WAVE + ACATENANGO_RELEASE + NORTH_AMERICAN_ROUTE_WAVE + WORLDWIDE_ROUTE_WAVE + NEXT_WORLDWIDE_ROUTE_WAVE + REGIONAL_MAPS_FIRST_SIX_NEW + REGIONAL_MAPS_SECOND_SIX_NEW + WORLDWIDE_FAMOUS_TRAILS + WORLDWIDE_TRAILS_7_14 + FAMOUS_COMPLEX_NINE + FLORIDA_ICE_AGE_TRAILS + THREE_MAJOR_TRAILS + TRANSCAUCASIAN_TRAIL + OCEANIA_TRAILS + tuple(region for region in PENDING_POLYLINE_TRAILS if region != 'abel-tasman-coast-track') + GERMAN_PYRENEES_TRAILS + FRENCH_GRS + SPANISH_GRS + GR_PRIORITY_ROUTES + NEXT_GR_ROUTES + ITALIAN_ROUTE_TRAILS + SENTIERO_ITALIA + NEXT_EUROPEAN_ROUTES + GLOBAL_GAP_MAPS + PILGRIMAGE_ROUTES_2026


def clips_to_coverage(edition):
    return edition.get('routeCorridor') or edition.get('clipToCoverage')

def profile(region='ireland'):
    if region not in REGIONS:
        raise ValueError('Unknown region: ' + region)
    edition = json.loads((ROOT/'regions'/region/'region.json').read_text())
    edition.update(copy.deepcopy(PERMANENT_ICE_POLICIES.get(region, {})))
    if region in NEXT_EUROPEAN_ROUTES:
        edition['requireSummitFeatures'] = (
            region in NEXT_EUROPEAN_SUMMIT_REQUIRED)
    if region in GLOBAL_GAP_MAPS:
        edition['requireSummitFeatures'] = (
            region in GLOBAL_GAP_SUMMIT_REQUIRED)
    if region in PILGRIMAGE_ROUTES_2026:
        edition['requireSummitFeatures'] = (
            region in PILGRIMAGE_ROUTES_2026_SUMMIT_REQUIRED)
    if region in WORLDWIDE_FAMOUS_TRAILS:
        edition['requireSummitFeatures'] = True
    if region in NORTH_AMERICAN_ROUTE_WAVE:
        edition['requireSummitFeatures'] = edition.get('requireSummitFeatures', False)
    if region in WORLDWIDE_ROUTE_WAVE:
        edition['requireSummitFeatures'] = edition.get('requireSummitFeatures', False)
    if region in NEXT_WORLDWIDE_ROUTE_WAVE:
        edition['requireSummitFeatures'] = edition.get('requireSummitFeatures', False)
    if region in REGIONAL_MAPS_FIRST_SIX_NEW:
        edition['requireSummitFeatures'] = edition.get('requireSummitFeatures', True)
    if region in REGIONAL_MAPS_SECOND_SIX_NEW:
        edition['requireSummitFeatures'] = edition.get('requireSummitFeatures', True)
    if region in FAMOUS_COMPLEX_NINE:
        edition['requireSummitFeatures'] = True
    if region in THREE_MAJOR_TRAILS:
        edition['requireSummitFeatures'] = True
    if region in PIETERPAD:
        # The very flat northern section can legitimately contain no 100 m
        # index contour even though ordinary contours and DEM are present.
        edition['requireIndexContours'] = False
    return edition

def region_path(region, name):
    if region not in REGIONS:
        raise ValueError('Unknown region: ' + region)
    return ROOT/name if region == 'ireland' else ROOT/'regions'/region/name

def route_overlay_id(edition):
    return edition.get('routeOverlayId', 'camino-route')


def has_route_overlay(edition):
    return edition.get('routeCorridor') or edition.get('routeOverlay')


def add_ireland_national_trails(style):
    overlay = json.loads((ROOT / 'national-trails.geojson').read_text())
    style['sources']['national-trails'] = {
        'type': 'geojson',
        'data': overlay,
        'attribution': 'Sport Ireland, CC BY 4.0 · © OpenStreetMap contributors, ODbL',
    }
    line_width = ['interpolate', ['linear'], ['zoom'], 5, 0.7, 8, 1.5, 14, 4.2]
    casing_width = ['interpolate', ['linear'], ['zoom'], 5, 1.5, 8, 2.8, 14, 7.0]
    layers = [
        {
            'id': 'national-trails-casing', 'type': 'line', 'source': 'national-trails',
            'minzoom': 5,
            'layout': {'line-cap': 'round', 'line-join': 'round'},
            'paint': {'line-color': '#f7f3ea', 'line-width': casing_width,
                      'line-opacity': 0.94},
        },
        {
            'id': 'national-trails', 'type': 'line', 'source': 'national-trails',
            'minzoom': 5,
            'layout': {'line-cap': 'round', 'line-join': 'round'},
            'paint': {'line-color': '#743b83', 'line-width': line_width,
                      'line-opacity': 0.94},
        },
        {
            'id': 'national-trail-labels', 'type': 'symbol', 'source': 'national-trails',
            'minzoom': 8,
            'layout': {
                'symbol-placement': 'line', 'symbol-spacing': 650,
                'text-field': ['get', 'name'], 'text-font': ['Open Sans Semibold'],
                'text-size': ['interpolate', ['linear'], ['zoom'], 8, 9.5, 14, 12],
                'text-max-angle': 35, 'text-padding': 3,
            },
            'paint': {
                'text-color': '#59275f', 'text-halo-color': '#f7f3ea',
                'text-halo-width': 1.5, 'text-halo-blur': 0.5,
            },
        },
    ]
    index = next(i for i, layer in enumerate(style['layers']) if layer['id'] == 'road-labels')
    style['layers'][index:index] = layers
    return style


def coverage_notice(edition):
    if edition.get('routeCorridor'):
        credit = edition['boundaryAttribution']
        return f"Route alignment: {credit}. Route source and coverage buffer: see provenance/boundary-source.json."
    if edition.get('clipToCoverage'):
        return 'Map coverage outline: OpenBareMap. See provenance/boundary-source.json.'
    return 'National park boundary: Fuente: Organismo Autónomo Parques Nacionales (MITECO/OAPN), CC BY 4.0. Boundary source and calculated 25 km buffer: see provenance/boundary-source.json.'

def basemap_attribution(edition):
    text = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
    note = edition.get('permanentIceSourceNote')
    return text + (' · ' + note if note else '')

def active_map(region='ireland'):
    selected=json.loads(region_path(region, 'active-map.json').read_text())
    for item in selected['datasets'].values():
        target=ROOT/item['path'];manifest=target.with_name(target.name+'.parts.json')
        if not target.exists() and manifest.exists():
            from restore_map_parts import restore
            restore(manifest)
    return selected

def region_style(region='ireland'):
    style = json.loads((ROOT/'style/openbaremap.json').read_text())
    if region == 'ireland':
        return add_ireland_national_trails(style)
    p = profile(region)
    if p.get('terrainAttribution'):style['sources']['hillshade']['attribution']=p['terrainAttribution']
    style['name'] = p['name'] + ' ' + p['mapVersion']
    style['center'] = p['destinations']['island'][:2]
    style['zoom'] = p['destinations']['island'][2]
    style['sources']['coast']['bounds'] = p.get('coastContextBounds',p['bounds'])
    del style['sources']['townlands']
    grid = style['sources'].pop('irish-grid')
    style['sources'][p['gridSource']] = grid
    style['layers'] = [layer for layer in style['layers'] if layer.get('source') != 'townlands']
    def translate(value):
        if isinstance(value, list):
            return [translate(item) for item in value]
        if isinstance(value, dict):
            return {key: translate(item) for key,item in value.items()}
        return 'name_'+p.get('nativeLanguage','cy') if value == 'name_ga' else value
    style = translate(style)
    for layer in style['layers']:
        if layer.get('source') == 'irish-grid':
            layer['source'] = p['gridSource']
            layer['id'] = layer['id'].replace('irish-grid', p['gridSource'])
        # England/Wales constituent-country boundaries use OSM admin_level 4.
        if layer['id'] == 'administrative-boundaries':
            layer['filter'] = ['in', ['to-string', ['get','admin_level']], ['literal',['2','4']]]
    if 'minorWaterwayMinzoom' in p:
        index=next(i for i,layer in enumerate(style['layers']) if layer['id']=='waterway')
        major=style['layers'][index];minor=copy.deepcopy(major)
        major['filter']=['in',['get','class'],['literal',['river','canal']]]
        minor.update(id='waterway-minor',minzoom=p['minorWaterwayMinzoom'],filter=['!',major['filter']])
        style['layers'].insert(index+1,minor)
    if p.get('permanentIce'):
        if p.get('permanentIceSourceNote'):
            style['sources']['basemap']['attribution'] = basemap_attribution(p)
        landcover = next(layer for layer in style['layers'] if layer['id'] == 'landcover')
        landcover['filter'][1][2][1].extend(PERMANENT_ICE)
        index = next(i for i, layer in enumerate(style['layers']) if layer['id'] == 'cliffs-base')
        style['layers'][index:index] = [
            {'id': kind, 'type': 'fill', 'source': 'basemap', 'source-layer': p.get('permanentIceLayer', 'landcover'),
             'filter': ['==', ['get', 'class'], kind],
             'paint': {'fill-color': color, 'fill-outline-color': outline, 'fill-opacity': 0.82}}
            for kind, (_, color, outline, _) in PERMANENT_ICE.items()
            if kind != 'glacier' or not p.get('glaciersAsSnowfields')
        ]
    if p.get('coverageBoundary') or p.get('boundaryPreview'):
        for name in ('park-boundary','coverage','coverage-mask'):
            style['sources'][name]={'type':'geojson','data':json.loads(region_path(region,name+'.geojson').read_text()),'attribution':p.get('boundaryAttribution','Fuente: Organismo Autónomo Parques Nacionales · CC BY 4.0')}
        # Hide rectangular tile padding so the preview follows the actual buffer.
        style['layers'].append({'id':'coverage-mask','type':'fill','source':'coverage-mask','paint':{'fill-color':'#f5f3ec','fill-antialias':False}})
        if not has_route_overlay(p) and not p.get('clipToCoverage'):
            style['layers'].append({'id':'park-boundary','type':'line','source':'park-boundary','paint':{'line-color':'#8c278b','line-width':2.5,'line-opacity':0.95}})
        style['layers'].append({'id':'coverage-boundary','type':'line','source':'coverage','paint':{'line-color':'#444444','line-width':2,'line-dasharray':[4,3]}})
    if has_route_overlay(p):
        overlay = route_overlay_id(p)
        style['sources'][overlay]={'type':'geojson','data':json.loads(region_path(region,overlay+'.geojson').read_text()),'attribution':p['boundaryAttribution']}
        route_layer={'id':overlay,'type':'line','source':overlay,'paint':{'line-color':'#743b83','line-width':['interpolate',['linear'],['zoom'],6,1.2,14,3.3],'line-opacity':0.88}}
        if p.get('routeConnectionStyle'):
            route_layer['filter']=['!=',['get','class'],'connection']
        style['layers'].append(route_layer)
        if p.get('routeConnectionStyle'):
            style['layers'].append({
                'id': overlay + '-connections', 'type': 'line', 'source': overlay,
                'filter': ['==', ['get','class'], 'connection'],
                'paint': {
                    'line-color': '#c05a32',
                    'line-width': ['interpolate',['linear'],['zoom'],6,1.0,14,3.0],
                    'line-opacity': 0.9, 'line-dasharray': [2, 2],
                },
            })
    return style

def provenance_files(region='ireland'):
    edition = profile(region)
    route = [region_path(region,route_overlay_id(edition)+'.geojson')] if has_route_overlay(edition) else []
    ireland_trails = ([ROOT / name for name in (
        'national-trails.geojson', 'national-trails-sources.json',
        'national-trails-summary.json',
    )] if region == 'ireland' else [])
    return ([region_path(region,'copernicus-license.pdf')] if region_path(region,'copernicus-license.pdf').exists() else []) + [region_path(region, name) for name in ('active-map.json','sources.lock.json','terrain-sources.lock.json')] + [ROOT/name for name in ('coast-sources.lock.json','legacy-assets.lock.json','viewer-assets.lock.json','assets/sprites.lock.json','config/transport-style.json')] + ([region_path(region,name) for name in ('boundary-source.json','park-boundary.geojson','coverage.geojson','coverage-mask.geojson')] if profile(region).get('coverageBoundary') else []) + route + ireland_trails + ([region_path(region,'grid-provenance.json'),region_path(region,'python-runtime.json')] if region!='ireland' else [])


def process_script(region='ireland'):
    profile(region)
    script=(ROOT/'config/process.lua').read_text()
    if region=='ireland':return script
    language=profile(region).get('nativeLanguage','cy')
    return script.replace('name:ga','name:'+language).replace('name_ga','name_'+language).replace('"tracktype", "access"','"tracktype", "designation", "bicycle", "horse", "sac_scale", "trail_visibility", "access"')


def garmin_work(region='ireland'):
    profile(region)
    import hashlib,os,tempfile
    if region=='ireland' and not os.environ.get('OPENBAREMAP_BUILD_ROOT'):return ROOT/'garmin/work'
    cache=Path(os.environ.get('OPENBAREMAP_BUILD_ROOT',tempfile.gettempdir()))
    identity=hashlib.sha256(str(ROOT).encode()).hexdigest()[:12]
    return cache/'OpenBareMap-builds'/identity/region/'garmin'


def accepted_ireland_baseline():
    """Keep shared/mobile preservation pins while selecting the accepted native release."""
    baseline = json.loads((ROOT/'regions/ireland/preservation-baseline.json').read_text())
    config = json.loads((ROOT/'garmin/config.json').read_text())
    revision = config.get('garminPackageRevision')
    manifest = ROOT/'garmin/releases'/str(revision)/'manifest.json'
    # A new compiler configuration is not an accepted release until promoted.
    if not manifest.exists():
        report=ROOT/'garmin/build-report.json'
        if report.exists():
            accepted=json.loads(report.read_text()).get('garminPackageRevision')
            candidate=ROOT/'garmin/releases'/str(accepted)/'manifest.json'
            if candidate.exists():revision=accepted;manifest=candidate
    if manifest.exists():
        released = json.loads(manifest.read_text())
        if released['garminPackageRevision'] != revision:
            raise ValueError('Wrong accepted Garmin preservation revision')
        baseline['files']['garmin/dist/OpenBareMap-Ireland.img'] = released['regions']['ireland']['sha256']
        baseline['garminPackageRevision'] = revision
    return baseline


def expected_basemap_layers(region='ireland'):
    required=set(json.loads((ROOT/'config/tilemaker.json').read_text())['layers'])
    optional=set(profile(region).get('optionalBasemapLayers',[]))
    if not optional.issubset(required):raise ValueError('Unknown optional basemap layer')
    return required-optional


def terrain_file(region,name):
    override=region_path(region,name)
    if override.exists():return override
    if region in ALPS_REGIONS:
        return ROOT/'regions/alps'/name
    if region in US_PARK_REGIONS:
        return ROOT/'regions/us-national-parks'/name
    if region in CANADIAN_ROCKIES_REGIONS:
        return ROOT/'regions/canadian-rockies'/name
    if region in WORLDWIDE_TREKKING_REGIONS + COAST_AND_ATLAS_REGIONS:
        return ROOT/'regions/worldwide-trekking'/name
    return ROOT/('viewer' if name.endswith('.html') else 'data')/name

def apply_terrain_notice(directory,region):
    import re
    notice=profile(region).get('terrainNotice')
    if notice:
        p=Path(directory)/'ATTRIBUTION.txt'
        p.write_text(re.sub(r'Elevation:[^\n]*',lambda m:notice,p.read_text()))

def terrain_html(regions):
    import re
    original=(ROOT/'viewer/terrain-attribution.html').read_text()
    overrides=[terrain_file(r,'terrain-attribution.html') for r in regions if terrain_file(r,'terrain-attribution.html')!=ROOT/'viewer/terrain-attribution.html']
    if len(regions)==1 and overrides:return overrides[0].read_text()
    for p in dict.fromkeys(overrides):
        body=re.search(r'<body[^>]*>(.*?)</body>',p.read_text(),re.S).group(1)
        section='<section>'+body+'</section>'
        if '</body>' in original:original=original.replace('</body>',section+'</body>')
        elif '</html>' in original:original=original.replace('</html>',section+'</html>')
        else:original+=section
    return original
