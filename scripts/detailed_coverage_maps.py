#!/usr/bin/env python3
"""Generate contextual SVGs for OpenBareMap area pages."""

from html import escape
from functools import lru_cache
import json
import math
import re

from shapely.geometry import box, shape
from shapely.ops import linemerge, unary_union

from openbaremap import ROOT, digest
from regions import (ACATENANGO_RELEASE, BRITISH_LONG_ROUTES, EUROPE_COMPACT_ROUTES, EUROPE_ROADMAP_ROUTES,
                     FRENCH_GRS, GERMAN_PYRENEES_TRAILS,
                     GLOBAL_GAP_MAPS,
                     GR_PRIORITY_ROUTES, NEXT_GR_ROUTES, SPANISH_GRS,
                     IRELAND_UK_TRAIL_TRANCHE, UK_IRELAND_NEXT_TRAILS,
                     UK_IRELAND_ROUTE_EXPANSION,
                     ITALIAN_ROUTE_TRAILS, SENTIERO_ITALIA,
                     NEXT_EUROPEAN_ROUTES, NEXT_ROUTE_PROGRAMME, NEXT_ROUTE_WAVE,
                     NORTH_AMERICAN_ROUTE_WAVE, WORLDWIDE_ROUTE_WAVE,
                     NEXT_WORLDWIDE_ROUTE_WAVE_STANDALONE,
                     BENTON_MACKAYE_TRAIL, MOUNTAINS_TO_SEA_TRAIL,
                     NEXT_WORLDWIDE_REGIONAL_MAPS,
                     REGIONAL_MAPS_FIRST_SIX_NEW,
                     REGIONAL_MAPS_SECOND_SIX_NEW,
                     NORDIC_ATLANTIC_WALKING, OCEANIA_TRAILS,
                     PENDING_POLYLINE_TRAILS, TRANSCAUCASIAN_TRAIL, UK_IRELAND_NATIONAL_PARKS,
                     UK_IRELAND_TRAILS, US_PARK_WALKING,
                     WORLDWIDE_FAMOUS_TRAILS, WORLDWIDE_TRAILS_7_14,
                     FAMOUS_COMPLEX_NINE, FLORIDA_ICE_AGE_TRAILS,
                     THREE_MAJOR_TRAILS, PILGRIMAGE_ROUTES_2026, profile)


COUNTRY_BOUNDARIES = ROOT / 'assets/natural-earth-admin-0-boundaries.geojson'
NICE_SCALE_KM = (.5, 1, 2, 5, 10, 20, 30, 50, 100, 200, 300, 500)


SPECS = {
    'central-kungsleden': {
        'labels': [('saltoluokta', 12, 4), ('aktse', 12, 8), ('kvikkjokk', 12, 10),
                   ('vuonatjviken', 12, 1), ('jakkvik', 12, 12), ('adolfstrom', -132, 20),
                   ('ammarnas', 12, 26)],
        'road_refs': ('95',), 'scale': 30, 'reviewed_trail': 'Kungsleden',
    },
    'southern-kungsleden': {
        'labels': [('hemavan', -26, 28), ('viterskalet', -120, -9), ('tarnasjo', -43, -15),
                   ('aigert', -40, 26), ('ammarnas', 12, -9)],
        'road_refs': ('E12',), 'scale': 10, 'reviewed_trail': 'Kungsleden',
    },
    'sarek-padjelanta': {
        'labels': [('ritsem', 11, -9), ('kisuris', -74, -12), ('arasluokta', -113, -10),
                   ('staloluokta', -131, 18), ('sarek', 12, -11), ('skierffe', 12, 14), ('kvikkjokk', 12, 19)],
        'road_refs': (), 'scale': 15, 'reviewed_trail': 'Padjelantaleden',
    },
    'oulanka-karhunkierros': {
        'labels': [('hautajarvi', 12, -12), ('oulanka', -163, -11), ('juuma', 12, -9),
                   ('ruka', -67, 25), ('saarua', 12, -9)],
        'label_text': {'hautajarvi': 'Hautajärvi', 'oulanka': 'Oulanka Visitor Centre'},
        'road_refs': ('5', '950'), 'river_names': ('Oulankajoki', 'Kitkajoki'),
        'scale': 10, 'reviewed_trail': 'Karhunkierros',
    },
    'east-iceland-viknaslodir': {
        'labels': [('storurd', -79, -16), ('borgarfjordur', -159, 33), ('brunavik', 12, -10),
                   ('husavik', 12, 6), ('seydisfjordur', 12, 12)],
        'label_text': {'borgarfjordur': 'Borgarfjörður Eystri'},
        'road_refs': ('93', '94'), 'scale': 10,
    },
    'trollaskagi': {
        'labels': [('hofsos', -73, 24), ('holar', -65, 16), ('siglufjordur', -108, -12),
                   ('hedinsfjordur', -159, 24), ('olafsfjordur', 12, -8), ('dalvik', 12, 16)],
        'road_refs': ('76', '82'), 'scale': 10,
    },
    'greenland-arctic-circle-trail': {
        'labels': [('sisimiut', 12, -15), ('itinneqq', -65, -12), ('kellyville', -115, -12),
                   ('kangerlussuaq', -100, 48)],
        'road_refs': (), 'scale': 20, 'reviewed_trail': 'Arctic Circle Trail',
    },
    'us-canyonlands-needles': {
        'labels': [('visitor-center', 12, -13), ('campground', 16, 29),
                   ('elephant-hill', -238, -11), ('chesler', -145, 22), ('druid', 12, 24),
                   ('confluence', -49, -19), ('newspaper', -117, -14)],
        'road_refs': ('SR 211', 'CR 1291'), 'river_names': ('Colorado River', 'Green River'), 'scale': 10,
    },
    'us-capitol-reef': {
        'labels': [('torrey', -80, 20), ('fruita', -15, -20), ('cathedral', 12, -12),
                   ('hickman', 12, 15), ('capitol-gorge', 12, 15), ('strike-valley', 12, -12),
                   ('burr-trail', 12, 20), ('halls-creek', -193, 22)],
        'label_text': {'hickman': 'Hickman Bridge', 'capitol-gorge': 'Capitol Gorge',
                       'burr-trail': 'Burr Trail'},
        'road_refs': ('SR 24',), 'road_names': ('Capitol Reef Scenic Drive', 'Burr Trail Road', 'Notom-Bullfrog Road'),
        'river_names': ('Fremont River', 'Sulphur Creek'), 'scale': 15,
    },
    'us-big-bend': {
        'labels': [('study-butte', -90, -15), ('panther', 12, -12), ('chisos', 57, -13),
                   ('emory', 12, 13), ('south-rim', -118, 22), ('santa-elena', -165, 29),
                   ('rio-grande', 12, 15), ('persimmon', 12, -13)],
        'label_text': {'santa-elena': 'Santa Elena Canyon'},
        'road_refs': ('TX 118', 'TX-118', 'US 385', 'US-385'),
        'road_names': ('Ross Maxwell Scenic Drive', 'Chisos Basin Road'), 'river_names': ('Rio Grande',),
        'scale': 15,
    },
    'us-guadalupe-mountains': {
        'labels': [('pine-springs', 12, 21), ('peak', -181, 28), ('bowl', 12, -14),
                   ('mckittrick', 12, -12), ('dog-canyon', -142, 22), ('salt-basin', -185, 20),
                   ('slaughter', -149, -12)],
        'label_text': {'pine-springs': 'Pine Springs', 'mckittrick': 'McKittrick Canyon',
                       'dog-canyon': 'Dog Canyon', 'salt-basin': 'Salt Basin Dunes',
                       'slaughter': 'Slaughter Canyon'},
        'road_refs': ('US 62', 'US 180', 'US-62', 'US-180', 'NM 137'), 'scale': 10,
    },
    'us-isle-royale': {
        'labels': [('windigo', -120, 26), ('desor', -89, -12), ('hatchet', 12, 23),
                   ('chickenbone', -15, 28), ('mccargoe', -175, -8),
                   ('rock-harbor', -102, 24), ('lookout', -81, -15)],
        'label_text': {'windigo': 'Windigo / Ozaagaateng', 'hatchet': 'Hatchet Lake',
                       'chickenbone': 'Chickenbone Lake', 'mccargoe': 'McCargoe Cove',
                       'rock-harbor': 'Rock Harbor'},
        'road_refs': (), 'lake_relation': 4039486, 'scale': 10,
    },
    'us-denali-park-road': {
        'labels': [('healy', 12, -12), ('visitor-center', -35, 33), ('horseshoe', -5, -12),
                   ('mount-healy', -240, -48), ('mountain-vista', -11, 39), ('savage', -86, -15),
                   ('sanctuary', -174, 28), ('teklanika', -105, 23), ('east-fork', -104, -13)],
        'label_text': {'visitor-center': 'Denali Visitor Center', 'savage': 'Savage River',
                       'sanctuary': 'Sanctuary River', 'teklanika': 'Teklanika River'},
        'road_refs': ('AK 3', 'AK-3'), 'road_names': ('Denali Park Road', 'George Parks Highway'),
        'river_names': ('Nenana River', 'Savage River', 'Teklanika River', 'East Fork Toklat River'), 'scale': 15,
    },
    'via-dinarica-bosnia': {
        'labels': [('blidinje', 10, -13), ('cvrsnica', -49, 25), ('konjic', -37, -15),
                   ('prenj', -73, 21), ('lukomir', 12, 21), ('bjelasnica', 11, -16),
                   ('kalinovik', -45, 28), ('tjentiste', -99, -13)],
        'label_text': {'prenj': 'Prenj'},
        'road_refs': ('M17', 'M-17', 'M18', 'M-18', 'R435', 'R-435'),
        'river_names': ('Neretva', 'Rakitnica', 'Sutjeska'), 'scale': 20,
    },
    'velebit-paklenica': {
        'labels': [('senj', 10, -13), ('zavizan', -110, -12), ('alan', 12, 12),
                   ('baske-ostarije', -76, 26), ('gospić', 11, -13),
                   ('vaganski-vrh', 12, -12), ('starigrad', -86, 23)],
        'road_refs': ('D8', 'D 8', 'D25', 'D 25', 'D50', 'D 50', 'A1'),
        'river_names': ('Lika', 'Novčica'), 'scale': 15,
    },
    'llogara-karaburun': {
        'labels': [('vlore', 11, -12), ('karaburun', -126, -19), ('orikum', 11, -8),
                   ('dukati', 11, -11), ('llogara', -119, -9), ('cika', 10, -11), ('dhermi', -30, 30)],
        'label_text': {'karaburun': 'Karaburun'},
        'road_refs': ('SH8', 'SH 8', 'A2', 'A 2'), 'river_names': ('Shushicë', 'Vjosë'), 'scale': 5,
    },
    'kackar-mountains': {
        'labels': [('camlihemsin', 10, -15), ('ayder', -71, -9), ('yukari-kavrun', -140, -8),
                   ('kackar', -127, 21), ('olgunlar', 12, -9), ('yusufeli', -96, 32),
                   ('deniz-golu', 11, 25)],
        'road_refs': ('D010', 'D 010', 'D925', 'D 925', 'D050', 'D 050'),
        'river_names': ('Fırtına Deresi', 'Çoruh Nehri', 'Barhal Çayı'), 'scale': 10,
    },
    'pirin': {
        'labels': [('razlog', -79, -12), ('bansko', 10, -10), ('dobrinishte', 10, 20),
                   ('yavorov', -132, -12), ('koncheto', -110, 0), ('vihren', -80, 20),
                   ('demyanitsa', 9, -15), ('bezbog', 12, 12), ('tevno', -114, 28), ('popovo', 11, 26)],
        'label_text': {'razlog': 'Razlog', 'bansko': 'Bansko', 'dobrinishte': 'Dobrinishte',
                       'yavorov': 'Yavorov Hut', 'koncheto': 'Koncheto', 'vihren': 'Vihren',
                       'demyanitsa': 'Demyanitsa Hut', 'bezbog': 'Bezbog Hut',
                       'tevno': 'Tevno Ezero', 'popovo': 'Popovo Lake'},
        'road_refs': ('19', '1', '108', '1903'), 'river_names': ('Места', 'Струма'), 'scale': 10,
    },
    'fagaras-mountains': {
        'labels': [('avrig', 12, -9), ('victoria', 12, -9), ('suru', -59, -17), ('negoiu', -72, 22),
                   ('balea', -46, -23), ('podragu', -70, 39), ('moldoveanu', 12, 7),
                   ('sambata', 12, -7), ('burnei', 13, 30)],
        'label_text': {'sambata': 'Valea Sâmbetei', 'burnei': 'Stâna lui Burnei'},
        'road_refs': ('DN1', 'DN 1', 'DN7C', 'DN 7C', 'E68', 'E 68'),
        'river_names': ('Olt', 'Râul Avrig', 'Argeș'), 'scale': 15,
    },
    'bucegi-piatra-craiului': {
        'labels': [('plaiul-foii', -53, -15), ('zarnesti', 12, -13), ('curmatura', -106, -13),
                   ('la-om', -47, 21), ('bran', 8, 24), ('omu', -53, -10),
                   ('busteni', 12, -12), ('padina', -67, 25), ('sinaia', 11, 20)],
        'label_text': {'curmatura': 'Curmătura'},
        'road_refs': ('DN1', 'DN 1', 'DN73', 'DN 73', 'DJ713', 'DJ 713'),
        'river_names': ('Prahova', 'Ialomița', 'Bârsa Mare'), 'scale': 10,
    },
    'via-transilvanica-terra-saxonum': {
        'labels': [('micasasa', -92, 28), ('axente-sever', 0, 27), ('medias', 4, -15),
                   ('bazna', -45, -16), ('biertan', 10, -14), ('malancrav', -73, 23),
                   ('sighisoara', -45, -15), ('saschiz', 10, 20), ('archita', -57, -29)],
        'route': 'regions/via-transilvanica-terra-saxonum/terra-saxonum-route.geojson',
        'route_label': 'Via Transilvanica', 'road_refs': ('DN14', 'DN 14', 'DN13', 'DN 13', 'E60', 'E 60'),
        'river_names': ('Târnava Mare', 'Târnava Mică'), 'scale': 15,
    },
    'camino-ingles': {
        'labels': [('ferrol', 10, -12), ('a-coruna', -87, -13), ('betanzos', 12, 0),
                   ('bruma', 12, 0), ('sigueiro', 12, -9), ('santiago', 12, 25)],
        'route': 'regions/camino-ingles/camino-route.geojson', 'route_label': 'Camino Inglés',
        'road_refs': ('AP-9', 'N-550', 'AC-542'),
        'river_names': ('Río Mero', 'Río Tambre'), 'scale': 10,
    },
    'camino-de-invierno': {
        'labels': [('ponferrada', -111, -18), ('las-medulas', -100, 26), ('o-barco', -118, 38),
                   ('quiroga', 12, -9), ('monforte', -68, 32), ('chantada', 8, -15),
                   ('a-laxe', 10, -14), ('ponte-ulla', 10, 10), ('santiago', 12, -8)],
        'route': 'regions/camino-de-invierno/camino-route.geojson', 'route_label': 'Camino de Invierno',
        'road_refs': ('N-120', 'N-536', 'N-540', 'N-525', 'AP-53'),
        'river_names': ('Río Sil', 'Río Miño', 'Río Ulla'), 'scale': 25,
    },
    'camino-sanabres': {
        'labels': [('granja', 10, -12), ('tabara', -62, 24), ('puebla', -116, 28),
                   ('lubian', 10, -12), ('a-gudina', -97, -12), ('laza', -48, 26),
                   ('verin', -61, 26), ('allariz', 10, -12), ('ourense', 10, -12),
                   ('a-laxe', 10, -13), ('santiago', 10, 23)],
        'route': 'regions/camino-sanabres/camino-route.geojson', 'route_label': 'Camino Sanabrés',
        'road_refs': ('A-52', 'A-6', 'N-525', 'N-631', 'OU-0102', 'OU-0515', 'AG-53', 'AP-53'),
        'river_names': ('Río Tera', 'Río Támega', 'Río Miño', 'Río Ulla'), 'scale': 25,
    },
    'appalachian-trail-1-springer-davenport': {
        'labels': [('amicalola', 12, 25), ('springer', 12, -12), ('neel-gap', 12, -12),
                   ('fontana', -92, 24), ('kuwohi', 12, -12), ('davenport', -132, 20)],
        'route': 'regions/appalachian-trail-1-springer-davenport/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('US 19', 'US 74', 'US 441', 'I 40', 'I-40'),
        'river_names': ('Little Tennessee River', 'Tuckasegee River'), 'scale': 25,
    },
    'appalachian-trail-2-davenport-damascus': {
        'labels': [('davenport', 12, 23), ('hot-springs', 12, -12), ('nolichucky', -111, 24),
                   ('erwin', 12, -12), ('roan', -91, 24), ('damascus', -105, -12)],
        'route': 'regions/appalachian-trail-2-davenport-damascus/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('I 26', 'I-26', 'US 19W', 'US 321'),
        'river_names': ('French Broad River', 'Nolichucky River', 'Watauga River'), 'scale': 25,
    },
    'appalachian-trail-3-damascus-daleville': {
        'labels': [('damascus', 12, 23), ('mount-rogers', 12, -12), ('pearisburg', -83, 24),
                   ('mcafee-knob', -145, -12), ('daleville', -95, 20)],
        'route': 'regions/appalachian-trail-3-damascus-daleville/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('I 81', 'I-81', 'US 460', 'VA 311'),
        'river_names': ('New River', 'James River'), 'scale': 25,
    },
    'appalachian-trail-4-daleville-harpers-ferry': {
        'labels': [('daleville', 12, 23), ('waynesboro', 12, -12), ('big-meadows', -94, 24),
                   ('front-royal', 12, -12), ('harpers-ferry', -112, 22)],
        'route': 'regions/appalachian-trail-4-daleville-harpers-ferry/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('I 64', 'I-64', 'I 66', 'I-66', 'US 340'),
        'road_names': ('Skyline Drive',),
        'river_names': ('James River', 'Shenandoah River', 'Potomac River'), 'scale': 30,
    },
    'appalachian-trail-5-harpers-ferry-delaware-water-gap': {
        'labels': [('harpers-ferry', 12, 22), ('boiling-springs', 12, -12), ('duncannon', -85, 23),
                   ('port-clinton', 12, -12), ('delaware-water-gap', -143, 23)],
        'route': 'regions/appalachian-trail-5-harpers-ferry-delaware-water-gap/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('I 81', 'I-81', 'I 78', 'I-78', 'US 30'),
        'river_names': ('Potomac River', 'Susquehanna River', 'Delaware River'), 'scale': 30,
    },
    'appalachian-trail-6-delaware-water-gap-north-adams': {
        'labels': [('delaware-water-gap', 12, 23), ('high-point', 12, -12),
                   ('bear-mountain', -103, 23), ('kent', 12, -12),
                   ('great-barrington', -133, 23), ('north-adams', -125, -12)],
        'route': 'regions/appalachian-trail-6-delaware-water-gap-north-adams/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('I 80', 'I-80', 'I 87', 'I-87', 'US 7'),
        'river_names': ('Delaware River', 'Hudson River', 'Housatonic River'), 'scale': 30,
    },
    'appalachian-trail-7-north-adams-gorham': {
        'labels': [('north-adams', 12, 23), ('killington', 12, -12), ('hanover', -76, 23),
                   ('franconia', 12, -12), ('mount-washington', -133, 23), ('gorham', -82, -12)],
        'route': 'regions/appalachian-trail-7-north-adams-gorham/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('I 91', 'I-91', 'I 93', 'I-93', 'US 2'),
        'river_names': ('Connecticut River', 'White River', 'Pemigewasset River'), 'scale': 30,
    },
    'appalachian-trail-8-gorham-katahdin': {
        'labels': [('gorham', 12, 23), ('grafton-notch', 12, -12), ('rangeley', -96, 23),
                   ('monson', 12, -12), ('hundred-mile', -125, 23), ('katahdin', -100, -12)],
        'route': 'regions/appalachian-trail-8-gorham-katahdin/camino-route.geojson',
        'route_label': 'Appalachian Trail',
        'road_refs': ('US 2', 'ME 4', 'ME 27', 'ME 15'),
        'river_names': ('Androscoggin River', 'Kennebec River', 'Penobscot River'), 'scale': 30,
    },
    'pacific-crest-trail-1-campo-cajon': {
        'labels': [('campo', 12, 24), ('mount-laguna', 12, -12),
                   ('warner-springs', -145, 24), ('san-gorgonio', 12, -12),
                   ('big-bear', -95, 24), ('cajon-pass', -125, 22)],
        'route': 'regions/pacific-crest-trail-1-campo-cajon/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('I 8', 'I-8', 'I 10', 'I-10', 'I 15', 'I-15', 'CA 74', 'CA 18'),
        'river_names': ('San Jacinto River', 'Deep Creek'), 'scale': 30,
    },
    'pacific-crest-trail-2-cajon-walker': {
        'labels': [('cajon-pass', 12, 24), ('wrightwood', 12, -12),
                   ('agua-dulce', -100, 24), ('tehachapi', 12, -12),
                   ('walker-pass', -120, 23)],
        'route': 'regions/pacific-crest-trail-2-cajon-walker/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('I 15', 'I-15', 'CA 14', 'CA 58', 'CA 178'),
        'river_names': ('Mojave River',), 'scale': 30,
    },
    'pacific-crest-trail-3-walker-tuolumne': {
        'labels': [('walker-pass', 12, 24), ('kennedy-meadows', 12, -12),
                   ('forester-pass', -125, 24), ('muir-pass', 12, -12),
                   ('reds-meadow', -115, 24), ('tuolumne-meadows', -180, 22)],
        'route': 'regions/pacific-crest-trail-3-walker-tuolumne/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('CA 178', 'US 395', 'CA 120'),
        'river_names': ('Kern River', 'Kings River', 'San Joaquin River'), 'scale': 30,
    },
    'pacific-crest-trail-4-tuolumne-donner': {
        'labels': [('tuolumne-meadows', 12, 24), ('sonora-pass', -110, 24),
                   ('echo-lake', 12, -12), ('donner-summit', -155, 22)],
        'route': 'regions/pacific-crest-trail-4-tuolumne-donner/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('CA 120', 'CA 108', 'US 50', 'I 80', 'I-80'),
        'river_names': ('Tuolumne River', 'American River'), 'scale': 20,
    },
    'pacific-crest-trail-5-donner-burney': {
        'labels': [('donner-summit', 12, 24), ('sierra-city', 12, -12),
                   ('belden', -78, 24), ('lassen', 12, -12), ('burney-falls', -130, 23)],
        'route': 'regions/pacific-crest-trail-5-donner-burney/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('I 80', 'I-80', 'CA 49', 'CA 70', 'CA 44', 'CA 89'),
        'river_names': ('Feather River', 'Pit River'), 'scale': 30,
    },
    'pacific-crest-trail-6-burney-ashland': {
        'labels': [('burney-falls', 12, 24), ('castle-crags', 12, -12),
                   ('etna-summit', -110, 24), ('seiad-valley', 12, -12),
                   ('ashland', -105, 23)],
        'route': 'regions/pacific-crest-trail-6-burney-ashland/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('CA 89', 'I 5', 'I-5', 'CA 3', 'CA 96'),
        'river_names': ('Sacramento River', 'Klamath River'), 'scale': 30,
    },
    'pacific-crest-trail-7-ashland-willamette': {
        'labels': [('ashland', 12, 24), ('fish-lake', 12, -12),
                   ('crater-lake', -145, 24), ('mount-thielsen', 12, -12),
                   ('willamette-pass', -170, 23)],
        'route': 'regions/pacific-crest-trail-7-ashland-willamette/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('I 5', 'I-5', 'OR 140', 'OR 62', 'OR 138', 'OR 58'),
        'river_names': ('Rogue River', 'Umpqua River'), 'scale': 10,
    },
    'pacific-crest-trail-8-willamette-cascade-locks': {
        'labels': [('willamette-pass', 12, 24), ('mckenzie-pass', 12, -12),
                   ('three-sisters', -125, 24), ('mount-jefferson', 12, -12),
                   ('mount-hood', -115, 24), ('cascade-locks', -145, 23)],
        'route': 'regions/pacific-crest-trail-8-willamette-cascade-locks/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('OR 58', 'OR 242', 'US 20', 'US 26', 'I 84', 'I-84'),
        'river_names': ('Deschutes River', 'Clackamas River', 'Columbia River'), 'scale': 10,
    },
    'pacific-crest-trail-9-cascade-locks-snoqualmie': {
        'labels': [('cascade-locks', 12, 24), ('goat-rocks', 12, 28),
                   ('white-pass', -105, -12), ('chinook-pass', 12, -12),
                   ('snoqualmie-pass', -170, 23)],
        'route': 'regions/pacific-crest-trail-9-cascade-locks-snoqualmie/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('I 84', 'I-84', 'US 12', 'I 90', 'I-90'),
        'river_names': ('Columbia River', 'Cowlitz River', 'Yakima River'), 'scale': 10,
    },
    'pacific-crest-trail-10-snoqualmie-canada-border': {
        'labels': [('snoqualmie-pass', 12, 24), ('stevens-pass', -125, 24),
                   ('glacier-peak', 12, -12), ('rainy-pass', -105, 24),
                   ('harts-pass', 12, -12), ('canada-border', -210, 23)],
        'route': 'regions/pacific-crest-trail-10-snoqualmie-canada-border/camino-route.geojson',
        'route_label': 'Pacific Crest Trail',
        'road_refs': ('I 90', 'I-90', 'US 2', 'WA 20'),
        'river_names': ('Snoqualmie River', 'Skykomish River', 'Stehekin River'), 'scale': 10,
    },
    'john-muir-trail': {
        'labels': [('happy-isles', 12, 24), ('tuolumne-meadows', -180, 22),
                   ('reds-meadow', 12, -12), ('muir-trail-ranch', -145, 24),
                   ('muir-pass', 12, -12), ('mather-pass', -115, 24),
                   ('rae-lakes', 12, -12), ('forester-pass', -125, 24),
                   ('mount-whitney', -145, 22)],
        'route': 'regions/john-muir-trail/camino-route.geojson',
        'route_label': 'John Muir Trail',
        'road_refs': ('CA 120', 'US 395'),
        'river_names': ('Merced River', 'San Joaquin River', 'Kings River', 'Kern River'),
        'scale': 30,
    },
    'via-francigena-1-canterbury-reims': {
        'labels': [('canterbury', 12, 38), ('dover', -82, -24), ('calais', 12, 24),
                   ('arras', -65, -12), ('reims', -72, 23)],
        'route': 'regions/via-francigena-1-canterbury-reims/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A2', 'A 26', 'A26', 'A 1', 'A1'),
        'river_names': ('English Channel', 'River Stour'), 'scale': 50,
    },
    'via-francigena-2-reims-langres': {
        'labels': [('reims', 12, 24), ('chalons', -118, -12), ('vitry', 12, 24),
                   ('langres', -90, 23)],
        'route': 'regions/via-francigena-2-reims-langres/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A 4', 'A4', 'N 4', 'N4', 'A 5', 'A5'),
        'river_names': ('Marne', 'Aube'), 'scale': 30,
    },
    'via-francigena-3-langres-lausanne': {
        'labels': [('langres', 12, 24), ('besancon', -95, -12),
                   ('pontarlier', -112, 24), ('lausanne', -105, -12)],
        'label_text': {'besancon': 'Besançon'},
        'route': 'regions/via-francigena-3-langres-lausanne/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A 36', 'A36', 'N 57', 'N57', 'A 9', 'A9'),
        'river_names': ('Doubs', 'Lake Geneva'), 'scale': 30,
    },
    'via-francigena-4-lausanne-vercelli': {
        'labels': [('lausanne', 12, 24), ('saint-maurice', -130, -12),
                   ('great-st-bernard', -200, 24), ('aosta', 12, -12),
                   ('turin', -60, 24), ('ivrea', 12, -12), ('vercelli', -92, 23)],
        'route': 'regions/via-francigena-4-lausanne-vercelli/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A 9', 'A9', 'A 5', 'A5', 'SS 26', 'SS26'),
        'river_names': ('Lake Geneva', 'Rhône', 'Dora Baltea', 'Po'), 'scale': 30,
    },
    'via-francigena-5-vercelli-lucca': {
        'labels': [('vercelli', 12, 24), ('pavia', -55, -12), ('piacenza', -145, -16),
                   ('fidenza', 12, 30), ('pontremoli', -112, 24), ('lucca', -65, -12)],
        'route': 'regions/via-francigena-5-vercelli-lucca/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A 21', 'A21', 'A 1', 'A1', 'A 15', 'A15'),
        'river_names': ('Po', 'Ticino', 'Taro', 'Magra'), 'scale': 30,
    },
    'via-francigena-6-lucca-rome': {
        'labels': [('lucca', 12, 24), ('san-gimignano', -148, -12), ('siena', 12, 24),
                   ('radicofani', -105, -12), ('viterbo', 12, 24), ('rome', -65, -12)],
        'route': 'regions/via-francigena-6-lucca-rome/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A 11', 'A11', 'SS 2', 'SS2', 'A 1', 'A1'),
        'river_names': ('Arno', 'Ombrone', 'Tiber'), 'scale': 30,
    },
    'via-francigena-7-rome-benevento': {
        'labels': [('rome', 12, 24), ('castel-gandolfo', -142, -12),
                   ('terracina', 12, 24), ('teano', -65, -12), ('benevento', -115, 23)],
        'route': 'regions/via-francigena-7-rome-benevento/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A 1', 'A1', 'SS 7', 'SS7', 'SS 6', 'SS6'),
        'river_names': ('Tiber', 'Volturno', 'Calore'), 'scale': 30,
    },
    'via-francigena-8-benevento-bari': {
        'labels': [('benevento', 12, 24), ('troia', -55, -12),
                   ('monte-sant-angelo', -182, 24), ('cerignola', 12, -12),
                   ('canosa', -65, 24), ('bari', 12, -12), ('matera', -72, 23)],
        'route': 'regions/via-francigena-8-benevento-bari/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('A 14', 'A14', 'SS 90', 'SS90', 'SS 16', 'SS16'),
        'river_names': ('Ofanto', 'Adriatic Sea'), 'scale': 30,
    },
    'via-francigena-9-bari-leuca': {
        'labels': [('bari', 12, 24), ('monopoli', -92, -12), ('brindisi', 12, 24),
                   ('lecce', -55, -12), ('otranto', 12, 24), ('leuca', -145, 23)],
        'route': 'regions/via-francigena-9-bari-leuca/camino-route.geojson',
        'route_label': 'Via Francigena',
        'road_refs': ('SS 16', 'SS16', 'SS 379', 'SS379', 'SS 613', 'SS613'),
        'river_names': ('Adriatic Sea', 'Ionian Sea'), 'scale': 30,
    },
    'camino-finisterre-muxia': {
        'labels': [('santiago', 12, 24), ('negreira', -85, -12), ('olveiroa', 12, 24),
                   ('fisterra', -65, -12), ('muxia', 12, 24)],
        'route': 'regions/camino-finisterre-muxia/camino-route.geojson',
        'route_label': 'Camino Finisterre and Muxía', 'road_refs': ('AC-543', 'AC-552'),
        'river_names': ('Atlantic Ocean',), 'scale': 10,
    },
    'via-de-la-plata-1-seville-zafra': {
        'labels': [('seville', 12, 24), ('zafra', -70, -12)],
        'route': 'regions/via-de-la-plata-1-seville-zafra/camino-route.geojson',
        'route_label': 'Vía de la Plata', 'road_refs': ('A-66', 'N-630'),
        'river_names': ('Guadalquivir',), 'scale': 30,
    },
    'via-de-la-plata-2-zafra-caceres': {
        'labels': [('zafra', 12, 24), ('merida', -65, -12), ('caceres', 12, 24)],
        'route': 'regions/via-de-la-plata-2-zafra-caceres/camino-route.geojson',
        'route_label': 'Vía de la Plata', 'road_refs': ('A-66', 'N-630'),
        'river_names': ('Guadiana',), 'scale': 30,
    },
    'via-de-la-plata-3-caceres-salamanca': {
        'labels': [('caceres', 12, 24), ('plasencia', -85, -12), ('salamanca', 12, 24)],
        'route': 'regions/via-de-la-plata-3-caceres-salamanca/camino-route.geojson',
        'route_label': 'Vía de la Plata', 'road_refs': ('A-66', 'N-630'),
        'river_names': ('Tajo', 'Tormes'), 'scale': 30,
    },
    'via-de-la-plata-4-salamanca-granja-de-moreruela': {
        'labels': [('salamanca', 12, 24), ('zamora', -65, -12), ('granja', 12, 24)],
        'route': 'regions/via-de-la-plata-4-salamanca-granja-de-moreruela/camino-route.geojson',
        'route_label': 'Vía de la Plata', 'road_refs': ('A-66', 'N-630'),
        'river_names': ('Duero',), 'scale': 30,
    },
    'camino-mozarabe-1-almeria-granada': {
        'labels': [('almeria', 12, 24), ('guadix', -65, -12), ('granada', 12, 24)],
        'route': 'regions/camino-mozarabe-1-almeria-granada/camino-route.geojson',
        'route_label': 'Camino Mozárabe', 'road_refs': ('A-92', 'N-340'),
        'river_names': ('Mediterranean Sea',), 'scale': 30,
    },
    'camino-mozarabe-2-granada-malaga-jaen-cordoba': {
        'labels': [('granada', 12, 24), ('malaga', -75, -12), ('jaen', 12, 24),
                   ('baena', -55, -12), ('cordoba', 12, 24)],
        'route': 'regions/camino-mozarabe-2-granada-malaga-jaen-cordoba/camino-route.geojson',
        'route_label': 'Camino Mozárabe', 'road_refs': ('A-45', 'A-92', 'A-4'),
        'river_names': ('Guadalquivir',), 'scale': 30,
    },
    'camino-mozarabe-3-cordoba-merida': {
        'labels': [('cordoba', 12, 24), ('hinojosa', -110, -12), ('merida', 12, 24),
                   ('trujillo', -65, -12), ('plasencia', 12, 24)],
        'route': 'regions/camino-mozarabe-3-cordoba-merida/camino-route.geojson',
        'route_label': 'Camino Mozárabe', 'road_refs': ('N-432', 'A-66'),
        'river_names': ('Guadiana', 'Tajo'), 'scale': 30,
    },
    'camino-lebaniego-vadiniense': {
        'labels': [('san-vicente', 12, 24), ('potes', -55, -12),
                   ('santo-toribio', 12, 24), ('fuente-de', -80, -12),
                   ('portilla', 12, 24), ('mansilla', -115, -12)],
        'route': 'regions/camino-lebaniego-vadiniense/camino-route.geojson',
        'route_label': 'Camino Lebaniego and Vadiniense',
        'road_refs': ('N-621', 'CA-185'), 'river_names': ('Deva', 'Esla'), 'scale': 30,
    },
    'serra-da-estrela': {
        'labels': [('torre', 11, 23), ('manteigas', 10, -12), ('seia', -52, -13),
                   ('covilha', 10, 20), ('gouveia', 10, -12), ('guarda', 12, -12),
                   ('celorico', 12, -12), ('loriga', -60, 16)],
        'road_refs': ('EN 17', 'N 17', 'EN 231', 'N 231', 'EN 339', 'N 339', 'A 23'),
        'river_names': ('Rio Zêzere', 'Rio Mondego'), 'scale': 10,
    },
    'montserrat-sant-llorenc-del-munt': {
        'labels': [('sant-jeroni', -86, -15), ('monastery', 8, 24), ('can-macana', -50, 23),
                   ('collbato', 12, 19), ('vacarisses', 10, 24), ('la-mola', 10, 0),
                   ('montcau', 10, -9), ('estenalles', -153, -8), ('mura', 10, -10)],
        'label_text': {'monastery': 'Montserrat', 'estenalles': 'Coll d’Estenalles'},
        'road_refs': ('A-2', 'C-55', 'C-58', 'BP-1101', 'BV-1221'),
        'river_names': ('Llobregat', 'Riu Llobregat'), 'scale': 5,
    },
    'vosges-hautes-chaumes': {
        'labels': [('sainte-marie', -179, -13), ('lac-blanc', 12, -17), ('gazon-du-faing', 13, 3),
                   ('schlucht', -123, -32), ('hohneck', -20, 25), ('gerardmer', -93, -13),
                   ('munster', 12, 14), ('markstein', -111, -6), ('grand-ballon', 12, 17),
                   ('ballon-alsace', -94, 24), ('cernay', 10, 21)],
        'road_refs': ('D 430', 'D 431', 'D 61', 'D 417', 'D 415', 'N 66', 'D 465'),
        'river_names': ('La Moselle', 'La Fecht', 'La Thur', 'La Meurthe'), 'scale': 10,
    },
    'reunion': {
        'labels': [('saint-denis', -53, -12), ('hell-bourg', 10, -12), ('la-nouvelle', -153, -12),
                   ('cilaos', -71, 23), ('piton-des-neiges', 14, 6),
                   ('piton-de-la-fournaise', -3, -12), ('saint-philippe', -125, 26)],
        'road_refs': ('N1', 'N2', 'N3', 'N5', 'N 1', 'N 2', 'N 3', 'N 5', 'RN1', 'RN2', 'RN3', 'RN5'),
        'river_names': ('Rivière des Galets', 'Rivière du Mât', 'Rivière Saint-Étienne'), 'scale': 10,
    },
    'gros-morne': {
        'labels': [('cow-head', 10, -9), ('western-brook-pond', 10, -12), ('rocky-harbour', -155, -12),
                   ('gros-morne-mountain', 10, -12), ('tablelands', 10, 29), ('trout-river', -54, 26)],
        'road_refs': ('430', '431', 'NL 430', 'NL 431'), 'river_names': ('Trout River',), 'scale': 10,
    },
    'chapada-diamantina': {
        'labels': [('pai-inacio', -75, -10), ('lencois', 10, -11), ('palmeiras', -113, -10),
                   ('capao', -139, 23), ('guine', -70, 4), ('vale-do-pati', -103, 29),
                   ('andarai', 10, -12), ('mucuge', 10, -12), ('ibicoara', 9, -12)],
        'road_refs': ('BR-242', 'BA-142'), 'river_names': ('Rio Paraguaçu', 'Rio Una', 'Rio Santo Antônio'), 'scale': 20,
    },
    'northern-kungsleden': {
        'labels': [('abisko', 11, -12), ('alesjaure', 11, -12), ('salka', -55, -13),
                   ('singi', -58, 20), ('kebnekaise', 13, -14), ('nikkaluokta', 12, -12),
                   ('teusajaure', 13, 3), ('vakkotavare', -121, 23), ('saltoluokta', 12, -10)],
        'road_refs': ('E 10', 'E10', '872', '870', '827'),
        'river_names': ('Abiskojåkka', 'Rautasälven', 'Kaitumälven'), 'scale': 20,
    },
    'kumano-kodo': {
        'labels': [('tanabe', -73, 23), ('takijiri', -104, -11), ('hongu', 9, -13), ('nachi', -185, 23),
                   ('hayatama', 12, -15), ('koyasan', -94, -12), ('yoshino', 10, -11), ('ise', -160, -12)],
        'road_refs': ('42', '168', '169', '311', '371', '425', 'E42'),
        'river_names': ('熊野川', '日置川', '紀ノ川'), 'scale': 20,
    },
    'grampians-gariwerd': {
        'labels': [('mount-zero', 10, -12), ('mackenzie-falls', -166, -12), ('halls-gap', 10, -12),
                   ('mount-william', -22, -12), ('major-mitchell', -176, 29),
                   ('mount-abrupt', 13, -12), ('dunkeld', 10, 27)],
        'road_refs': ('A8', 'B160', 'C216', 'C217', 'C222'),
        'road_names': ('Grampians Road', 'Mount Victory Road'),
        'river_names': ('Wannon River', 'MacKenzie River'), 'scale': 10,
    },
    'heaphy-northwest-kahurangi': {
        'labels': [('collingwood', -140, -12), ('brown-hut', 11, -12), ('perry-saddle', -113, -11),
                   ('gouland-downs', 11, 23), ('heaphy-hut', 11, -11), ('kohaihai', -82, -12),
                   ('oparara', 11, 21), ('karamea', 11, 17), ('cobb-valley', 11, -12)],
        'road_refs': ('60', 'SH 60'),
        'road_names': ('Karamea Highway', 'Kohaihai Road', 'Aorere Valley Road', 'Cobb Dam Road'),
        'river_names': ('Aorere River', 'Heaphy River', 'Karamea River'), 'scale': 10,
    },
    'rila-bulgaria': {
        'labels': [('borovets', 11, -12), ('musala', 11, -12), ('panichishte', -110, -12),
                   ('seven-lakes', -226, 24), ('malyovitsa', 11, -11), ('rila-monastery', -205, 25),
                   ('ribni-lakes', 11, 19), ('belmeken', 11, -13)],
        'label_text': {'borovets': 'Borovets', 'musala': 'Musala', 'panichishte': 'Panichishte',
                       'seven-lakes': 'Seven Rila Lakes', 'malyovitsa': 'Malyovitsa',
                       'rila-monastery': 'Rila Monastery', 'ribni-lakes': 'Ribni Lakes', 'belmeken': 'Belmeken'},
        'road_refs': ('62', '82', '84', '107'),
        'river_names': ('Рилска река', 'Искър', 'Бели Искър'), 'scale': 10,
    },
    'camino-primitivo': {
        'labels': [('oviedo', -83, -27), ('grado', -24, 31), ('tineo', -30, -14),
                   ('hospitales', -183, -19), ('pola-de-allande', 12, 13),
                   ('grandas-de-salime', 12, 32), ('a-fonsagrada', -105, -18),
                   ('lugo', -15, -13), ('melide', -5, 26), ('santiago', -18, 35)],
        'road_refs': ('A-63', 'N-634', 'A-6', 'A-54', 'LU-530', 'AS-14'),
        'river_names': ('Río Nalón', 'Río Narcea', 'Río Navia', 'Río Miño', 'Río Ulla'),
        'scale': 20,
        'route': 'regions/camino-primitivo/camino-route.geojson', 'route_label': 'Camino Primitivo',
    },
    'azores': {
        'labels': [
            ('corvo', 10, -10), ('flores', 10, 22), ('faial', -58, -12),
            ('pico', 10, 23), ('sao-jorge', 12, 7), ('graciosa', 10, -12),
            ('terceira', 10, -13), ('sao-miguel', -125, -13), ('santa-maria', -132, -9),
        ],
        'road_refs': (), 'scale': 50,
    },
    'north-cascades': {
        'labels': [('marblemount', 10, -10), ('cascade-pass', 10, 34), ('sahale-arm', 10, -22)],
        'roads': [[(-121.55, 48.52), (-121.244, 48.527), (-121.10, 48.57), (-120.75, 48.59)], [(-121.244, 48.527), (-121.17, 48.50), (-121.075, 48.475)]],
        'rivers': [[(-121.55, 48.50), (-121.30, 48.52), (-121.12, 48.50), (-120.82, 48.57)]],
        'road_labels': [('SR 20', -121.38, 48.535), ('Cascade River Road', -121.30, 48.470)], 'scale': 10,
    },
    'white-mountains': {
        'labels': [('mount-washington', 10, -14), ('pinkham-notch', 10, 28), ('crawford-notch', -175, 24), ('franconia-notch', -170, -10), ('lincoln', 10, 24)],
        'roads': [[(-71.95, 44.08), (-71.68, 44.17), (-71.67, 44.30)], [(-71.72, 44.45), (-71.35, 44.39), (-71.05, 44.39)], [(-71.65, 44.18), (-71.414, 44.219), (-71.253, 44.257), (-71.05, 44.20)]],
        'rivers': [[(-71.70, 44.43), (-71.55, 44.28), (-71.43, 44.10), (-71.34, 43.85)]],
        'road_labels': [('I-93', -71.70, 44.12), ('US 302', -71.45, 44.22), ('US 2', -71.27, 44.40)], 'scale': 20,
    },
    'san-juan-mountains': {
        'labels': [('ouray', 10, -10), ('silverton', 10, 25), ('telluride', -115, -10), ('red-mountain-pass', 10, -10), ('ice-lakes-basin', -175, 24)],
        'roads': [[(-107.67, 38.15), (-107.672, 38.023), (-107.711, 37.898), (-107.665, 37.812), (-107.59, 37.65)], [(-108.15, 37.94), (-107.812, 37.937), (-107.72, 37.90)]],
        'rivers': [[(-107.71, 38.12), (-107.67, 38.02), (-107.67, 37.81), (-107.60, 37.65)]],
        'waters': [[(-107.80, 37.83), (-107.77, 37.84), (-107.74, 37.82), (-107.77, 37.79)]],
        'road_labels': [('US 550', -107.69, 37.94), ('CO 145', -107.98, 37.89)], 'scale': 20,
    },
    'aoraki-mount-cook-westland': {
        'labels': [('franz-josef', 10, -10), ('fox-glacier', -120, 25), ('aoraki-village', -225, 25), ('hooker-valley', -180, -12), ('tasman-glacier', 10, -10)],
        'land': [[(169.75, -43.80), (170.45, -43.80), (170.45, -43.20), (170.13, -43.20), (170.08, -43.30), (170.01, -43.43), (169.95, -43.57), (169.88, -43.70), (169.75, -43.76)]],
        'roads': [[(170.08, -43.20), (170.181, -43.387), (170.017, -43.465), (169.91, -43.80)], [(170.45, -43.80), (170.31, -43.72), (170.097, -43.735)]],
        'rivers': [[(170.18, -43.58), (170.24, -43.70), (170.38, -43.80)]],
        'waters': [[(170.28, -43.64), (170.45, -43.70), (170.45, -43.80), (170.35, -43.80), (170.25, -43.69)]],
        'road_labels': [('SH 6', 169.96, -43.55), ('SH 80', 170.29, -43.72)], 'scale': 10,
    },
    'upper-svaneti': {
        'labels': [('mestia', -75, -12), ('chalaadi-glacier', -210, -12), ('adishi', 10, -16), ('ushguli', 10, 25), ('shkhara-glacier', 10, 28)],
        'roads': [[(42.20, 43.04), (42.727, 43.045), (42.853, 43.039), (42.99, 42.998), (43.017, 42.916), (43.35, 42.86)]],
        'rivers': [[(42.20, 43.07), (42.727, 43.02), (42.90, 42.98), (43.017, 42.91), (43.25, 42.82)]],
        'road_labels': [('Zugdidi–Mestia road', 42.45, 43.06)], 'scale': 30,
    },
    'jordan-trail-dana-petra-wadi-rum': {
        'labels': [('dana', 10, -12), ('feynan', -100, 25), ('little-petra', -150, -12), ('petra', 10, 25), ('al-humeima', 10, -12), ('wadi-rum', 10, 25)],
        'land_fill': '#eee3cd',
        'roads': [[(35.65, 30.85), (35.611, 30.675), (35.52, 30.45), (35.478, 30.322), (35.344, 29.955), (35.42, 29.576), (35.45, 29.40)], [(35.82, 30.85), (35.82, 29.40)]],
        'waters': [[(35.10, 30.85), (35.27, 30.85), (35.24, 30.63), (35.10, 30.45)]],
        'road_labels': [('King’s Highway', 35.57, 30.48), ('Desert Highway', 35.69, 30.08)], 'scale': 20,
        'route': 'regions/jordan-trail-dana-petra-wadi-rum/jordan-trail-route.geojson',
    },
    'cordillera-blanca': {
        'labels': [('huaraz', 10, 25), ('huascaran', 10, 32), ('cashapampa', -150, 25), ('llanganuco', 10, -14)],
        'roads': [[(-77.82, -10.10), (-77.528, -9.53), (-77.744, -9.141), (-77.72, -8.70), (-77.70, -8.30)], [(-77.744, -9.141), (-77.65, -9.05), (-77.489, -9.008)]],
        'rivers': [[(-77.76, -8.30), (-77.75, -9.14), (-77.58, -9.53), (-77.55, -10.10)]],
        'waters': [[(-77.68, -9.08), (-77.63, -9.07), (-77.61, -9.04), (-77.66, -9.02)]],
        'road_labels': [('PE-3N', -77.67, -9.63)], 'scale': 30,
    },
    'cordillera-huayhuash': {
        'labels': [('chiquian', -125, -12), ('llamac', 10, 25), ('cuartelhuain', 10, -12), ('carhuacocha', 10, -12), ('huayhuash', 10, 25), ('cajatambo', 10, 25)],
        'roads': [[(-77.35, -10.10), (-77.155, -10.151), (-76.989, -10.138), (-76.883, -10.084)], [(-77.15, -10.75), (-76.994, -10.474), (-76.917, -10.40)]],
        'rivers': [[(-76.90, -9.80), (-76.91, -10.27), (-76.99, -10.47), (-77.05, -10.75)]],
        'waters': [[(-76.96, -10.30), (-76.91, -10.29), (-76.89, -10.25), (-76.94, -10.24)], [(-76.94, -10.44), (-76.89, -10.43), (-76.88, -10.39), (-76.92, -10.38)]],
        'road_labels': [('Chiquián approach', -77.34, -10.23)], 'scale': 30,
    },
    'cerro-castillo': {
        'labels': [('las-horquetas', -155, -12), ('laguna-chiguay', 10, -12), ('cerro-castillo', -155, -12), ('laguna-castillo', -175, 25), ('villa-cerro-castillo', 10, 25)],
        'roads': [[(-72.20, -45.55), (-72.187, -45.907), (-72.067, -45.962), (-72.07, -46.119), (-71.82, -46.45)]],
        'rivers': [[(-72.30, -45.70), (-72.19, -45.91), (-72.17, -46.08), (-72.07, -46.12), (-71.80, -46.30)]],
        'waters': [[(-72.20, -46.10), (-72.16, -46.10), (-72.14, -46.07), (-72.18, -46.05)], [(-72.10, -45.98), (-72.05, -45.98), (-72.04, -45.95), (-72.08, -45.94)]],
        'road_labels': [('Carretera Austral · Route 7', -72.12, -45.78)], 'scale': 20,
    },
    'northern-japan-alps': {
        'labels': [('hakuba', 10, -12), ('tsurugi', -158, -10), ('tateyama', -115, 22),
                   ('yarigatake', 10, -10), ('kamikochi', 10, 24), ('norikura', -153, 24)],
        'road_refs': ('147', '148', '158', '41'),
        'river_names': ('Kurobe River', 'Azusa River', '姫川'),
        'road_labels': [('Route 148', 137.848, 36.826), ('Route 158', 137.789, 36.165)],
        'scale': 10,
    },
    'cradle-mountain-overland-track': {
        'labels': [('dove-lake', 10, -22), ('cradle-mountain', 10, 23), ('mount-ossa', 10, -10),
                   ('narcissus', -168, -14), ('cynthia-bay', -130, 24)],
        'road_refs': ('A10', 'B12', 'C132'), 'road_names': ('Lake St Clair Road',),
        'river_names': ('Mersey River', 'River Forth', 'River Derwent'),
        'road_labels': [('Cradle Mountain Rd', 145.852, -41.566), ('Lyell Highway', 145.944, -42.185)],
        'scale': 10,
    },
    'tasman-peninsula-three-capes': {
        'labels': [('denmans-cove', -133, -16), ('fortescue-bay', 8, -22), ('cape-hauy', 8, 23),
                   ('port-arthur', -126, 28), ('cape-pillar', -117, 27), ('cape-raoul', -110, 24)],
        'road_refs': ('A9', 'B37'), 'road_names': ('Fortescue Bay Road', 'Stormlea Road'),
        'road_labels': [('Arthur Highway', 147.763, -42.993)], 'scale': 10,
    },
    'us-sequoia-kings-canyon': {
        'labels': [('grant-grove', -126, -12), ('cedar-grove', 10, -12), ('giant-forest', 10, -12),
                   ('three-rivers', 10, 23), ('mineral-king', 10, 24), ('mount-whitney', 10, -13)],
        'road_refs': ('CA 180', 'CA 198', 'US 395'),
        'road_names': ('Generals Highway', 'Mineral King Road', 'Whitney Portal Road'),
        'river_names': ('South Fork Kings River', 'Middle Fork Kings River', 'Kaweah River'),
        'road_labels': [('CA 180', -119.13, 36.87), ('CA 198', -119.09, 36.32), ('US 395', -118.24, 36.90)],
        'scale': 20,
    },
    'us-shenandoah': {
        'labels': [('front-royal', 10, 23), ('thornton-gap', 10, -14), ('old-rag', 12, 23),
                   ('big-meadows', -145, -12), ('swift-run-gap', -150, 24), ('rockfish-gap', 10, 24)],
        'road_refs': ('I 81', 'US 211', 'US 33'), 'road_names': ('Skyline Drive',),
        'river_names': ('South Fork Shenandoah River', 'North Fork Shenandoah River'),
        'road_labels': [('I-81', -78.67, 38.71), ('Skyline Drive', -78.56, 38.22)],
        'scale': 20,
    },
    'tongariro': {
        'labels': [('whakapapa', -180, 22), ('mangatepopo', -136, -15), ('ketetahi', 10, -14),
                   ('ruapehu', 10, -13), ('ohakune', 10, 23)],
        'road_refs': ('1', '4', '47', '48', '49'), 'road_names': ('Ohakune Mountain Road',), 'scale': 10,
    },
    'saxon-bohemian-switzerland': {
        'labels': [('bastei', 12, -12), ('konigstein', -104, 23), ('schmilka', -94, -15),
                   ('hrensko', -86, 25), ('pravcicka', 12, -15), ('tisa', 12, 23), ('jetrichovice', 10, 23)],
        'road_refs': ('B 172', 'B172', '62'), 'river_names': ('Elbe', 'Labe', 'Elbe River'), 'scale': 5,
    },
    'hornstrandir': {
        'labels': [('isafjordur', 12, -13), ('hesteyri', -94, -13), ('hornvik', -90, 25),
                   ('hornbjarg', 10, 24), ('drangajokull', -142, -15)],
        'road_refs': ('61', '630', '635'), 'scale': 10,
    },
    'abel-tasman-coast-track': {
        'labels': [('marahau', -94, -12), ('anchorage', 10, 23), ('awaroa', 10, 24),
                   ('totaranui', 10, -14), ('wainui', -151, -13), ('kaiteriteri', 10, 23)],
        'road_refs': ('60',), 'road_names': ('Totaranui Road', 'Marahau Road', 'Kaiteriteri-Sandy Bay Road'),
        'scale': 5,
    },
    'blue-mountains': {
        'labels': [('mount-victoria', -147, -13), ('blackheath', 10, -11), ('katoomba', -101, -13),
                   ('wentworth-falls', 10, 25), ('glenbrook', -118, 24)],
        'road_refs': ('A32', 'B59'), 'road_names': ('Megalong Road',),
        'river_names': ('Grose River', 'Nepean River', 'Coxs River'), 'scale': 10,
    },
    'larapinta-trail': {
        'land_fill': '#eee3cd',
        'labels': [('mount-sonder', 10, -12), ('ormiston', 10, 22), ('ellery-creek', 10, 25),
                   ('simpsons-gap', -143, -17), ('telegraph', -152, 23), ('alice-springs', -116, 35)],
        'road_refs': ('87', '4'), 'road_names': ('Namatjira Drive', 'Larapinta Drive', 'Stuart Highway'),
        'river_names': ('Finke River', 'Todd River'), 'scale': 30,
    },
    'chianti-via-romea-sanese': {
        'labels': [('florence', 10, 24), ('passignano', -182, -15), ('greve', 10, -13),
                   ('radda', 10, -15), ('gaiole', 12, 24), ('castellina', -96, 24), ('siena', 10, 23)],
        'road_refs': ('RA3', 'RA 3', 'SR222', 'SR 222', 'SR2', 'SR 2'),
        'river_names': ('Arno', 'Pesa'), 'scale': 10,
    },
    'manaslu-circuit': {
        'labels': [('arughat', -170, -12), ('soti-khola', -108, -14), ('jagat', -62, 24), ('samagaon', 15, 24),
                   ('samdo', 15, -14), ('larkya-la', -94, -12), ('bimthang', -108, 24), ('dharapani', 10, 24)],
        'road_refs': (), 'road_names': ('Besisahar-Chame Road',),
        'river_names': ('Budhi Gandaki', 'Budi Gandaki', 'Marsyangdi River', 'Dudh Khola'), 'scale': 10,
    },
}


# Archipelago cards use the pinned coastline and representative island labels.
ISLAND_LABELS = {
    'tuscan-archipelago': (25, [('Elba', 12, -13), ('Giglio', -65, -16), ('Giannutri', -94, 25),
                                ('Capraia', 12, -12), ('Pianosa', -79, -12), ('Montecristo', 11, 22),
                                ('Gorgona', 12, 22)]),
    'pontine-islands': (10, [('Ponza', -82, 23), ('Palmarola', 10, -15), ('Zannone', 11, -12),
                             ('Gavi', 10, 23), ('Ventotene', -125, 22), ('Santo Stefano', -145, -13)]),
    'tremiti-islands': (5, [('San Domino', -83, 27), ('San Nicola', 12, 24),
                            ('Capraia', 11, -16), ('Cretaccio', -89, -15), ('Pianosa', -72, 24)]),
    'dalmatian-islands': (50, [('Hvar', 10, 24), ('Brač', 9, -12), ('Vis', -47, 22),
                               ('Korčula', 10, -14), ('Lastovo', -40, 24), ('Mljet', 10, 25),
                               ('Dugi Otok', -72, -17), ('Kornat', 10, 22), ('Murter', 10, -15)]),
    'kvarner-islands': (20, [('Krk', 10, -12), ('Cres', -52, -12), ('Lošinj', 12, 23),
                             ('Rab', 10, -12), ('Pag', -14, 25), ('Susak', -74, 12), ('Unije', 12, -12)]),
    'ionian-islands': (40, [('Corfu', 13, -12), ('Paxos', 10, -12), ('Lefkada', 10, -12),
                            ('Ithaca', 10, -12), ('Kefalonia', -62, 25), ('Zakynthos', 10, -12),
                            ('Othoni', 10, -12)]),
    'cyclades': (40, [('Naxos', 12, -12), ('Andros', 11, -12), ('Tinos', -58, -12), ('Mykonos', 12, -12),
                      ('Syros', -64, 22), ('Kea', 12, -12), ('Milos', -55, -12), ('Paros', -63, -12),
                      ('Amorgos', 11, -13), ('Ios', -34, 24), ('Santorini', -50, 26), ('Anafi', 12, -12)]),
    'dodecanese': (50, [('Rhodes', 10, -13), ('Kos', 11, 20), ('Kalymnos', -108, 12), ('Patmos', 11, -13),
                        ('Astypalaia', 12, 22), ('Karpathos', 12, -13), ('Kasos', -40, 24),
                        ('Kastellorizo', -117, 21)]),
    'evia-sporades': (30, [('Evia', 12, 22), ('Skiathos', -86, 22), ('Skopelos', 12, 24),
                           ('Alonissos', -104, -12), ('Skyros', 12, -12), ('Kyra Panagia', 12, -12)]),
    'saronic-islands': (10, [('Aegina', 12, -12), ('Salamis', 11, -12), ('Agistri', -66, 16),
                             ('Poros', 10, -12), ('Hydra', 12, -12), ('Dokos', -62, -12), ('Spetses', 12, 22)]),
    'north-east-aegean-islands': (50, [('Lesvos', 10, -13), ('Thasos', 10, -12), ('Samothrace', 10, -12),
                                       ('Limnos', 10, -12), ('Agios Efstratios', 10, -12),
                                       ('Chios', 10, -12), ('Psara', -57, -12), ('Samos', -60, -12),
                                       ('Ikaria', -58, -12), ('Fourni', 12, 22)]),
    'kythira-antikythira': (10, [('Kythira', 12, -12), ('Antikythira', -118, 22)]),
}
SPECS.update({region: {'scale': scale, 'labels': labels, 'coast_only': True, 'road_refs': ()}
              for region, (scale, labels) in ISLAND_LABELS.items()})

SPECS.update({
    'via-podiensis': {
        'labels': [('le-puy', 12, -12), ('conques', -85, 24), ('cahors', 12, -12),
                   ('moissac', -75, 24), ('saint-jean', -150, 25)],
        'route': 'regions/via-podiensis/camino-route.geojson',
        'route_label': 'Via Podiensis', 'road_refs': (), 'scale': 50,
    },
    'via-tolosana-camino-aragones': {
        'labels': [('arles', 12, -12), ('montpellier', -120, 25), ('toulouse', 12, -12),
                   ('oloron', -130, 24), ('somport', 12, -12), ('jaca', -45, 24),
                   ('puente', -120, -12)],
        'route': 'regions/via-tolosana-camino-aragones/camino-route.geojson',
        'route_label': 'Via Tolosana / Camino Aragonés', 'road_refs': (), 'scale': 50,
    },
    'via-di-francesco': {
        'labels': [('la-verna', 12, -12), ('gubbio', -75, 24), ('assisi', 12, -12),
                   ('rieti', -55, 24), ('rome', 12, 24)],
        'route': 'regions/via-di-francesco/camino-route.geojson',
        'route_label': 'Via di Francesco', 'road_refs': (), 'scale': 30,
    },
    'camino-ignaciano': {
        'labels': [('loyola', 12, -12), ('laguardia', -105, 24), ('zaragoza', 12, -12),
                   ('lleida', -55, 24), ('montserrat', -120, -12), ('manresa', 12, 24)],
        'route': 'regions/camino-ignaciano/camino-route.geojson',
        'route_label': 'Camino Ignaciano', 'road_refs': (), 'scale': 50,
    },
    'fatima-ways': {
        'labels': [('lisbon', 12, 24), ('nazare', -75, -12),
                   ('coimbra', 12, -12), ('fatima', -65, 24)],
        'route': 'regions/fatima-ways/camino-route.geojson',
        'route_label': 'Fátima Ways', 'road_refs': (), 'scale': 50,
    },
    'quebrada-de-humahuaca': {
        'labels': [('purmamarca', 12, 24), ('tilcara', -75, -12),
                   ('humahuaca', 12, -12), ('hornocal', -95, 24), ('iruya', 12, -12)],
        'road_refs': (), 'scale': 20,
    },
    'mount-kenya': {
        'labels': [('nanyuki', 12, -12), ('sirimon', -80, 24), ('batian', 12, -12),
                   ('naromoru', -95, 24), ('chogoria', 12, -12)],
        'road_refs': (), 'scale': 10,
    },
    'mount-fuji-five-lakes': {
        'labels': [('fuji', 12, 24), ('kawaguchi', -105, -12), ('yamanaka', 12, -12),
                   ('sai', -45, 24), ('shoji', -55, -12), ('motosu', 12, 24)],
        'road_refs': (), 'scale': 10,
    },
    'tiger-leaping-gorge': {
        'labels': [('qiaotou', 12, -12), ('upper-gorge', -155, 24), ('walnut', 12, -12),
                   ('haba', -95, 24), ('lijiang', 12, 24)],
        'road_refs': (), 'scale': 20,
    },
})

# Pending route-corridor editions all carry the same reviewed structural
# metadata.  Their coverage cards show the actual route and the three pinned
# route positions without requiring a bespoke road-label layout for every
# numbered section.
for _region in PENDING_POLYLINE_TRAILS:
    _metadata = profile(_region)
    _west, _south, _east, _north = _metadata['bounds']
    _width_km = (_east - _west) * 111.32 * math.cos(math.radians((_south + _north) / 2))
    _scale = 10 if _width_km < 80 else 20 if _width_km < 170 else 50
    _spec = SPECS.setdefault(_region, {
        'labels': [('start', 12, -12), ('middle', 12, 24), ('finish', -12, -12)],
        'road_refs': (),
        'scale': _scale,
    })
    # A promoted edition may already have an area-map diagram. Retain its
    # contextual roads, but replace stale place keys with the route positions
    # carried by the final trail profile and always draw the reviewed route.
    if any(key not in _metadata['destinations'] for key, _, _ in _spec['labels']):
        _spec['labels'] = [('start', 12, -12), ('middle', 12, 24), ('finish', -12, -12)]
    _spec['route'] = f'regions/{_region}/camino-route.geojson'
    _spec['route_label'] = _metadata['routeOverlayLabel']

for _region in UK_IRELAND_NATIONAL_PARKS:
    _edition = profile(_region)
    _labels = [(key, 10 if index % 2 == 0 else -110, -12 if index % 2 == 0 else 24)
               for index, key in enumerate(key for key in _edition['destinations'] if key != 'island')]
    SPECS[_region] = {'labels': _labels, 'road_refs': (), 'scale': 20}

for _region in UK_IRELAND_TRAILS:
    _edition = profile(_region)
    _labels = [(key, 10 if index % 2 == 0 else -110, -12 if index % 2 == 0 else 24)
               for index, key in enumerate(key for key in _edition['destinations'] if key != 'island')]
    SPECS[_region] = {'labels': _labels, 'road_refs': (), 'scale': 20}

for _region in BRITISH_LONG_ROUTES:
    _edition = profile(_region)
    _labels = [(key, 10 if index % 2 == 0 else -150, -12 if index % 2 == 0 else 24)
               for index, key in enumerate(key for key in _edition['destinations'] if key != 'island')]
    SPECS[_region] = {
        'labels': _labels, 'road_refs': (), 'coast_only': True, 'scale': 20,
        'route': f'regions/{_region}/camino-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in (IRELAND_UK_TRAIL_TRANCHE + UK_IRELAND_NEXT_TRAILS +
                UK_IRELAND_ROUTE_EXPANSION + EUROPE_COMPACT_ROUTES +
                NEXT_ROUTE_PROGRAMME):
    _edition = profile(_region)
    _labels = [(key, 10 if index % 2 == 0 else -150, -12 if index % 2 == 0 else 24)
               for index, key in enumerate(key for key in _edition['destinations'] if key != 'island')]
    _west, _south, _east, _north = _edition['bounds']
    _width_km = (_east - _west) * 111.32 * math.cos(math.radians((_south + _north) / 2))
    _scale = min((5, 10, 20, 30, 50, 100), key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': _labels, 'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in TRANSCAUCASIAN_TRAIL:
    _edition = profile(_region)
    _labels = [(key, 10 if index % 2 == 0 else -150, -12 if index % 2 == 0 else 24)
               for index, key in enumerate(key for key in _edition['destinations'] if key != 'island')]
    SPECS[_region] = {
        'labels': _labels, 'road_refs': (), 'scale': 20,
        'route': f'regions/{_region}/transcaucasian-trail-route.geojson',
        'route_label': 'Transcaucasian Trail',
    }

for _region in OCEANIA_TRAILS:
    _edition = profile(_region)
    _labels = [(key, 10 if index % 2 == 0 else -150, -12 if index % 2 == 0 else 24)
               for index, key in enumerate(key for key in _edition['destinations'] if key != 'island')]
    _west, _south, _east, _north = _edition['bounds']
    _width_km = (_east - _west) * 111.32 * math.cos(math.radians((_south + _north) / 2))
    _scale = min((5, 10, 20, 30, 50, 100), key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': _labels, 'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/oceania-trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in GERMAN_PYRENEES_TRAILS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = (_east - _west) * 111.32 * math.cos(math.radians((_south + _north) / 2))
    _scale = min((5, 10, 20, 30, 50, 100), key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -12), ('middle', 10, 24), ('finish', -12, -12)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

SPECS['gr10-gr11-pyrenees']['labels'] = [
    ('gr10-atlantic', 12, -24), ('gr11-atlantic', 12, 34),
    ('hrp-atlantic', 12, 76),
    ('gr10-mediterranean', -205, -18), ('gr11-mediterranean', -205, 30),
    ('hrp-mediterranean', -205, 72),
]

for _region in FRENCH_GRS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = (_east - _west) * 111.32 * math.cos(math.radians((_south + _north) / 2))
    _scale = min((5, 10, 20, 30, 50, 100), key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('middle', 10, 28), ('finish', -12, -18)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in SPANISH_GRS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = (_east - _west) * 111.32 * math.cos(math.radians((_south + _north) / 2))
    _scale = min((5, 10, 20, 30, 50, 100), key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('middle', 10, 28), ('finish', -12, -18)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in GR_PRIORITY_ROUTES:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = (_east - _west) * 111.32 * math.cos(math.radians((_south + _north) / 2))
    _scale = min((5, 10, 20, 30, 50, 100), key=lambda value: abs(value - _width_km / 5))
    _labels = [(key, 10 if index % 2 == 0 else -150,
                -18 if index % 2 == 0 else 28)
               for index, key in enumerate(
                   key for key in _edition['destinations'] if key != 'island')]
    SPECS[_region] = {
        'labels': _labels, 'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in NEXT_GR_ROUTES:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    _labels = [(key, 10 if index % 2 == 0 else -150,
                -18 if index % 2 == 0 else 28)
               for index, key in enumerate(
                   key for key in _edition['destinations'] if key != 'island')]
    SPECS[_region] = {
        'labels': _labels, 'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in NEXT_EUROPEAN_ROUTES + EUROPE_ROADMAP_ROUTES + NEXT_ROUTE_WAVE:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    _labels = [(key, 10 if index % 2 == 0 else -150,
                -18 if index % 2 == 0 else 28)
               for index, key in enumerate(
                   key for key in _edition['destinations'] if key != 'island')]
    SPECS[_region] = {
        'labels': _labels,
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in WORLDWIDE_FAMOUS_TRAILS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('finish', -12, 24)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in WORLDWIDE_TRAILS_7_14:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('finish', -12, 24)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in FAMOUS_COMPLEX_NINE:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('finish', -12, 24)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in FLORIDA_ICE_AGE_TRAILS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('finish', -12, 24)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in THREE_MAJOR_TRAILS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('finish', -12, 24)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in GLOBAL_GAP_MAPS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    if _edition.get('routeCorridor'):
        _labels = [('start', 10, -18), ('middle', 10, 28),
                   ('finish', -12, -18)]
        _spec = {
            'labels': _labels, 'road_refs': (), 'coast_only': True,
            'scale': _scale,
            'route': f'regions/{_region}/trail-route.geojson',
            'route_label': _edition['routeOverlayLabel'],
        }
    else:
        _labels = [
            (key, 10 if index % 2 == 0 else -135,
             -18 if index % 2 == 0 else 28)
            for index, key in enumerate(
                key for key in _edition['destinations'] if key != 'island')
        ]
        _spec = {'labels': _labels, 'road_refs': (), 'coast_only': True,
                 'scale': _scale}
    SPECS[_region] = _spec

for _region in (*PILGRIMAGE_ROUTES_2026, *ACATENANGO_RELEASE,
                *NORTH_AMERICAN_ROUTE_WAVE, *WORLDWIDE_ROUTE_WAVE,
                *NEXT_WORLDWIDE_ROUTE_WAVE_STANDALONE,
                *BENTON_MACKAYE_TRAIL, *MOUNTAINS_TO_SEA_TRAIL):
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('finish', -12, 24)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in (*NEXT_WORLDWIDE_REGIONAL_MAPS, *REGIONAL_MAPS_FIRST_SIX_NEW,
                *REGIONAL_MAPS_SECOND_SIX_NEW):
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100, 200),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [
            (key, 10 if index % 2 == 0 else -135,
             -18 if index % 2 == 0 else 28)
            for index, key in enumerate(
                key for key in _edition['destinations'] if key != 'island')
        ],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
    }

# These compact parks have several named features within a few kilometres of
# one another. Keep the labels individually reviewed rather than relying on the
# alternating generic offsets used for more widely spaced regional maps.
SPECS['kinabalu-park']['labels'] = [
    ('kundasang', -75, 35), ('lows-peak', -135, -24),
    ('mesilau', -90, -35), ('panalaban', -135, 53),
    ('park-hq', 10, 34), ('poring', 10, -17),
    ('timpohon', 10, -38),
]
SPECS['iztaccihuatl-popocatepetl']['labels'] = [
    ('altzomoni', -125, -13), ('amecameca', -135, 28),
    ('iztaccihuatl', 10, -18), ('la-joya', -135, 43),
    ('paso-cortes', 10, 31), ('popocatepetl', -135, 28),
]
SPECS['andringitra-national-park']['labels'] = [
    ('andriampotsy', 10, -30), ('diavolana', -135, 12),
    ('morarano', 10, -18), ('namoly', -135, -18),
    ('pic-boby', 10, 34), ('tsaranoro', -135, 28),
]

# The Dientes circuit starts and finishes in Puerto Williams; one label is
# clearer than printing the same place twice.
SPECS['dientes-de-navarino']['labels'] = [
    ('start', 10, -18), ('middle', 10, 28),
]

# Separate close endpoints and landmarks so every label remains readable in
# the compact coverage artwork.
SPECS['shikoku-henro']['labels'] = [
    ('start', 10, 28), ('middle', 10, 28), ('finish', -12, -18),
]
SPECS['cordillera-real-condoriri-huayna-potosi']['labels'] = [
    ('condoriri', 10, -18), ('huayna-potosi', -135, 28),
    ('laguna-tuni', 10, -18), ('zongo-pass', 12, 28),
]

# GR68 is a circuit returning to Villefort; do not print overlapping start and
# finish labels or imply a linear endpoint that the formal route does not have.
SPECS['gr68-tour-du-mont-lozere']['labels'] = [
    ('start', 10, -18), ('middle', 10, 28),
]

for _region in ITALIAN_ROUTE_TRAILS:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('middle', 10, 28),
                   ('finish', -12, -18)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

for _region in SENTIERO_ITALIA:
    _edition = profile(_region)
    _west, _south, _east, _north = _edition['bounds']
    _width_km = ((_east - _west) * 111.32
                 * math.cos(math.radians((_south + _north) / 2)))
    _scale = min((5, 10, 20, 30, 50, 100),
                 key=lambda value: abs(value - _width_km / 5))
    SPECS[_region] = {
        'labels': [('start', 10, -18), ('middle', 10, 28),
                   ('finish', -12, -18)],
        'road_refs': (), 'coast_only': True, 'scale': _scale,
        'route': f'regions/{_region}/trail-route.geojson',
        'route_label': _edition['routeOverlayLabel'],
    }

# GR367 includes a formal alternative and GR400 is a five-loop network. Use
# their meaningful endpoints/extremes instead of inventing one linear midpoint.
SPECS['gr367-sentier-cathare']['labels'] = [
    ('start', -12, -12), ('finish', 10, -12),
]
SPECS['gr400-volcan-cantalien']['labels'] = [
    ('start', 10, -12), ('finish', 10, 28),
]

SPECS['south-west-coast-path']['labels'] = [
    ('minehead', 10, -12), ('st-ives', -110, 24), ('plymouth', 10, -12),
    ('weymouth', 10, 30), ('south-haven', -220, -30),
]
SPECS['dingle-way']['labels'] = [
    ('tralee', 10, -12), ('dingle', 10, 34),
    ('dunquin', -130, -18), ('castlegregory', -110, 24),
]
SPECS['wicklow-way']['labels'] = [
    ('marlay', -180, 24), ('glendalough', -210, -30),
    ('glenmalure', 10, 40), ('clonegal', 10, -12),
]


def geometry_parts(geometry, kind):
    if geometry.is_empty:
        return
    if geometry.geom_type == kind:
        yield geometry
    elif hasattr(geometry, 'geoms'):
        for part in geometry.geoms:
            yield from geometry_parts(part, kind)


@lru_cache(maxsize=1)
def country_boundary_geometries():
    """Return pinned, worldwide Natural Earth land-boundary linework."""
    data = json.loads(COUNTRY_BOUNDARIES.read_text())
    if data.get('sourceSHA256') != '74d9c16229c095fde65943a9919e337682f044bcebccb120764f38edf3b70f4a':
        raise ValueError('Country-boundary provenance is missing or changed')
    return tuple(shape(feature['geometry']) for feature in data['features'])


def fitted_scale(width_km, map_width, preferred):
    """Choose a truthful round scale that fits the reserved footer column."""
    maximum_km = width_km * 105 / map_width
    available = [value for value in NICE_SCALE_KM if value <= maximum_km + 1e-9]
    scale_km = min(preferred, max(available)) if available else NICE_SCALE_KM[0]
    pixels = map_width * scale_km / width_km
    label = f'{scale_km:g} km' if scale_km >= 1 else f'{scale_km * 1000:g} m'
    label_width = len(label) * 13
    scale_end = 826 - label_width - 12
    return scale_km, pixels, scale_end - pixels, scale_end + 12, label


def country_boundary_paths(frame, path_line, tolerance):
    """Project country boundaries intersecting a coverage-card frame."""
    paths = []
    for boundary in country_boundary_geometries():
        if not boundary.intersects(frame):
            continue
        clipped = boundary.intersection(frame).simplify(tolerance, preserve_topology=True)
        paths.extend(path_line(line.coords) for line in geometry_parts(clipped, 'LineString')
                     if len(line.coords) > 1)
    return paths


def style_country_boundary_layer(source):
    """Turn raw border paths into a cased symbol and add an explanatory key."""
    if 'class="country-border-key"' in source:
        return source

    # Bring the small set of older, manually reviewed border paths under the
    # same symbol as newly projected Natural Earth paths.
    source = re.sub(
        r'<path d="([^"]+)" fill="none" stroke="#71657b" stroke-width="2" '
        r'stroke-dasharray="6 5"/>',
        r'<path class="country-border" d="\1"/>', source,
    )
    border = re.compile(
        r'<path class="country-border" d="([^"]+)"(?: fill="none" stroke="#6f665b" '
        r'stroke-width="2" stroke-dasharray="7 5" stroke-linecap="round")?/>'
    )

    def cased(match):
        path = match.group(1)
        return (
            f'<g class="country-border-lines"><path d="{path}" fill="none" stroke="#fffefa" '
            'stroke-width="5.5" stroke-linecap="round"/>'
            f'<path class="country-border" d="{path}" fill="none" stroke="#5d4b3d" '
            'stroke-width="2.4" stroke-dasharray="9 4 2 4" stroke-linecap="round"/></g>'
        )

    source, count = border.subn(cased, source)
    if not count:
        return source
    key = (
        '<g class="country-border-key" font-family="Arial,sans-serif" font-size="17" '
        'font-weight="700" fill="#1c3026"><rect x="14" y="13" width="166" height="38" '
        'rx="8" fill="#fffefa" fill-opacity=".9"/>'
        '<path d="M27 32H66" fill="none" stroke="#fffefa" stroke-width="5.5"/>'
        '<path d="M27 32H66" fill="none" stroke="#5d4b3d" stroke-width="2.4" '
        'stroke-dasharray="9 4 2 4"/><text x="76" y="38">Country border</text></g>'
    )
    compass = ('<g fill="#1c3026" font-family="Arial,sans-serif" font-size="23" '
               'font-weight="700" text-anchor="middle">')
    if compass not in source:
        raise ValueError('Cannot place the country-border key')
    return source.replace(compass, key + compass, 1)


def mapped_context(region, frame, spec):
    """Read the map build's coastline and selected features from its locked OSM extract."""
    import osmium

    topography = ROOT / 'build' / f'{region}-topography' / 'land.geojson'
    coastline = json.loads(topography.read_text())
    land = unary_union([shape(feature['geometry']).intersection(frame)
                        for feature in coastline['features']])
    if spec.get('coast_only'):
        return land, [], [], []
    directory = ROOT / 'regions' / region
    source = json.loads((directory / 'sources.lock.json').read_text())['osm']
    extract = ROOT / source['path']
    if digest(extract) != source['sha256']:
        raise ValueError(f'Coverage context source changed for {region}')
    refs = set(spec['road_refs'])
    road_names = set(spec.get('road_names', ()))
    river_names = set(spec.get('river_names', ()))
    lake_relation = spec.get('lake_relation')
    tolerance = max(frame.bounds[2] - frame.bounds[0], frame.bounds[3] - frame.bounds[1]) / 950
    roads, rivers, waters, shoreline_water = [], [], [], []
    factory = osmium.geom.GeoJSONFactory()

    class Context(osmium.SimpleHandler):
        def way(self, way):
            tags = way.tags
            name = tags.get('name:en') or tags.get('name')
            if tags.get('highway') and (name in road_names or refs.intersection(tags.get('ref', '').split(';'))):
                target = roads
            elif tags.get('waterway') == 'river' and name in river_names:
                target = rivers
            else:
                return
            line = shape(json.loads(factory.create_linestring(way)))
            target.extend(geometry_parts(line.intersection(frame), 'LineString'))

        def area(self, area):
            if area.tags.get('natural') != 'water' and area.tags.get('landuse') != 'reservoir':
                return
            required_lake = not area.from_way() and area.orig_id() == lake_relation
            try:
                geometry = shape(json.loads(factory.create_multipolygon(area)))
            except RuntimeError as error:
                if required_lake or not str(error).startswith('invalid area'):
                    raise
                return
            if required_lake:
                shoreline_water.append(geometry.intersection(frame))
                return
            if geometry.area >= frame.area / 3000 and geometry.is_valid:
                waters.extend(p for p in geometry_parts(geometry.intersection(frame), 'Polygon')
                              if p.area >= frame.area / 3000)

    Context().apply_file(str(extract), locations=True, idx='flex_mem')
    if lake_relation:
        lake = unary_union(shoreline_water)
        if lake.is_empty:
            raise ValueError(f'{region}: missing lake shoreline from OSM relation {lake_relation}')
        land = land.difference(lake)

    def merged_lines(lines):
        if len(lines) > 1:
            lines = list(geometry_parts(linemerge(lines), 'LineString'))
        return [line.simplify(tolerance).coords for line in lines if line.length > tolerance]

    return land, waters, merged_lines(rivers), merged_lines(roads)


def coverage_svg(region):
    metadata = profile(region)
    spec = SPECS[region]
    west, south, east, north = metadata['bounds']
    pad_x, pad_y, map_width, map_height = 50, 30, 740, 390
    middle_latitude = (south + north) / 2
    longitude_scale = math.cos(math.radians(middle_latitude))
    if region in (*US_PARK_WALKING, *NORDIC_ATLANTIC_WALKING):
        aspect = (east - west) * longitude_scale / (north - south)
        map_width, map_height = min(map_width, map_height * aspect), min(map_height, map_width / aspect)
        pad_x, pad_y = (840 - map_width) / 2, (450 - map_height) / 2

    def point(coordinate):
        x = pad_x + (coordinate[0] - west) / (east - west) * map_width
        y = pad_y + (north - coordinate[1]) / (north - south) * map_height
        return x, y

    def path_line(coordinates, close=False):
        values = [point(coordinate) for coordinate in coordinates]
        return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in values) + ('Z' if close else '')

    def geometry_path(geometry):
        tolerance = max(east - west, north - south) / 700
        geometry = geometry.simplify(tolerance, preserve_topology=True)
        pieces = []
        for polygon in geometry_parts(geometry, 'Polygon'):
            pieces.append(path_line(polygon.exterior.coords, True))
            pieces.extend(path_line(ring.coords, True) for ring in polygon.interiors)
        return ' '.join(pieces)

    coverage = shape(json.loads((ROOT / 'regions' / region / 'garmin/render-coverage.geojson').read_text())['features'][0]['geometry'])
    label = escape(metadata['label'])
    background = spec.get('land_fill', '#f5f3e9')
    layers = [f'<rect width="840" height="450" fill="#d7e9ef"/>']
    if 'road_refs' in spec:
        x_margin = pad_x * (east - west) / map_width
        y_margin = pad_y * (north - south) / map_height
        frame = box(west - x_margin, south - y_margin, east + x_margin, north + y_margin)
        land, waters, rivers, roads = mapped_context(region, frame, spec)
        layers.append(f'<path d="{geometry_path(land)}" fill="{background}" stroke="#8faab1" stroke-width="1.7" fill-rule="evenodd"/>')
        layers.extend(f'<path d="{geometry_path(water)}" fill="#b9dce8" stroke="#88b7c7" stroke-width="1.6" fill-rule="evenodd"/>' for water in waters)
    elif land := spec.get('land'):
        layers.extend(f'<path d="{path_line(polygon, True)}" fill="{background}" stroke="#8faab1" stroke-width="1.7"/>' for polygon in land)
    else:
        layers.append(f'<rect x="0" y="0" width="840" height="450" fill="{background}"/>')
    if 'road_refs' not in spec:
        rivers, roads = spec.get('rivers', []), spec.get('roads', [])
    layers.extend(f'<path d="{path_line(polygon, True)}" fill="#b9dce8" stroke="#88b7c7" stroke-width="1.6"/>' for polygon in spec.get('waters', []))
    layers.extend(f'<path d="{path_line(line)}" fill="none" stroke="#9bc8d7" stroke-width="5" stroke-linecap="round"/>' for line in rivers)
    for road in roads:
        road_path = path_line(road)
        layers.append(f'<path d="{road_path}" fill="none" stroke="#fffefa" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')
        layers.append(f'<path d="{road_path}" fill="none" stroke="#b68a57" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>')
    if spec.get('coast_only') or spec.get('lake_relation'):
        covered_land = geometry_path(land.intersection(coverage))
        layers.append(f'<path d="{covered_land}" fill="#55a265" fill-opacity=".31" fill-rule="evenodd"/>')
        layers.append(f'<path d="{geometry_path(coverage)}" fill="none" stroke="#146b35" stroke-width="2.6" stroke-dasharray="8 5" stroke-linejoin="round"/>')
    else:
        layers.append(f'<path d="{geometry_path(coverage)}" fill="#55a265" fill-opacity=".26" stroke="#146b35" stroke-width="3.3" stroke-linejoin="round" fill-rule="evenodd"/>')
    boundary_paths = country_boundary_paths(
        box(west, south, east, north), path_line,
        max(east - west, north - south) / 1400,
    )
    layers.extend(
        f'<path class="country-border" d="{path}" fill="none" stroke="#6f665b" '
        'stroke-width="2" stroke-dasharray="7 5" stroke-linecap="round"/>'
        for path in boundary_paths
    )
    route_path = spec.get('route')
    route_label = spec.get('route_label', 'Jordan Trail')
    if reviewed_trail := spec.get('reviewed_trail'):
        route_path = f'regions/{region}/reviewed-trail.geojson'
        route_label = reviewed_trail
    if route_path:
        route = json.loads((ROOT / route_path).read_text())
        for feature in route['features']:
            geometry = shape(feature['geometry']).simplify(.001, preserve_topology=True)
            lines = geometry.geoms if geometry.geom_type == 'MultiLineString' else (geometry,)
            layers.extend(f'<path d="{path_line(line.coords)}" fill="none" stroke="#7337a8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>' for line in lines)

    destinations = metadata['destinations']
    destination_labels = metadata['destinationLabels']
    labels = []
    for key, dx, dy in spec['labels']:
        x, y = point(destinations[key][:2])
        label_text = spec.get('label_text', {}).get(key, destination_labels[key])
        label_x = x + dx
        anchor = ''
        # Keep manually positioned labels inside the clipped map frame. The
        # conservative width estimate is only used at an edge; interior labels
        # retain their reviewed offsets.
        estimated_width = len(label_text) * 11.5
        if label_x < 10:
            label_x = x + 12
        elif label_x + estimated_width > 830:
            label_x = x - 12
            anchor = ' text-anchor="end"'
        labels.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5"/><text x="{label_x:.1f}" y="{y + dy:.1f}"{anchor}>{escape(label_text)}</text>')
    road_labels = []
    for text, longitude, latitude in spec.get('road_labels', []):
        x, y = point((longitude, latitude))
        road_labels.append(f'<text x="{x:.1f}" y="{y:.1f}" transform="rotate(-8 {x:.1f} {y:.1f})">{escape(text)}</text>')

    width_km = (east - west) * 111.32 * longitude_scale
    scale_km, scale_pixels, scale_start, scale_label_x, scale_label = fitted_scale(
        width_km, map_width, spec['scale'],
    )
    footer_route = ''
    if route_path:
        route_font_size = min(22, max(14, 285 / max(len(route_label) * .56, 1)))
        footer_route = (f'<g font-size="{route_font_size:.1f}"><path d="M270 474H305" '
                        'stroke="#7337a8" stroke-width="5" stroke-linecap="round"/>'
                        f'<text x="317" y="482">{escape(route_label)}</text></g>')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 498" role="img">
<title>{label} map coverage</title>
<defs><clipPath id="map"><rect width="840" height="450"/></clipPath></defs>
<g clip-path="url(#map)">{''.join(layers)}
<g fill="#1c3026" stroke="#fffefa" stroke-width="4" paint-order="stroke" stroke-linejoin="round" font-family="Arial,sans-serif" font-size="21" font-weight="700">{''.join(labels)}</g>
<g fill="#765f43" stroke="#fffefa" stroke-width="3" paint-order="stroke" font-family="Arial,sans-serif" font-size="17" font-weight="700">{''.join(road_labels)}</g>
<g fill="#1c3026" font-family="Arial,sans-serif" font-size="23" font-weight="700" text-anchor="middle"><rect x="784" y="13" width="43" height="62" rx="9" fill="#fffefa" fill-opacity=".88"/><text x="805.5" y="39">N</text><path d="M805.5 46l-8 18 8-5 8 5z"/></g></g>
<g font-family="Arial,sans-serif" font-size="22" fill="#1c3026"><rect y="450" width="840" height="48" fill="#fafbf7"/><path d="M0 450H840" stroke="#c8d5c6"/><rect x="20" y="464" width="25" height="20" rx="3" fill="#c2ddbf" stroke="#146b35" stroke-width="2.5"/><text x="57" y="482">Map coverage</text>{footer_route}<path class="map-scale" d="M{scale_start:.1f} 467v12h{scale_pixels:.1f}v-12" fill="none" stroke="#1c3026" stroke-width="2.5"/><text class="map-scale-label" x="{scale_label_x:.1f}" y="482">{scale_label}</text></g></svg>\n'''
    return style_country_boundary_layer(svg)


def modernize_coverage_svg(region, source):
    """Add current borders and a collision-safe scale to an older bespoke graphic."""
    metadata = profile(region)
    west, south, east, north = metadata['bounds']

    def point(coordinate):
        return (50 + (coordinate[0] - west) / (east - west) * 740,
                30 + (north - coordinate[1]) / (north - south) * 390)

    def path_line(coordinates):
        values = [point(coordinate) for coordinate in coordinates]
        return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in values)

    # Earlier bespoke cards sometimes already carried a reviewed international
    # border. Keep that linework; otherwise add the same pinned layer as the
    # generated cards.
    if 'class="country-border"' not in source and '#71657b' not in source:
        paths = country_boundary_paths(
            box(west, south, east, north), path_line,
            max(east - west, north - south) / 1400,
        )
        if paths:
            layer = ''.join(
                f'<path class="country-border" d="{path}" fill="none" stroke="#6f665b" '
                'stroke-width="2" stroke-dasharray="7 5" stroke-linecap="round"/>'
                for path in paths
            )
            source, count = re.subn(
                r'(<g fill="#1c3026" stroke="#fffefa")', layer + r'\1', source, count=1,
            )
            if count != 1:
                raise ValueError(f'{region}: cannot place country-boundary layer')

    source = style_country_boundary_layer(source)
    if 'class="map-scale"' in source:
        return source
    middle_latitude = (south + north) / 2
    width_km = (east - west) * 111.32 * math.cos(math.radians(middle_latitude))
    match = re.search(
        r'<path d="M[-0-9.]+ 467v12h[-0-9.]+v-12" '
        r'fill="none" stroke="#1c3026" stroke-width="2.5"/>\s*'
        r'<text x="[-0-9.]+" y="483">([0-9.]+) km</text>',
        source,
    )
    if not match:
        raise ValueError(f'{region}: cannot find legacy coverage-card scale')
    preferred = float(match.group(1))
    _, pixels, scale_start, label_x, label = fitted_scale(width_km, 740, preferred)
    replacement = (
        f'<path class="map-scale" d="M{scale_start:.1f} 467v12h{pixels:.1f}v-12" '
        'fill="none" stroke="#1c3026" stroke-width="2.5"/>'
        f'<text class="map-scale-label" x="{label_x:.1f}" y="483">{label}</text>'
    )
    return source[:match.start()] + replacement + source[match.end():]


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument('--region', choices=sorted(SPECS), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(coverage_svg(args.region))
