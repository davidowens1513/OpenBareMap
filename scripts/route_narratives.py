"""Narrative copy and authoritative links for route-edition pages."""

from functools import lru_cache
import json
import re

from national_park_routes import ROUTE_NATIONAL_PARKS, SECTION_NATIONAL_PARKS, park_sentence
from openbaremap import ROOT
from regions import profile, region_path, route_overlay_id


# These fill the small number of route families whose original build records predate
# boundary-source references.  Links point to the route body, land manager or public
# agency responsible for the current route information.
ROUTE_LINKS = {
    'camino-frances': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-portugues': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-del-norte': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-primitivo': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-ingles': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-de-invierno': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-sanabres': 'https://santiago.es/en/camino-de-santiago/routes',
    'rota-vicentina': 'https://rotavicentina.com/en/walking/',
    'lycian-way': 'https://cultureroutesinturkey.com/the-lycian-way/books-maps-apps/',
    'via-transilvanica-terra-saxonum': 'https://www.viatransilvanica.com/en/',
    'john-muir-trail': 'https://www.nps.gov/yose/planyourvisit/jmt.htm',
    'gr20': 'https://www.visit-corsica.com/en/Explore-Corsica/Our-inspirations/Sports-inspiration/Hiking-and-the-mountains',
    'tour-du-mont-blanc': 'https://www.montourdumontblanc.com/en/the-route',
    'laugavegur-fimmvorduhals': 'https://www.fi.is/en/hiking-trails/trails/laugavegur',
    'maclehose-trail': 'https://www.discoverhongkong.com/eng/explore/great-outdoor/wellness/maclehose-trail.html',
    'sunshine-coast-trail': 'https://sunshinecoasttrail.com/',
    'chilkoot-trail': 'https://www.nps.gov/klgo/planyourvisit/planning-your-hike.htm',
    'camino-del-mayab': 'https://caminodelmayab.com/',
    'south-coast-track': 'https://parks.tas.gov.au/explore-our-parks/southwest-national-park/south-coast-track',
    'travessia-petropolis-teresopolis': 'https://www.gov.br/icmbio/pt-br/assuntos/unidade-de-conservacao/unidades-de-biomas/mata-atlantica/lista-de-ucs/parna-da-serra-dos-orgaos/guia-do-visitante/guia-do-visitante-1/o-que-fazer/travessia-petropolis-teresopolis',
    'fish-river-canyon-trail': 'https://www.nwr.com.na/activities/',
}

FAMILY_LINKS = {
    'north-country-trail': 'https://northcountrytrail.org/the-trail/hike-resources/',
    'superior-hiking-trail': 'https://superiorhiking.org/thru-hiking/',
    'international-appalachian-trail': 'https://iat-sia.org/the-trail/',
    'jirisan-dulle-gil': 'https://www.korea.net/K-InfoHub/SubMainDetail/view?articleId=4011&headwordCd=47&headwordGroupCd=22&pageIndex=1',
    'benton-mackaye-trail': 'https://bmta.org/discover-the-trail/',
    'mountains-to-sea-trail': 'https://mountainstoseatrail.org/the-trail/map/',
    'national-blue-trail': 'https://www.kektura.hu/okt-szakaszok',
    'snp-trail': 'https://www.cestahrdinov.sk/cesta-hrdinov-snp/',
    'kom-emine': 'https://www.era-ewv-ferp.org/e-paths/e3/e3-in-bulgaria/',
    'haervejen': 'https://udinaturen.dk/rute/vandrerute/?routeid=67d3512a-3dc0-11ef-8def-0d9dc0953e61',
    'baltic-forest-trail': 'https://baltictrails.eu/en/forest/route/info',
    'via-francigena': 'https://www.viefrancigene.org/en/',
    'appalachian-trail': 'https://appalachiantrail.org/explore/hike-the-a-t/',
    'pacific-crest-trail': 'https://www.pcta.org/discover-the-trail/',
    'continental-divide-trail': 'https://cdtcoalition.org/explore-the-trail/',
    'via-alpina-red-trail': 'https://www.via-alpina.org/via-alpina/',
    'wales-coast-path': 'https://www.walescoastpath.gov.uk/plan-your-visit/interactive-coast-path-map/?lang=en',
    'arizona-trail': 'https://aztrail.org/explore/',
    'pacific-northwest-trail': 'https://www.pnt.org/pnta/know-before-you-go/',
    'new-zealand-great-walks': 'https://www.doc.govt.nz/parks-and-recreation/things-to-do/walking-and-tramping/great-walks/',
    'st-olav-ways': 'https://www.pilegrimsleden.no/en',
    'heysen-trail': 'https://heysentrail.asn.au/heysen-trail/',
    'jordan-trail': 'https://www.jordantrail.org/',
    'baltic-coastal-hiking': 'https://baltictrails.eu/en/coastal/route/info',
    'via-czechia-north': 'https://viaczechia.cz/north-trail/',
    'main-sudetes-trail': 'https://turystyczna.szklarskaporeba.pl/en/3131-szklarskaporeba-the-main-sudeten-trail',
    'bohusleden': 'https://bohusleden.westswedentrails.se/en',
    'via-dinarica-white-trail': 'https://viadinarica.com/',
    'torres-del-paine-treks': 'https://parquetorresdelpaine.cl/recomendaciones-para-su-viaje-2026/',
}

# A few early route builds used numbered packaging anchors instead of place names.
# These public-facing highlights are taken from the linked route bodies and land managers.
ROUTE_WAYPOINTS = {
    'north-downs-way': ('Farnham', 'Guildford', 'Box Hill', 'Canterbury', 'Dover'),
    'speyside-way': ('Buckie', 'Fochabers', 'Craigellachie', 'Aviemore', 'Newtonmore'),
    'burren-way': ('Lahinch', 'Cliffs of Moher', 'Doolin', 'Ballyvaughan', 'Corofin'),
    'sheeps-head-way': ('Bantry', 'Durrus', 'Ahakista', 'Kilcrohane', 'Sheep’s Head'),
    'glyndwrs-way': ('Knighton', 'Llanidloes', 'Machynlleth', 'Lake Vyrnwy', 'Welshpool'),
    'peddars-way-norfolk-coast-path': (
        'Knettishall Heath', 'Castle Acre', 'Hunstanton', 'Wells-next-the-Sea', 'Cromer',
    ),
    'western-way-galway': ('Oughterard', 'Maam', 'Lough Inagh', 'Leenaun'),
    'western-way-mayo': ('Leenaun', 'Westport', 'Newport', 'Bellacorick', 'Ballycastle'),
    'causeway-coast-way': ('Portstewart', 'Portrush', 'Giant’s Causeway', 'Ballintoy', 'Ballycastle'),
    'yorkshire-wolds-way': ('Hessle', 'Market Weighton', 'Fridaythorpe', 'Filey'),
    'pennine-bridleway': ('Middleton Top', 'Peak District', 'Settle', 'Mary Towneley Loop', 'Ravenstonedale'),
    'john-muir-way': ('Helensburgh', 'Loch Lomond', 'Falkirk', 'Edinburgh', 'Dunbar'),
    'fife-coastal-path': ('Kincardine', 'North Queensferry', 'St Andrews', 'Newport-on-Tay', 'Newburgh'),
    'rob-roy-way': ('Drymen', 'Aberfoyle', 'Callander', 'Killin', 'Pitlochry'),
    'st-cuthberts-way': ('Melrose', 'St Boswells', 'Kirk Yetholm', 'Wooler', 'Lindisfarne'),
    'mourne-way': ('Newcastle', 'Tollymore Forest', 'Spelga', 'Rostrevor'),
    'national-famine-way': ('Strokestown', 'Clondra', 'Mullingar', 'Maynooth', 'Dublin'),
    'kintyre-way': ('Tarbert', 'Carradale', 'Campbeltown', 'Southend', 'Machrihanish'),
    'arran-coastal-way': ('Brodick', 'Lochranza', 'Blackwaterfoot', 'Whiting Bay'),
    'loch-lomond-cowal-way': ('Portavadie', 'Tighnabruaich', 'Strachur', 'Arrochar', 'Inveruglas'),
    'borders-abbeys-way': ('Kelso', 'Jedburgh', 'Hawick', 'Selkirk', 'Melrose'),
    'romans-reivers-route': ('Ae', 'Beattock', 'Eskdalemuir', 'Hawick'),
    'barrow-way': ('Robertstown', 'Rathangan', 'Athy', 'Carlow', 'St Mullins'),
    'royal-canal-way': ('Dublin', 'Maynooth', 'Mullingar', 'Abbeyshrule', 'Cloondara'),
    'sligo-way': ('Lough Talt', 'Collooney', 'Lough Gill', 'Dromahair'),
    'south-leinster-way': ('Kildavin', 'Borris', 'Graiguenamanagh', 'Inistioge', 'Carrick-on-Suir'),
    'blackwater-way': ('Clogheen', 'Fermoy', 'Mallow', 'Millstreet', 'Shrone'),
    'mullerthal-trail': ('Echternach', 'Rosport', 'Berdorf', 'Müllerthal', 'Beaufort', 'Larochette'),
    'sormlandsleden': ('Stockholm region', 'Södertälje', 'Nyköping', 'Katrineholm'),
    'rothaarsteig': ('Brilon', 'Winterberg', 'Kahler Asten', 'Dillenburg'),
    'camino-del-salvador': ('León', 'La Robla', 'Pajares', 'Oviedo'),
    'torres-del-paine-w-trek': ('Central sector', 'Grey Glacier', 'French Valley', 'Base Torres'),
    'torres-del-paine-o-circuit': ('Central sector', 'Dickson', 'John Gardner Pass', 'Grey Glacier'),
}

ROUTE_WARNINGS = {
    'arran-coastal-way': (
        'Some coastal sections are tidal or rough underfoot, so current '
        'official route and tide advice should be checked before walking.'),
    'barrow-way': (
        'Canal and river works can cause temporary diversions; consult current '
        'Sport Ireland and Waterways Ireland notices.'),
    'royal-canal-way': (
        'Waterways works can cause temporary diversions; consult current Sport '
        'Ireland and Waterways Ireland notices.'),
    'south-leinster-way': (
        'Sport Ireland currently records a closure between Carrick-on-Suir and '
        'Piltown; consult the current official notice before walking.'),
    'torres-del-paine-w-trek': (
        'Park reservations are required. Seasonal closures, weather controls '
        'and guide requirements can change, so check the current CONAF bulletin.'),
    'torres-del-paine-o-circuit': (
        'Park reservations are required. The O Circuit is seasonal and includes '
        'controlled one-way sections; check the current CONAF bulletin.'),
}

# Route character belongs to the walk, not to the packaging.  Multi-map routes share
# this researched overview while their individual pages add their own termini and
# waypoints.  Standalone entries below cover routes whose character is not obvious
# from their title alone.
ROUTE_CONTEXTS = {
    'national-blue-trail': 'Hungary’s National Blue Trail crosses the country from the Austrian border to the Zemplén hills, joining volcanic uplands, beech forest, villages, castles and the Danube-side capital in one continuous blue-blazed journey.',
    'snp-trail': 'The Cesta hrdinov SNP follows Slovakia’s long mountain axis from Devín to Dukla, linking the White Carpathians, central highlands, Low Tatras and eastern ranges while commemorating the Slovak National Uprising.',
    'kom-emine': 'The classic Kom–Emine traverse follows the crest of Bulgaria’s Balkan Mountains from Mount Kom to the Black Sea at Cape Emine, combining high ridges, forest, remote passes and a final descent to the coast.',
    'haervejen': 'Hærvejen follows the historic north–south travel corridor of Jutland, using heath, woodland, old lanes and open farmland between the German border and the route’s two northern branches.',
    'baltic-forest-trail': 'The Baltic Forest Trail is the E11 long-distance route through Lithuania, Latvia and Estonia, connecting national parks, lake districts, forest villages and historic towns between Lazdijai, Rīga and Tallinn.',
    'via-francigena': 'This historic pilgrimage crosses the North Downs, the plains of northern France, the Swiss Jura and the Alps before continuing through Italy towards Rome, the Adriatic coast and the heel of Puglia.',
    'via-de-la-plata': 'Roman roads, broad Extremaduran landscapes and the historic cities of Mérida, Cáceres, Salamanca and Zamora give this northbound Camino its distinctive character.',
    'camino-mozarabe': 'The southern approaches begin in several Andalusian cities, cross olive country and the interior ranges, then converge on Córdoba before continuing to Mérida and the Vía de la Plata.',
    'appalachian-trail': 'The trail follows the Appalachian spine through wooded ridges, rocky summits, pastoral valleys and long wilderness stretches on its journey between Georgia and Maine.',
    'pacific-crest-trail': 'Its northbound journey links the desert ranges of Southern California, the high Sierra Nevada and the volcanic Cascades before reaching the Canadian border.',
    'transcaucasian-trail': 'These published sections explore the highlands of Armenia, Georgia and Azerbaijan, combining mountain passes, remote villages, forested valleys and open Caucasus landscapes.',
    'bibbulmun-track': 'The track travels through Western Australia’s jarrah and karri forests before reaching the inlets, beaches and granite headlands of the south coast.',
    'australian-alps-walking-track': 'This demanding high-country journey crosses alpine plateaux, eucalyptus forest and remote mountain country between Victoria and the Australian Capital Territory.',
    'te-araroa': 'New Zealand’s long trail moves from northern beaches and volcanic country through river valleys and farmland to the Southern Alps and the open landscapes of Southland.',
    'continental-divide-trail': 'Following the watershed of the Rocky Mountains, the route alternates between desert, high passes, broad basins and major wilderness areas from New Mexico to Montana.',
    'via-alpina-red-trail': 'The Red Trail makes a long traverse of the Alpine arc, linking the limestone ranges of Slovenia and Austria with the central and western Alps before descending towards Monaco.',
    'gr34': 'Brittany’s old customs path keeps close to the sea, rounding rocky headlands and estuaries while linking fishing ports, beaches, islands and long stretches of cliff-lined coast.',
    'gr92': 'The GR92 follows Spain’s Mediterranean side in a series of established sections, moving between the Catalan coast, Valencian landscapes, Murcia and Andalucía.',
    'gr5': 'From Lake Geneva the GR5 climbs into the Alps, crossing major valleys and passes through Savoie and the southern ranges before its final descent to the Mediterranean at Nice.',
    'gr131': 'Each island section explores a different volcanic landscape, from lava fields and calderas to pine forest, high ridges and ocean-facing slopes across the Canary Islands.',
    'wales-coast-path': 'The route follows the full Welsh coastline through Dee and Menai shores, the Llŷn Peninsula, Cardigan Bay, Pembrokeshire and the industrial and limestone coasts of the south.',
    'arizona-trail': 'The trail crosses Arizona from the Sonoran Desert to the high country around Flagstaff, passing through the Grand Canyon before continuing across the Kaibab Plateau to Utah.',
    'pacific-northwest-trail': 'This coast-to-mountains journey crosses the northern Rockies and Cascades, reaches Puget Sound, then finishes among the rainforest and Pacific beaches of the Olympic Peninsula.',
    'heysen-trail': 'The Heysen Trail leaves the Fleurieu Peninsula, crosses the Mount Lofty and Mid North country, and finishes among the rugged ranges and gorges of the Flinders.',
    'pennine-way': 'England’s classic upland trail follows the Pennine backbone across moorland, limestone dales and high fells before crossing the Cheviots to the Scottish border.',
    'offas-dyke-path': 'The route shadows the great earthwork along the English–Welsh border, combining wooded valleys, open ridges, historic market towns and the hills of the Marches.',
    'southern-upland-way': 'Scotland’s coast-to-coast trail crosses Galloway, the Lowther Hills and the Border country, moving through forests, open moorland and long, quiet upland stages.',
    'western-way': 'The Western Way travels through Connemara and Mayo, linking lake country, mountain passes, Atlantic valleys and the broad boglands around the Nephin ranges.',
    'colorado-trail': 'The trail crosses the Colorado Rockies through forests, high passes and alpine tundra, with the Collegiate East and West alternatives forming its central mountain section.',
    'great-divide-trail': 'Canada’s Great Divide Trail follows the crest of the Rockies through the national parks and increasingly remote wilderness north of Jasper towards Kakwa.',
    'bruce-trail': 'The main trail follows the Niagara Escarpment through woodland, farmland, cliff country and Georgian Bay landscapes on its journey to the Bruce Peninsula.',
    'nordkalottleden': 'This Arctic route crosses Norway, Sweden and Finland through birch forest, open tundra, lake country and exposed mountain passes, with long distances between settlements.',
    'alpe-adria-trail': 'Beginning beneath the Grossglockner, the trail follows valleys and mountain foothills through Austria, Slovenia and Italy before reaching the Adriatic near Muggia.',
    'trans-bhutan-trail': 'The restored east–west trail links dzongs, villages, forests and high passes across Bhutan, following historic paths once used by messengers, pilgrims and traders.',
    'long-trail': 'Vermont’s Long Trail keeps to the Green Mountains, crossing wooded summits, gaps and ridgelines between Massachusetts and the Canadian border.',
    'jordan-trail': 'The route crosses Jordan from the green northern hills through Dana, Petra and the desert landscapes of Wadi Rum before finishing beside the Red Sea at Aqaba.',
    'pekoe-trail': 'Sri Lanka’s tea-country trail winds through estates, mountain villages, forest and high plateaux, linking the Central Highlands from the Kandy area towards Nuwara Eliya.',
    'sentiero-italia': 'Sentiero Italia makes an immense journey through Sardinia, Sicily, the Apennines and the Alps, joining regional paths into a continuous traverse of Italy’s mountain backbone.',
    'pieterpad': 'The Netherlands’ best-known long-distance walk runs south through heath, woodland, river country and rural landscapes from Groningen to the hills of Limburg.',
    'slovenian-mountain-trail': 'The route crosses Slovenia’s Pohorje, Kamnik–Savinja and Julian Alps before continuing through Karst country to the Adriatic, linking many of the nation’s best-known summits and huts.',
    'main-beskid-trail': 'Poland’s red-blazed Beskid route follows the Carpathian ranges through wooded ridges, mountain villages and broad uplands between the Silesian Beskids and the Bieszczady.',
    'gr99': 'The Camino Natural del Ebro follows Spain’s longest river from its Cantabrian headwaters through gorges, vineyards, historic towns and dry lowlands to the delta.',
    'gr4': 'The GR4 crosses France from the Atlantic towards Provence, travelling through the limestone country of Périgord, the volcanic Massif Central and the landscapes of the south-east.',
    'gr6': 'This long French traverse links the Atlantic basin with the Alps, passing through Dordogne country, the southern Massif Central, Cévennes and Provence.',
    'gr7-france': 'The French GR7 broadly follows the watershed between Atlantic and Mediterranean river systems, crossing the Vosges, Burgundy, Massif Central and southern uplands towards Andorra.',
    'gr9': 'The GR9 travels south from the Jura through Alpine foothills, the Vercors and Provence before reaching the Mediterranean near Port Grimaud.',
    'israel-national-trail': 'The trail runs the length of Israel, moving from the greener north through the coastal and central landscapes before entering the Negev and finishing at Eilat.',
    'via-adriatica': 'Croatia’s Via Adriatica links Istria with the far south through the Dinaric mountains, crossing limestone ranges, national parks and long sections overlooking the Adriatic.',
    'tokai-nature-trail': 'Japan’s Tōkai Nature Trail links the Osaka and Tokyo regions through historic towns, forested hills, temple country and the landscapes around Mount Fuji.',
    'florida-trail': 'The Florida Trail threads together Gulf and Atlantic landscapes, pine forest, wetlands, springs, rivers and prairie on its long journey through the state.',
    'ice-age-trail': 'The trail traces the edge of Wisconsin’s former ice sheet through moraines, kettle country, woodland and farmland, using road connections where the footpath remains unfinished.',
    'st-paul-trail': 'The route follows Roman roads, forest tracks and mountain paths from the Mediterranean approaches near Antalya into the Taurus Mountains and onward to Yalvaç.',
    'carian-trail': 'The Carian Trail explores Turkey’s south-western peninsulas and gulfs, combining old stone paths, pine forest, coastal villages, ancient sites and rugged limestone country.',
    'baltic-coastal-hiking': 'Baltic Coastal Hiking follows the E9 shoreline from Lithuania through Latvia and Estonia, moving between Curonian sand, long Baltic beaches, fishing settlements, forested headlands, wetlands and the approaches to Tallinn.',
    'via-czechia-north': 'The northern Via Czechia crosses the country from west to east through border mountains, sandstone country and historic towns, linking the Ore Mountains, Bohemian Switzerland, the Krkonoše and the ranges of Moravia and Silesia.',
    'main-sudetes-trail': 'Poland’s Main Sudetes Trail follows the long mountain arc from Świeradów-Zdrój to Prudnik, passing the Karkonosze, spa towns, table mountains, forested ridges and the quieter eastern Sudetes.',
    'bohusleden': 'Bohusleden crosses western Sweden through lakes, forest, rocky ridges and sparsely settled country between Älvsåker and Strömstad, with Gothenburg’s hinterland gradually giving way to the landscapes of Bohuslän.',
    'via-dinarica-white-trail': 'The White Trail follows the high spine of the Dinaric Alps through limestone plateaux, karst, deep valleys and major mountain groups from Slovenia towards Montenegro. This release describes only the complete geometry present in the pinned mapped relation.',
    'torres-del-paine-treks': 'The W Trek and O Circuit are the two principal multi-day routes through Torres del Paine. The W links Grey Glacier, the French Valley and Base Torres; the longer O continues around the massif through the park’s remote northern country and John Gardner Pass.',
    'sormlandsleden': 'Sörmlandsleden is a large network of loops and linked stages through the forests, lakes, coast and cultural landscapes south and west of Stockholm. The map retains that branching character instead of forcing the route into an artificial end-to-end line.',
    'rothaarsteig': 'Rothaarsteig follows the wooded watershed of the Rothaar Mountains from Brilon to Dillenburg, crossing upland heath, springs, quiet forest and open viewpoints around Winterberg and Kahler Asten.',
    'camino-del-salvador': 'The Camino del Salvador leaves the Camino Francés at León and crosses the Cantabrian Mountains to Oviedo. Its high passes, historic mountain settlements and final approach to the cathedral make it a compact but demanding pilgrimage.',
    'torres-del-paine-w-trek': 'The W Trek links three celebrated branches of Torres del Paine: Grey Glacier, the French Valley and the ascent towards Base Torres. The route combines lakeshore paths, glacial viewpoints and exposed Patagonian mountain terrain.',
    'torres-del-paine-o-circuit': 'The O Circuit makes a longer journey around the Paine massif, adding the quieter northern valleys and the crossing of John Gardner Pass before joining the western and eastern parts of the W.',

    'north-downs-way': 'The trail follows the chalk ridge across Surrey and Kent, sharing parts of the historic Pilgrims’ Way before dividing towards Canterbury and the White Cliffs of Dover.',
    'speyside-way': 'Much of the way follows the River Spey and former railway tracks, with stretches of open moorland and views towards the Cairngorms as it approaches Aviemore and Newtonmore.',
    'burren-way': 'The walk combines the Atlantic cliffs around Lahinch and Doolin with the pale limestone pavement, dry-stone walls and flower-rich landscapes of the Burren interior.',
    'sheeps-head-way': 'This peninsula circuit alternates between Bantry Bay and Dunmanus Bay, crossing quiet ridges and coastal slopes on its journey to the Sheep’s Head lighthouse country.',
    'glyndwrs-way': 'Glyndŵr’s Way loops through the quiet heart of mid-Wales, crossing rolling farmland, forest and open hill country associated with Owain Glyndŵr.',
    'peddars-way-norfolk-coast-path': 'An old inland track leads north to the Wash before the route turns east along dunes, salt marsh, beaches and harbour villages on the Norfolk coast.',
    'causeway-coast-way': 'This coastal walk links beaches, basalt cliffs, harbours and the Giant’s Causeway along one of Northern Ireland’s most dramatic shorelines.',
    'yorkshire-wolds-way': 'The trail leaves the Humber beside Hessle and follows dry chalk valleys and rolling agricultural ridges across the Yorkshire Wolds to Filey.',
    'pennine-bridleway': 'Designed for walkers, riders and cyclists, the trail uses old packhorse routes and bridleways across the Peak District, South Pennines and Yorkshire Dales.',
    'john-muir-way': 'The route crosses central Scotland from the Clyde to the North Sea, linking lochs, canals, the Antonine Wall, Edinburgh’s coast and John Muir’s birthplace in Dunbar.',
    'fife-coastal-path': 'The path follows the Forth and North Sea shores through former mining towns, fishing villages, the East Neuk, St Andrews and the quieter Tay coast.',
    'rob-roy-way': 'The walk links places associated with Rob Roy MacGregor, travelling from the Trossachs through glens, lochs and old railway paths towards Highland Perthshire.',
    'st-cuthberts-way': 'This cross-border pilgrimage leaves Melrose, crosses the Eildon Hills and Cheviots, then reaches Lindisfarne by the tidal causeway across the sands.',
    'mourne-way': 'The Mourne Way crosses forest, open mountain country and high passes between Newcastle and Rostrevor, with the granite Mournes rising around much of the route.',
    'national-famine-way': 'Following the story of the 1847 emigrant walk from Strokestown, the route reaches the Shannon at Clondra and then accompanies the Royal Canal into Dublin.',
    'kintyre-way': 'The Kintyre Way zigzags south from Tarbert through a peninsula often described as Scotland’s mainland island. Forest, open moor and working countryside alternate with long coastal views: Arran and the Firth of Clyde lie to the east, while Jura, Islay, Gigha and sometimes Northern Ireland appear across the Atlantic side.',
    'arran-coastal-way': 'The Arran Coastal Way makes a complete circuit of an island celebrated as Scotland in miniature. It rounds the mountainous north and gentler south through beaches, woodland, farmland and rugged rocky shore, with villages, wildlife and evidence of Arran’s geology and long human history close to the route.',
    'loch-lomond-cowal-way': 'The Loch Lomond & Cowal Way crosses the peninsula from Loch Fyne to Loch Lomond, moving through sea-loch country, sheltered glens, forest and increasingly mountainous terrain. Known as Scotland in 57 miles, it passes from the Kyles of Bute towards the Arrochar Alps and spends much of its northern half inside Loch Lomond & The Trossachs National Park.',
    'borders-abbeys-way': 'The Borders Abbeys Way is a circular journey through the historic towns and pastoral landscapes of the Scottish Borders. Rivers, farm tracks and open hills link four great medieval abbey sites, while Abbotsford and the wider country associated with Sir Walter Scott add another layer to the route’s cultural history.',
    'romans-reivers-route': 'The Romans and Reivers Route is a quiet, multi-use crossing of the Southern Uplands between Ae and Hawick. Roman roads, former cattle-drove routes, forest tracks and short country lanes pass through sparsely settled hills shaped by frontier archaeology and the later history of the Border reivers.',
    'barrow-way': 'The Barrow Way begins beside the Grand Canal and then follows one of Ireland’s great rivers south towards St Mullins. Grassy towpaths, quiet roads and wooded riverbanks trace the eighteenth-century navigation, with locks, weirs, old mills and Norman or monastic towns revealing how the river shaped settlement and trade.',
    'royal-canal-way': 'The Royal Canal Way follows the restored waterway from Dublin across the Midlands to the upper Shannon at Cloondara. Mostly level towpaths pass locks, bridges, aqueducts and other industrial-age structures, while the urban beginning gradually gives way to farmland, bog and long, quiet stretches of canal country.',
    'sligo-way': 'The Sligo Way crosses the county from Lough Talt in the Ox Mountains to Dromahair beside Lough Gill. High moorland views towards Benbulben, Slieve League and the Nephin range give way to forest, farmland and lakeside woodland in a landscape rich in megalithic remains and associations with W. B. Yeats.',
    'south-leinster-way': 'The South Leinster Way travels south-west from Kildavin across Carlow and Kilkenny to Carrick-on-Suir. Heathery mountain flanks, the River Barrow, old demesne country and conifer forest create a varied middle journey, while historic towns and long rural road sections connect the principal upland passages.',
    'blackwater-way': 'The Blackwater Way combines the Avondhu and Duhallow ways in a long traverse from the Waterford border across north Cork towards Kerry. River valley, forestry, bog roads and mountain foothills are joined by standing stones, stone circles, holy wells and other traces of the communities that have occupied this landscape.',
    'mullerthal-trail': 'The Mullerthal Trail forms three interlinked loops through eastern Luxembourg’s so-called Little Switzerland. Narrow paths enter beech forest, sandstone ravines and a remarkable maze of cliffs, caves and rock passages, while open plateaux, orchards and the Sauer valley provide a gentler contrast between the wooded sections.',
    'west-highland-way': 'From the edge of Glasgow the path follows Loch Lomond, crosses Rannoch Moor and climbs through Glen Coe before entering Lochaber beneath Ben Nevis.',
    'john-muir-trail': 'The trail runs from Yosemite Valley to Mount Whitney through the high Sierra, crossing a succession of major passes and long wilderness stretches shared with the Pacific Crest Trail.',
    'tour-du-mont-blanc': 'The circuit encircles the Mont Blanc massif through France, Italy and Switzerland, crossing high cols between the valleys of Chamonix, Courmayeur and the Val Ferret.',
    'gr20': 'Corsica’s celebrated mountain traverse crosses granite ridges, high cols and remote refuge country between Calenzana and Conca, with especially rugged terrain in the north.',
    'rota-vicentina': 'The network combines the cliff-top Fishermen’s Trail with the inland Historical Way, linking whitewashed villages, cork-oak country and the wild Atlantic coast of south-west Portugal.',
    'lycian-way': 'The Lycian Way follows Turkey’s Mediterranean coast through pine forest, mountain villages, ancient ruins and limestone headlands between the Fethiye and Antalya regions.',
    'maclehose-trail': 'Hong Kong’s long trail crosses country parks, beaches, reservoirs and steep ridges from the Sai Kung coast to the western New Territories.',
}

# Standalone routes need their own voice too.  These are deliberately about the
# journey itself: landscape, history and memorable points on the trail rather
# than map-production language.
ROUTE_CONTEXTS.update({
    'camino-frances': 'The best-known Camino begins below the Pyrenees at Saint-Jean-Pied-de-Port, crosses the high pass at Roncesvalles and continues through Pamplona, the vineyards of La Rioja and the open meseta. León, Astorga and the green hills of Galicia lead at last to Santiago de Compostela.',
    'camino-portugues': 'From Porto, the Central Way heads through Barcelos, Ponte de Lima and Tui, while the Coastal Way keeps closer to the Atlantic through Vila do Conde, Viana do Castelo and A Guarda. The two strands converge before the final approach to Santiago de Compostela.',
    'camino-del-norte': 'The Northern Way follows Spain’s Bay of Biscay coast from Irún, repeatedly climbing between fishing towns, beaches and green headlands. San Sebastián, Bilbao, Santander and Ribadeo punctuate the journey before the route turns inland across Galicia to join the Camino Francés near Arzúa.',
    'camino-primitivo': 'Often described as the oldest Camino, this demanding route leaves Oviedo for the mountains and remote valleys of Asturias. The Hospitales high-level option is a celebrated passage; Lugo’s Roman walls and the meeting with the Camino Francés at Melide mark the gentler Galician half.',
    'camino-ingles': 'The English Way preserves the old landfall routes used by pilgrims arriving by sea. Its longer arm begins at Ferrol and crosses the Eume and Mandeo country; the shorter arm starts in A Coruña. Both meet near Bruma for the final walk through Sigüeiro to Santiago.',
    'camino-de-invierno': 'The Winter Way leaves the Camino Francés at Ponferrada and follows the Sil valley, historically avoiding the snowier climb through O Cebreiro. Las Médulas, the Ribeira Sacra and Monforte de Lemos give the route a strong landscape identity before it reaches Santiago through inland Galicia.',
    'camino-sanabres': 'From Granja de Moreruela the Sanabrés crosses the quiet country around Tábara and Puebla de Sanabria, then climbs into Galicia. The route divides towards Laza or Verín before reuniting at Ourense, from where old paths and small towns lead north-west to Santiago.',
    'camino-finisterre-muxia': 'This is the Camino that continues west from Santiago to the Atlantic. Beyond Negreira and Olveiroa, one branch reaches the lighthouse at Fisterra and another the sanctuary at Muxía; a coastal link allows walkers to visit both capes beneath the wide skies of the Costa da Morte.',
    'camino-lebaniego-vadiniense': 'The route leaves the Cantabrian coast for the monastery of Santo Toribio de Liébana, passing through the deep gorge of La Hermida. Beyond Potes, the Vadiniense continuation crosses the Picos de Europa country and descends towards the Camino Francés at Mansilla de las Mulas.',
    'via-podiensis': 'Beginning at Le Puy-en-Velay, this great French pilgrimage crosses the volcanic Velay, the high Aubrac plateau, the Lot valley and the limestone country of Quercy. Conques, Cahors and Moissac are among its historic stopping places before the long approach to Saint-Jean-Pied-de-Port.',
    'via-tolosana-camino-aragones': 'The Via Tolosana travels west from Arles through Montpellier, the Haut-Languedoc and Toulouse before climbing to the Pyrenean crossing at Somport. In Spain it becomes the Camino Aragonés, descending past Jaca and the San Juan de la Peña variant to meet the Camino Francés at Puente la Reina.',
    'via-di-francesco': 'This pilgrimage follows landscapes associated with Saint Francis, beginning at the sanctuary of La Verna and travelling through the wooded Apennines to Gubbio and Assisi. Spello, Spoleto and the Rieti Valley lie on the southern continuation towards Rome, with several recognised alternatives along the way.',
    'camino-ignaciano': 'The Camino Ignaciano retraces Ignatius of Loyola’s 1522 journey across northern Spain. It runs from the Basque sanctuary at Loyola through La Rioja, the dry Monegros and the Ebro country, then climbs to Montserrat before finishing at the cave and sanctuary in Manresa.',
    'fatima-ways': 'These four approaches lead to the Sanctuary of Fátima from different parts of Portugal. The Tagus Way begins in Lisbon, the Northern Way in Valença, the Nazaré Way at the Atlantic shrine and the Candeeiros route crosses limestone uplands; shared stretches meet near the pilgrimage city.',
    'via-transilvanica-terra-saxonum': 'Terra Saxonum is the Saxon heartland section of Via Transilvanica. Between Archita and Micăsasa the trail visits fortified-church villages, hay meadows and wooded hills, with Sighișoara and Biertan providing two of Transylvania’s best-known historic landmarks.',
    'south-west-coast-path': 'England’s longest National Trail follows the shore from Minehead around Exmoor, Land’s End and the Lizard to South Haven Point. The path rises and falls through deeply cut coves, old tin-mining country, fishing ports and broad sandy bays, rarely losing its relationship with the sea.',
    'kerry-way': 'The Kerry Way makes a large circuit of the Iveragh Peninsula from Killarney. It threads between the MacGillycuddy’s Reeks and the Atlantic through Glenbeigh, Cahersiveen and Waterville, then turns east by Kenmare and the Old Kenmare Road for its return to Killarney.',
    'dingle-way': 'From Tralee the Dingle Way circles the Corca Dhuibhne peninsula through beaches, farmland and mountain passes. Dingle, the cliff country around Slea Head, Dunquin and the long strand at Brandon Bay are defining stages before the route returns east through Castlegregory.',
    'wicklow-way': 'Ireland’s oldest waymarked long-distance trail leaves Dublin at Marlay Park and soon enters the Wicklow uplands. Glendalough’s monastic valley, the open country near Lugnaquilla and the quiet hills around Tinahely shape the journey south to Clonegal.',
    'hadrians-wall-path': 'The trail follows the Roman frontier from Wallsend on the Tyne to Bowness-on-Solway. After Newcastle and the gentler eastern country it climbs beside the best-preserved wall, milecastles and forts around Housesteads and Steel Rigg, then descends across Cumbria to the Solway marshes.',
    'coast-to-coast-path': 'From St Bees the route crosses three contrasting northern English landscapes: the high fells and lakes of the Lake District, the limestone and green valleys of the Yorkshire Dales, and the heather moors above the North York Moors coast. Robin Hood’s Bay provides the traditional North Sea finish.',
    'great-glen-way': 'The Great Glen Way links Fort William and Inverness along Scotland’s great geological fault. Canal towpaths lead past Neptune’s Staircase to Loch Lochy and Loch Oich; beyond Fort Augustus, forest and higher-level options overlook Loch Ness before the final descent to Inverness.',
    'east-coast-trail-newfoundland': 'A chain of rugged coastal paths follows Newfoundland’s Avalon Peninsula, linking small outports and the city of St John’s. Sea cliffs, headlands, coves and offshore stacks dominate the walking, with frequent views towards whale and seabird habitat and the open North Atlantic.',
    'walkers-haute-route': 'The Walker’s Haute Route crosses the Pennine Alps from Chamonix to Zermatt on high mountain paths. It passes beneath Mont Blanc, Grand Combin and the Matterhorn, using a succession of major cols and remote valleys through the French-speaking and German-speaking parts of Valais.',
    'great-north-walk': 'The Great North Walk links central Sydney with Newcastle through a remarkably varied corridor. Harbour foreshores and sandstone bushland give way to the Hawkesbury crossing, Brisbane Water and the forests around Lake Macquarie, with historic tracks and creek valleys tying the stages together.',
    'tour-monte-rosa': 'This high circuit surrounds the Monte Rosa massif through Switzerland and Italy. Alpine villages such as Saas-Fee, Zermatt and Alagna sit between demanding passes, balcony paths and long valley descents, while the Matterhorn and the great Monte Rosa summits repeatedly return to view.',
    'tahoe-rim-trail': 'The trail circles the mountain basin above Lake Tahoe through California and Nevada. Granite country and high lakes in Desolation Wilderness contrast with drier eastern ridges, while long viewpoints reveal the blue lake below and the Sierra Nevada stretching away to the west.',
    'e5-alpine-crossing-oberstdorf-meran': 'This popular crossing uses the E5 and connecting paths between Oberstdorf and Meran. It climbs from the Allgäu Alps through the Lech valley and the high country around the Pitztal, crosses the main Alpine divide, then descends through South Tyrol towards the orchards and vineyards of Meran.',
    'salkantay-trek': 'The Salkantay route approaches Machu Picchu by crossing from high Andean valleys into cloud forest. The great peak of Salkantay dominates the climb to Salkantay Pass; beyond it, the trail descends through warmer valleys towards Santa Teresa and the final approaches to the Inca site.',
    'acatenango-trail': 'From the authorized entrance above La Soledad, the trail climbs steeply through cultivated lower slopes, cloud forest and high volcanic woodland before reaching the exposed ash and scree of Acatenango. The mapped line ends at the summit path and deliberately excludes the prohibited extension towards Volcán de Fuego. Access and volcanic conditions can change quickly, so the Municipality of Acatenango, CONRED and INSIVUMEH remain authoritative and an authorized guide should be used.',
    'choquequirao-trek': 'This demanding Andean journey drops steeply into the Apurímac canyon and climbs to the remote Inca complex of Choquequirao. Routes beyond the ruins continue through high passes, small settlements and the Vilcabamba mountains, with some itineraries eventually joining the approaches to Machu Picchu.',
    'ausangate-circuit': 'The circuit loops through the high Andes around Ausangate, one of the most sacred mountains in southern Peru. It crosses a series of passes above 4,000 metres, passing turquoise lakes, alpaca country and small Quechua communities beneath the ice-clad peaks of the Cordillera Vilcanota.',
    'great-ocean-walk': 'Victoria’s Great Ocean Walk follows the wild Southern Ocean coast from Apollo Bay to the Twelve Apostles. Tall forest and fern gullies meet beaches, heathland and limestone cliffs, with Cape Otway, shipwreck history and the sea stacks of Port Campbell providing memorable landmarks.',
    'cape-to-cape-track': 'The Cape to Cape Track runs between the lighthouses at Cape Naturaliste and Cape Leeuwin in Western Australia. It combines long beaches, limestone cliffs and coastal heath with karri forest, caves and the Margaret River coast, keeping the Indian Ocean close for much of the journey.',
    'rakiura-stewart-island': 'Rakiura’s network of tracks explores New Zealand’s third island, where forest reaches almost to sheltered beaches and muddy paths cross a sparsely settled interior. Oban is the gateway, while Paterson Inlet, Port William and the remote north-west coast reveal very different faces of the island.',
    'queen-charlotte-track': 'The Queen Charlotte Track follows ridges and bays between Ship Cove and Anakiwa in the Marlborough Sounds. Forested headlands divide Queen Charlotte Sound from Kenepuru Sound, and the route alternates between waterside coves, broad views and small lodges reached from the sea.',
    'laugavegur-fimmvorduhals': 'Iceland’s best-known trek links Landmannalaugar and Þórsmörk across rhyolite mountains, black sand, hot springs and the lakes around Álftavatn. The Fimmvörðuháls continuation climbs between the Eyjafjallajökull and Mýrdalsjökull ice caps before descending beside waterfalls to Skógar.',
    'rheinsteig': 'The Rheinsteig keeps mainly to the high eastern bank of the Rhine between Bonn, Koblenz and Wiesbaden. Vineyard paths, wooded ridges and rocky viewpoints overlook the river’s castles and tight bends, with the dramatic Middle Rhine gorge forming the heart of the journey.',
    'moselsteig': 'Following the Moselle from Perl to Koblenz, the Moselsteig repeatedly climbs from riverside towns into vineyards and wooded hills. Trier’s Roman heritage, tight river meanders, hilltop castles and the wine villages around Bernkastel and Cochem give each stage a strong sense of place.',
    'eifelsteig': 'The Eifelsteig crosses western Germany from Aachen to Trier through high moor, forest and volcanic country. The raised paths of the High Fens, the lakes and ridges of the northern Eifel and the maars around Daun lead eventually to the sandstone approaches of the Moselle.',
    'goldsteig': 'The Goldsteig traverses the Upper Palatinate and Bavarian Forest, with alternative northern and southern lines. The high route reaches the border ridge and summits such as Großer Arber; the lower route favours gentler forest, river valleys and the villages of eastern Bavaria.',
    'westweg': 'The historic Westweg crosses the Black Forest from Pforzheim to Basel. It passes dark conifer forest, open high moor and the broad summit of Feldberg, with long views towards the Rhine plain, Vosges and Alps before the final descent to the Swiss border.',
    'malerweg': 'The Malerweg makes a circuit through Saxon Switzerland, the sandstone landscape that inspired generations of Romantic painters. Table mountains, narrow ravines and rock towers frame the route, with the Bastei, the Elbe valley and the fortress of Königstein among its best-known sights.',
    'harzer-hexenstieg': 'The Harzer Hexen-Stieg crosses the Harz from Osterode to Thale, climbing through old mining landscapes and forest to the Brocken. Reservoirs, raised bogs and the dramatic Bode Gorge create a varied eastward journey through one of northern Germany’s most distinctive upland regions.',
    'rennsteig': 'The Rennsteig follows a historic ridgeway across the Thuringian Forest and neighbouring highlands. Old boundary stones, beech and spruce forest, broad summit meadows and traditional stage towns accompany the path from Hörschel on the Werra to Blankenstein on the Selbitz.',

    'abel-tasman-coast-track': 'Golden beaches, tidal inlets and coastal forest define this walk through Abel Tasman National Park. The track links Mārahau and Wainui Bay by way of Anchorage, Bark Bay and Tōtaranui, with several estuary crossings governed by the tide and water-taxi access at many bays.',
    'paparoa-track': 'The Paparoa Track crosses the Paparoa Range between Blackball and Punakaiki. It climbs through rainforest and old mining country to the open tops, follows dramatic escarpments above the Pororari valley, then descends through subtropical forest towards the limestone coast and famous Pancake Rocks.',
    'lake-waikaremoana-track': 'This forested journey follows the western shore of Lake Waikaremoana in Te Urewera. The climb to Panekire Ridge gives the great high-level view; beyond it, the track visits beaches, waterfalls and quiet inlets through country with deep significance for Tūhoe.',
    'tongariro-northern-circuit': 'The circuit surrounds Mount Ngauruhoe through the volcanic heart of Tongariro National Park. It shares the celebrated Tongariro Crossing past Red Crater and the Emerald Lakes, then continues through stark lava landscapes, tussock country and beech forest beneath Ruapehu.',
    'heaphy-track': 'The Heaphy Track crosses Kahurangi National Park from the Aorere valley to the West Coast. Forest and tussock lead to the broad Gouland Downs, limestone country and the Heaphy River, whose nikau palms and surf-beaten coast provide a strikingly subtropical finale.',
    'routeburn-track': 'The Routeburn Track makes a short but dramatic crossing of the Southern Alps between the Route Burn and Hollyford valleys. Beech forest gives way to alpine basins, Harris Saddle and broad views towards the Darran Mountains before the descent past Lake Mackenzie.',
    'milford-track': 'Beginning at the head of Lake Te Anau, the Milford Track follows the Clinton valley beneath immense Fiordland walls. Mackinnon Pass is the high point; the descent passes Sutherland Falls and the Arthur valley before reaching Sandfly Point on Milford Sound.',
    'kepler-track': 'Designed as a circuit from the Lake Te Anau shore, the Kepler climbs through beech forest to the long alpine ridge above Luxmore Hut. It then crosses the Iris Burn valley and follows the Waiau River, combining high Fiordland views with gentler forest and wetland walking.',
    'rakiura-track': 'This compact Great Walk begins near Oban and circles through the sheltered north-east of Rakiura. Beaches at Lee Bay and Port William lead into podocarp forest and the Paterson Inlet country, where muddy paths, birdlife and a quiet coastal setting are central to the experience.',
    'hump-ridge-track': 'The Hump Ridge Track climbs from the South Coast above Te Waewae Bay to a high subalpine ridge with wide views across Fiordland and Stewart Island. Historic viaducts and old logging country shape the descent towards Port Craig before the coastal return.',

    'st-olav-ways-1-oslo-lillehammer': 'The Gudbrandsdalsleden leaves Oslo’s medieval centre and travels north beside farms, lakes and historic churches. Hamar and Lake Mjøsa lead towards Lillehammer, gradually exchanging the capital’s outskirts for the broad agricultural landscapes of inland Norway.',
    'st-olav-ways-2-lillehammer-dovrefjell': 'North of Lillehammer, the Gudbrandsdalsleden follows the Gudbrandsdalen valley through places long associated with pilgrims and medieval travel. Ringebu and Otta lie on the approach to Dovre, where farmland gives way to a colder, more open mountain landscape.',
    'st-olav-ways-3-dovrefjell-trondheim': 'The final Gudbrandsdalsleden section crosses the high Dovrefjell plateau before descending through Oppdal and the Gaula valley. The long journey culminates at Nidaros Cathedral in Trondheim, the medieval shrine of Saint Olav and the focus of the Scandinavian pilgrimage network.',
    'st-olav-ways-4-selanger-ostersund': 'St Olavsleden begins on Sweden’s Baltic side at Selånger, the traditional starting point of Olav Haraldsson’s return in 1030. Forest, lakes and farming settlements carry the route inland through Bräcke towards Östersund and the shores of Storsjön.',
    'st-olav-ways-5-ostersund-stiklestad': 'From Östersund the route crosses Jämtland, follows the Indalsälven and climbs towards the Scandinavian watershed. After the border it descends into Norway and reaches Stiklestad, where King Olav died in battle and where the pilgrimage story acquires its greatest historical weight.',
    'st-olav-ways-6-stiklestad-trondheim': 'This last part of St Olavsleden leaves the historic battlefield at Stiklestad and travels south-west through Trøndelag. Rural paths, fjordside settlements and old churches accompany the approach to Trondheim and the pilgrim goal at Nidaros Cathedral.',
    'st-olav-ways-7-borgleden': 'Borgleden approaches Oslo from the south-east, beginning near the Swedish border at Vassbotten. It passes through Østfold’s farmland, forests and historic towns, following a quieter medieval approach towards the Oslofjord and the pilgrimage junction in the capital.',
    'st-olav-ways-8-tunsbergleden': 'Tunsbergleden begins at Larvik and follows the western side of the Oslofjord through Norway’s oldest town landscapes. Tønsberg, coastal farmland and woodland tracks lead north towards Oslo, where pilgrims can continue on the Gudbrandsdalsleden to Trondheim.',
    'st-olav-ways-9-osterdalsleden-south': 'The southern Østerdalsleden has approaches from Rena and Trysil before following the long inland valley north. Forest, riverside farms and sparse settlements give the route a distinctly quiet character on the way towards Tynset.',
    'st-olav-ways-10-osterdalsleden-north': 'From Tynset the Østerdalsleden crosses upland valleys and old travel routes towards Trøndelag. The path eventually descends through the Gaula country and joins the final approaches to Trondheim and Nidaros Cathedral.',
    'st-olav-ways-11-valldalsleden': 'Valldalsleden begins by the fjord at Valldal and follows the remembered flight of Saint Olav inland. The route climbs through a steep western valley, crosses mountain country near Reinheimen and reaches Dovre, where it joins the Gudbrandsdalsleden towards Trondheim.',
    'st-olav-ways-12-romboleden': 'Romboleden follows an old cross-border route from the Swedish mountain village of Funäsdalen into Norway. It crosses open upland country, mining landscapes around Røros and the long valleys of Trøndelag before approaching Trondheim from the south-east.',
    'st-olav-ways-13-nordleden': 'Nordleden links the Swedish border with Stiklestad through the forests and agricultural valleys of central Scandinavia. Its destination is the site of Saint Olav’s final battle, from which the main St Olavsleden continues towards Nidaros Cathedral in Trondheim.',

    'gr10-gr11-pyrenees': 'Three classic lines span the Pyrenees between Atlantic and Mediterranean: the GR10 on the French side, the GR11 through Spain and Andorra, and the higher, less formal Haute Route Pyrénéenne. Deep valleys, high passes, cirques and remote refuges give each crossing its own character.',
    'gr70-stevenson': 'The GR70 follows Robert Louis Stevenson’s 1878 journey with Modestine the donkey from Le Monastier-sur-Gazeille to Saint-Jean-du-Gard. It crosses the volcanic Velay, the granite Gévaudan and the Cévennes, visiting small upland villages and the country later described in his travel book.',
    'gr367-sentier-cathare': 'The Sentier Cathare crosses the foothills of the French Pyrenees between the Mediterranean and Foix. Castles including Quéribus, Peyrepertuse, Puilaurens and Montségur stand above vineyards, limestone gorges and forested valleys, giving the journey an unusually strong historical thread.',
    'gr21-littoral-normandie': 'Normandy’s GR21 follows the Côte d’Albâtre from Le Tréport to Le Havre. White chalk cliffs, hanging valleys and pebble beaches alternate with ports such as Dieppe and Fécamp, while the natural arches and needle at Étretat provide the route’s most celebrated coastal landscape.',
    'gr400-volcan-cantalien': 'The GR400 circles the great eroded volcanic massif of the Cantal. It uses high ridges and deep green valleys around the Plomb du Cantal and Puy Mary, with stone villages, summer pastures and broad views across the Massif Central throughout the circuit.',
    'gr221-ruta-pedra-en-sec': 'Mallorca’s Dry Stone Route crosses the Serra de Tramuntana between Port d’Andratx and Pollença. Restored mule paths and terraces link mountain estates, olive groves and villages such as Deià and Sóller, with long coastal views and a high passage near the Lluc sanctuary.',
    'gr223-cami-de-cavalls': 'The Camí de Cavalls makes a complete circuit of Menorca, following an old coastal route through coves, limestone headlands and low agricultural country. Mahón, Fornells and Ciutadella anchor the journey, while the red northern shore contrasts sharply with the pale beaches of the south.',
    'gr240-sulayr': 'Sulayr circles the high Sierra Nevada through a chain of nineteen stages. The path keeps mainly to the middle slopes, moving between pine forest, high villages, ravines and open mountain country beneath Mulhacén and Veleta, with wide views over Granada and the Alpujarras.',
    'gr247-bosques-del-sur': 'The GR247 explores the forested mountains of the Sierras de Cazorla, Segura y Las Villas. River valleys, limestone ridges, reservoirs and old forestry settlements surround the route, with variants allowing walkers to link a network of stages through Spain’s largest protected natural area.',
    'gr249-gran-senda-de-malaga': 'The Gran Senda makes a broad circuit of Málaga province. It moves from the Mediterranean coast into the white-village landscapes, limestone sierras and olive country of the interior, passing the Guadalhorce reservoirs and the country around Ronda before returning towards the sea.',
    'gr48-sierra-morena': 'The GR48 crosses the long, wooded ridge of Sierra Morena from the Portuguese border towards Santa Elena. Cork oak, dehesa, old mining country and quiet hill villages shape the route as it passes through Huelva, Seville, Córdoba and Jaén provinces.',
    'gr54-oisans-ecrins': 'The GR54 makes a demanding circuit of the Écrins massif through Oisans. La Grave, Vallouise and the Valgaudemar valleys are linked by a succession of high cols beneath major Alpine summits, with steep ascents, remote huts and abrupt changes between sunny and high-mountain landscapes.',
    'gr58-tour-du-queyras': 'This circuit explores the Queyras, a high and comparatively dry corner of the French Alps. It links Saint-Véran and other mountain villages by larch forest, flower-rich slopes and border passes beneath Monte Viso, with several recognised variants across the valleys.',
    'gr52-traversee-du-mercantour': 'The GR52 traverses Mercantour from the upper Var towards the Mediterranean at Menton. It passes high lakes, austere border ridges and the prehistoric rock engravings of the Vallée des Merveilles before a dramatic final descent through increasingly Mediterranean vegetation to the sea.',
    'gr738-belledonne': 'The GR738 follows the narrow Belledonne chain between Aiguebelle and Vizille. It is a rugged high-level route of granite passes, lakes and staffed or unguarded refuges, often remaining far above the surrounding Isère and Maurienne valleys.',
    'gr30-lacs-auvergne': 'The GR30 circles the volcanic uplands west of Clermont-Ferrand. It links crater lakes, the Monts Dore and the broad summit of Puy de Sancy, passing through pasture, beech forest and spa villages in one of the Massif Central’s most distinctive landscapes.',
    'gr15-sendero-prepirenaico': 'The GR15 runs through the Spanish Pre-Pyrenees, generally south of the highest border range. It crosses deep valleys, limestone sierras and old villages between the Ribagorza and Navarre, offering a quieter and often warmer counterpart to the high GR11.',
    'gr107-cami-dels-bons-homes': 'The Camí dels Bons Homes links the sanctuary of Queralt with Foix across the Pyrenees. Based on medieval paths associated with Cathar flight, it crosses the Cadí-Moixeró country, the Cerdanya and high border passes before descending through Ariège.',
    'gr13-via-algarviana': 'The Via Algarviana crosses Portugal’s Algarve interior from Alcoutim on the Guadiana to Cabo de São Vicente. Cork-oak hills, small white villages and the Serra de Monchique lead west towards the windswept headland, revealing a landscape far removed from the resort coast.',
    'gr50-peneda-geres': 'The GR50 makes a long circuit of Peneda-Gerês, Portugal’s only national park. Granite mountains, oak woods, reservoirs and traditional villages accompany the route from the northern border country through the Peneda, Soajo, Amarela and Gerês ranges.',
    'grp-volta-andorra': 'The Volta a Andorra circles the principality on high mountain paths. It links the Madriu-Perafita-Claror valley with border ridges, lakes and refuge country, repeatedly climbing above the settled main valleys for broad views across the eastern Pyrenees.',
    'gr130-la-palma': 'The Camino Real de la Costa circles La Palma on historic paths that once connected its settlements. Ravines, banana country, pine forest and lava landscapes alternate with Atlantic viewpoints, while the route’s repeated descents and climbs reveal the island’s steep volcanic relief.',
    'gr132-la-gomera': 'The GR132 makes a coastal circuit of La Gomera, although much of the walking is high above the sea. It crosses arid southern slopes, deep barrancos and palm-filled valleys, linking small ports and villages around an island whose interior rises sharply towards Garajonay.',
    'gr141-serrania-de-ronda': 'This six-stage circuit surrounds Ronda through the limestone mountains and white villages of the Serranía. The Guadiaro and Genal valleys, cork-oak woodland and dramatic gorges contrast with the high open country, while Ronda’s clifftop setting provides the natural centre of the walk.',
    'gr93-sierras-de-la-rioja': 'The GR93 crosses La Rioja from west to east through the mountain country south of the Ebro. Beech and pine forest, high grazing land and quiet villages lead beneath the Sierra de la Demanda and Cameros, a world apart from the vineyards of the northern plain.',

    'alta-via-1': 'Alta Via 1 crosses the eastern Dolomites from Lago di Braies towards Belluno. It passes beneath the Croda Rossa, Tofane, Pelmo and Civetta massifs, linking rifugi by high cols, pale limestone walls and flower-rich pastures without requiring sustained technical climbing.',
    'alta-via-2': 'The more demanding Alta Via 2 runs from Bressanone to Feltre through the western and central Dolomites. Puez, Sella, Marmolada, Pale di San Martino and the wild Vette Feltrine create a succession of high passes, exposed sections and dramatic refuge approaches.',
    'via-degli-dei': 'The Via degli Dei links Bologna and Florence across the Apennines, reviving an old trans-mountain route whose name recalls peaks named for Roman gods. Porticoes give way to chestnut forest, sandstone ridges and surviving stretches of the Roman Flaminia Militare before the descent to Florence.',
    'gr53-vosges-du-nord': 'From Wissembourg the GR53 crosses the sandstone country of the Northern Vosges towards Donon. Forest, ruined castles and striking rock formations dominate the early stages; farther south the route reaches higher ridges and broad views across Alsace and Lorraine.',
    'gr68-tour-du-mont-lozere': 'The GR68 circles Mont Lozère, the granite roof of the Cévennes. It passes through upland pasture, heath, beech forest and deeply cut valleys, visiting stone hamlets and following old drailles around the summit country near Finiels.',
    'gr91-traversee-du-vercors': 'The GR91 makes a north–south traverse of the Vercors limestone plateau. It leaves the Grenoble approaches for forest, high pastures and the remote Hauts Plateaux, where long waterless stretches and views towards the Alps precede the descent to Châtillon-en-Diois.',
    'lechweg': 'The Lechweg follows one of the Alps’ last largely wild river landscapes from the Formarinsee in Vorarlberg to the Lechfall at Füssen. Mountain villages, gravel banks, riverside forest and the Holzgau suspension bridge accompany its gradual descent through Austria into Bavaria.',
    'beara-way': 'The Beara Way circles a rugged peninsula shared by Cork and Kerry. Glengarriff, Castletownbere, Allihies and Kenmare are linked by old tracks across mountain passes and coastal hills, with constant views towards Bantry Bay, Kenmare Bay and the offshore islands.',
    'cotswold-way': 'The Cotswold Way follows the limestone escarpment from Chipping Campden to Bath. Broadway Tower, hill forts and beech woods punctuate long views over the Severn Vale, while honey-coloured villages and the final descent to Bath provide a strong architectural thread.',
    'cleveland-way': 'The Cleveland Way begins at Helmsley, crosses the heather moors and escarpment of the North York Moors, then turns south along the coast. Saltburn, Staithes, Whitby and Scarborough lead towards the finish at Filey, combining upland and maritime landscapes in one trail.',
    'thames-path': 'The Thames Path follows the river from its rural source near Kemble to the Thames Barrier at Woolwich. Oxford, Henley, Windsor and central London mark the river’s transformation from a narrow meadow stream into a tidal waterway lined with palaces, docks and famous bridges.',
    'ridgeway': 'The Ridgeway follows an ancient line of travel from the stone landscapes around Avebury to Ivinghoe Beacon. Open chalk downs, prehistoric monuments and broad views dominate the western half; beyond the Thames, woodland and the Chiltern escarpment lead towards the eastern finish.',
    'south-downs-way': 'The South Downs Way crosses the chalk ridge between Winchester and Eastbourne. It passes Iron Age hill forts, beech clumps and the river valleys of the Arun and Ouse before reaching the coast above the white cliffs of the Seven Sisters and Beachy Head.',
    'camino-de-costa-rica': 'The Camino de Costa Rica crosses the country from the Caribbean side to the Pacific, linking rural communities rather than resort centres. Lowland rainforest, Indigenous territory, coffee country and high central ridges create a concentrated journey through Costa Rica’s varied climates and landscapes.',
    'shikoku-henro': 'The Shikoku Henro visits 88 temples associated with Kūkai around the island of Shikoku. The long circuit moves through coastal towns, forested hills and demanding mountain approaches, with the temples providing a repeated rhythm of ritual, rest and encounter across four prefectures.',
    'otter-trail': 'South Africa’s Otter Trail follows a rugged stretch of the Garden Route coast between Storms River Mouth and Nature’s Valley. Forested cliffs, waterfalls, rocky beaches and several river crossings define the five-day journey, with the Bloukrans crossing especially dependent on tide and conditions.',
    'dientes-de-navarino': 'This remote circuit crosses Isla Navarino’s sharp Dientes range south of Puerto Williams. Peat bog, beech forest, boulder fields and exposed passes surround a chain of small lakes, with wide views towards the Beagle Channel, Cape Horn archipelago and mountains of Tierra del Fuego.',
    'hebridean-way': 'The Hebridean Way runs north through the Outer Hebrides from Vatersay to the Butt of Lewis, using ferries and causeways between islands. Machair, long Atlantic beaches, peat moor and crofting settlements accompany the journey through Barra, the Uists, Harris and Lewis.',
    'caminho-da-fe': 'The Caminho da Fé is a Brazilian pilgrimage inspired by the Camino de Santiago, leading through the Mantiqueira highlands towards the national shrine at Aparecida. The main Águas da Prata route crosses coffee country, small towns and repeated hill stages before descending into the Paraíba valley.',
    'arbaeen-walk': 'The walk from Najaf to Karbala is the central pedestrian journey of the Arba’een pilgrimage, following the numbered roadside poles between the shrines of Imam Ali and Imam Husayn. It is a vast managed event, supported by temporary service stations and subject to current security and access controls.',
    'mount-kailash-outer-kora': 'The outer kora circles sacred Mount Kailash from Darchen, passing the monasteries at Chuku and Dirapuk before crossing the high Drölma La and descending by Zutulpuk. The journey is revered in several religions and takes place at extreme altitude under tightly controlled Tibet travel arrangements.',
    'vaishno-devi': 'The pilgrimage climbs from Katra to the cave shrine of Vaishno Devi in the Trikuta Hills. Banganga, Adhkuwari and Sanjichhat are key points on the ascent, which is shared with large numbers of pilgrims and operates under current Shrine Board registration, weather and access rules.',
    'sri-pada-adams-peak': 'Sri Pada is approached by several ancient pilgrim paths, all converging on the steep final staircase to the sacred footprint at the summit. The Hatton route is the shortest and busiest; the Palabaddala and Kuruwita–Erathna approaches make longer journeys through forest and the Peak Wilderness.',
    'tochar-phadraig-croagh-patrick': 'Tóchar Phádraig follows an old pilgrimage road from Ballintubber Abbey across the Mayo countryside to Murrisk at the foot of Croagh Patrick. The final mountain ascent is a separate, much steeper undertaking, rising above Clew Bay to the summit traditionally associated with Saint Patrick’s fast.',
    'warsaw-jasna-gora-pilgrimage': 'This route follows the permanently mapped Warsaw Way of St James towards Częstochowa and the monastery of Jasna Góra. It provides a stable walking line between the capital and Poland’s great Marian shrine, but it is not a claim to reproduce every annually organised pilgrimage or temporary road arrangement.',
})

# A second, route-specific observation gives the longer families enough depth
# without falling back on a universal paragraph about previews or nearby roads.
ROUTE_DETAILS = {
    'national-blue-trail': 'Conceived as a national journey rather than a single mountain traverse, it reveals the variety of Hungary’s uplands and maintains a strong tradition of collecting stamps at recognised checkpoints along the way.',
    'snp-trail': 'Castles, uprising memorials and historic mining or mountain communities add a cultural thread to the ridge walking, while the route’s repeated descents make its long sequence of ranges feel distinctly episodic.',
    'kom-emine': 'The route is the Bulgarian strand of the E3 and a defining national traverse. Its western and central summits give way gradually to lower eastern country before the abrupt Black Sea finish.',
    'haervejen': 'Its line reflects centuries of movement by traders, pilgrims, cattle drovers and armies along Jutland’s watershed. Runic stones, churches and ancient burial mounds repeatedly connect the quiet walking with that deeper history.',
    'baltic-forest-trail': 'Although forest supplies the unifying theme, the journey also includes the Nemunas and Gauja valleys, Lake Peipus, Baltic coastal country and the historic centres of Kaunas, Rīga and Tallinn.',
    'via-francigena': 'Canterbury Cathedral, the Champagne towns, Lausanne, the Great St Bernard Pass, Tuscany and Rome form the historic spine, while the southern continuation reaches Benevento, Bari and Santa Maria di Leuca.',
    'via-de-la-plata': 'The route repeatedly meets the remains of Roman Hispania, from the theatre and bridge at Mérida to long straight tracks, milestones and old towns on the northward journey.',
    'camino-mozarabe': 'Granada, Málaga and Jaén feed separate approaches into the main line, so the character changes from the dry eastern valleys and Sierra Nevada foothills to the olive country around Córdoba.',
    'appalachian-trail': 'Great Smoky Mountains, Shenandoah, the crossing at Harpers Ferry, New England’s White Mountains and the final wilderness in Maine are among the landmarks that give its sections very different identities.',
    'pacific-crest-trail': 'Mojave crossings, the long high passage through Kings Canyon and Yosemite, Lassen’s volcanic country, the Columbia River and Washington’s North Cascades divide the trail into sharply contrasting chapters.',
    'transcaucasian-trail': 'The route is being developed as a connected network rather than a single uniform path, so published sections range from Armenia’s volcanic uplands to Svaneti and Azerbaijan’s Greater Caucasus valleys.',
    'bibbulmun-track': 'Distinctive shelters and trail towns mark progress from the Perth Hills through the forests around Pemberton to Denmark and Albany, where the track finishes beside the Southern Ocean.',
    'australian-alps-walking-track': 'Mount Hotham, the Bogong High Plains, the Snowy Mountains and Namadgi create the main high-country passages, separated by long forested stages and relatively few resupply points.',
    'te-araroa': 'Ninety Mile Beach, the Whanganui River journey, the Tararua Range, the Richmond Ranges and the braided rivers of the South Island are defining episodes rather than a single repeated landscape.',
    'continental-divide-trail': 'The bootheel desert, New Mexico’s volcanic and canyon country, Colorado’s San Juan Mountains, the Great Divide Basin and Glacier National Park each demand a different style of travel.',
    'via-alpina-red-trail': 'The Julian Alps, Dolomites, Ötztal and Bernese Oberland are joined by lower valley crossings and villages, making the walk as much a cultural traverse as a sequence of high passes.',
    'gr34': 'Mont-Saint-Michel Bay, the pink-granite coast, the Crozon Peninsula and the headlands of Finistère are among the major changes of scenery on this exceptionally long coastal path.',
    'gr92': 'Costa Brava coves and Catalan headlands contrast with the flatter shores farther south, while urban promenades, natural parks and occasional inland deviations continually change the walking.',
    'gr5': 'Lake Geneva, Chamonix, the Vanoise, Briançon and the Mercantour create a north-to-south sequence in which the highest massifs gradually give way to the drier mountains above Nice.',
    'gr131': 'Lanzarote and Fuerteventura are stark and arid; Tenerife, La Palma and La Gomera bring pine forest, cloud forest and much higher ground to the island-hopping journey.',
    'wales-coast-path': 'Conwy Castle, the Menai Strait, the cliffs of Ceredigion and Pembrokeshire, Gower and the Severn estuary show how completely the mood changes around the Welsh shore.',
    'arizona-trail': 'Saguaro country and the sky-island ranges of the south give way to the Mogollon Rim, San Francisco Peaks and the immense descent and climb through Grand Canyon.',
    'pacific-northwest-trail': 'Glacier National Park, the Kettle Range, Pasayten Wilderness, North Cascades and Olympic coast provide a series of remote mountain and maritime passages linked by working landscapes and communities.',
    'heysen-trail': 'The cliffs and beaches of the Fleurieu, wine and farming country around the Mount Lofty Ranges, and the red, folded geology of the Flinders make the northbound transformation especially vivid.',
    'pennine-way': 'Kinder Scout, Malham Cove, the high peat around Cross Fell, Hadrian’s Wall and the final Cheviot crossing are the classic landmarks on the northward line.',
    'offas-dyke-path': 'Tintern and the Wye Valley, the Black Mountains, the Shropshire hills and the Clwydian Range show that the earthwork is only one thread in a varied border journey.',
    'southern-upland-way': 'Loch Trool, the hills above Wanlockhead, St Mary’s Loch and the Eildons provide rare focal points on a route celebrated for its spaciousness and solitude.',
    'western-way': 'Maam Valley and Lough Inagh lie beneath the Twelve Bens and Maumturks, while the Mayo half passes Croagh Patrick country and reaches the emptier boglands around the Nephins.',
    'colorado-trail': 'Kenosha Pass, the Sawatch and Collegiate Peaks, Marshall Pass and the San Juan high country bring a succession of long climbs, high traverses and major watershed crossings.',
    'great-divide-trail': 'Waterton, Banff, Kootenay, Yoho and Jasper anchor the southern and central stages; beyond them the route becomes wilder on its way towards Mount Robson and Kakwa.',
    'bruce-trail': 'Niagara Falls, the escarpment above Hamilton, the Blue Mountains and the clear-water cliffs of the Bruce Peninsula form the principal changes of scene along the main trail.',
    'nordkalottleden': 'Abisko, Kilpisjärvi, the Norwegian valleys and the approach to Sulitjelma and Kvikkjokk are joined by border crossings that may pass almost unnoticed on the ground.',
    'alpe-adria-trail': 'Pasterze and the Hohe Tauern, Carinthian lakes, the Soča valley, Karst vineyards and the Gulf of Trieste chart the gradual movement from Alpine to Mediterranean Europe.',
    'trans-bhutan-trail': 'Haa, Thimphu, Punakha, Trongsa and Bumthang lie along the restored route, with traditional suspension bridges and dzong approaches balancing the repeated forested climbs.',
    'long-trail': 'The southern miles share the Appalachian Trail, but north of Maine Junction the path becomes quieter and rougher as it crosses Vermont’s highest Green Mountain summits.',
    'jordan-trail': 'Ajloun’s wooded hills, the Dead Sea escarpment, Dana’s huge valley, Petra’s rock-cut monuments and the sandstone desert of Wadi Rum make the southward progression unusually dramatic.',
    'pekoe-trail': 'Hanthana, Hatton, Horton Plains, Haputale and the high estates around Nuwara Eliya reveal the human history of tea alongside waterfalls, cloud forest and long contouring paths.',
    'sentiero-italia': 'Because the trail spans the country, its sections move from island interiors to the Apennine chain and eventually the great Alpine arc; villages and regional food traditions change just as decisively as the terrain.',
    'pieterpad': 'The route visits the dolmens of Drenthe, crosses the major rivers and reaches the wooded hills around Groesbeek before the final climb of Sint Pietersberg above Maastricht.',
    'slovenian-mountain-trail': 'Maribor’s Pohorje, the exposed Kamnik–Savinja Alps, Triglav country and the limestone Karst provide distinct phases before the red-and-white markers reach the Adriatic.',
    'main-beskid-trail': 'Babia Góra, Gorce, the Low Beskids and the open ridges of the Bieszczady are the major mountain chapters, with long wooded links and pastoral clearings between them.',
    'gr99': 'The upper river passes Orbaneja del Castillo and the vineyards of La Rioja; Zaragoza marks the broad middle valley before the route enters the wetlands and rice fields of the Ebro Delta.',
    'gr4': 'Royan and the Dordogne lead to the Auvergne volcanoes, the Ardèche and Mont Ventoux country, after which the path crosses the Verdon landscapes towards Grasse.',
    'gr6': 'Arcachon’s coastal basin, the Dordogne and Lot valleys, Aubrac, the Cévennes, Luberon and Ubaye form a chain of regions rather than one consistent landscape.',
    'gr7-france': 'The Ballon d’Alsace, Burgundy, Pilat, the Cévennes and the Montagne Noire precede the final Pyrenean approach, with the watershed theme connecting otherwise very different country.',
    'gr9': 'The Jura and Chartreuse introduce the trail before the Vercors, Baronnies and Luberon; farther south the vegetation and light become increasingly Mediterranean on the way to the coast.',
    'israel-national-trail': 'Galilee, the Mediterranean shore, the Jerusalem hills and the enormous Makhtesh Ramon crater provide key transitions before the last desert stages reach the Gulf of Aqaba.',
    'via-adriatica': 'Učka, Velebit, Dinara and Biokovo are among the principal ranges, while Paklenica and other protected landscapes bring walkers close to Croatia’s characteristic limestone cliffs and gorges.',
    'tokai-nature-trail': 'Minoo, the old Nara and Kyoto country, Lake Biwa, the Kiso and Yamanashi hills and the approaches to Mount Takao provide cultural and natural landmarks across central Honshu.',
    'florida-trail': 'Fort Pickens, Eglin’s pine forests, the Suwannee, Ocala, the Kissimmee prairie and Big Cypress divide the walk into recognisable regions, with designated road connectors linking unfinished stretches.',
    'ice-age-trail': 'Interstate and road connections join completed footpath segments, while places such as the Kettle Moraine, Devil’s Lake and the terminal moraines make the glacial story visible on the ground.',
    'st-paul-trail': 'Perge and Aspendos lie near the southern approaches, while Köprülü Canyon, mountain villages and the climb towards the ancient city of Antioch in Pisidia shape the inland journey.',
    'carian-trail': 'The Bozburun and Datça peninsulas, the Gulf of Gökova, Lake Bafa and the hinterland around Muğla give the network several separate strands rather than a single linear character.',

    'north-downs-way': 'Box Hill, the Medway crossing and the pilgrim city of Canterbury are major waypoints; the eastern fork continues through Kent to the sea above Dover.',
    'speyside-way': 'Distillery country around Craigellachie and Aberlour gives way to the upper Spey, Rothiemurchus forest and the broad mountain setting of the Cairngorms.',
    'burren-way': 'The Cliffs of Moher form the Atlantic climax, while Doolin, the limestone around Ballyvaughan and the quieter pastoral country towards Corofin reveal different sides of north Clare.',
    'sheeps-head-way': 'Small settlements and low passes give access to a deeply indented coast, with the lighthouse at the peninsula’s western end providing the natural turning point.',
    'glyndwrs-way': 'The market towns of Knighton, Machynlleth and Welshpool frame long rural stages, while the reservoir at Lake Vyrnwy is one of the route’s clearest landmarks.',
    'peddars-way-norfolk-coast-path': 'Castle Acre breaks the inland journey with priory and castle ruins; beyond Hunstanton, tidal landscapes around Holkham and Blakeney dominate the eastward coastal half.',
    'causeway-coast-way': 'Dunluce Castle, the Giant’s Causeway, Carrick-a-Rede and the cliffs around Fair Head sit between lively resort towns and quieter strands.',
    'yorkshire-wolds-way': 'The Humber Bridge marks the beginning; thereafter dry valleys, chalk grassland and small farming villages carry the path towards the sea at Filey Brigg.',
    'pennine-bridleway': 'The High Peak Trail, limestone country around the Peak District, the Settle Loop and the Mary Towneley Loop give the journey several distinctive multi-use sections.',
    'john-muir-way': 'Loch Lomond, the Antonine Wall and Falkirk Wheel, Edinburgh’s shoreline and the East Lothian coast create a cross-section of central Scotland before the finish at Dunbar.',
    'fife-coastal-path': 'The Forth bridges, Wemyss caves, East Neuk fishing villages and St Andrews are followed by a quieter final stretch around the Tay and inland to Newburgh.',
    'rob-roy-way': 'Loch Venachar, Glen Ogle and the Falls of Dochart mark the west–east passage, while the optional wilder line adds a more remote crossing towards Aberfeldy.',
    'st-cuthberts-way': 'Dryburgh and the River Tweed lead into the Cheviots; beyond Wooler, the final crossing of the tidal sands to Holy Island gives the pilgrimage its unmistakable conclusion.',
    'mourne-way': 'Tollymore and Rostrevor forests frame the crossing, while views towards Slieve Donard, the central reservoirs and Carlingford Lough accompany the higher ground.',
    'national-famine-way': 'Bronze shoe sculptures and other memorial markers recall the 1,490 tenants who walked from Strokestown to Dublin before emigrating during the Great Famine.',
    'kintyre-way': 'Skipness Castle, Carradale Bay and Campbeltown Loch mark the east-coast stages before the route reaches Southend and turns west for a strenuous final passage to Machrihanish. Fishing harbours, whisky country and views across several island groups give each part of the peninsula journey a distinct identity.',
    'arran-coastal-way': 'Goat Fell and the northern ridges rise above the path, while Lochranza Castle, the King’s Cave coast, Holy Isle and Brodick Castle provide memorable landmarks. Parts of the shore cross boulder fields or lie below the high-tide line, making this low-level circuit more demanding than its modest ascent suggests.',
    'loch-lomond-cowal-way': 'Portavadie, Tighnabruaich, Glendaruel, Strachur, Lochgoilhead and Arrochar provide the route’s sequence of small communities. Between them are Kyles of Bute viewpoints, the wooded shore of Loch Eck, remote-feeling forest and three substantial northern climbs before the finish at Inveruglas.',
    'borders-abbeys-way': 'Kelso, Jedburgh, Dryburgh and Melrose abbeys anchor the circuit; Hawick, Selkirk and the Tweed and Teviot valleys connect them. Most walking is moderate, but the higher passage over Black Hill introduces a wilder contrast and opens views south towards the Cheviots.',
    'romans-reivers-route': 'Ae Forest and the Moffat Hills lead to Eskdalemuir, the nearby Samye Ling monastery and the Roman signal-station country around Craik. The final drove roads enter Teviotdale and Hawick through a landscape that can feel remote despite never being far from the settled Border valleys.',
    'barrow-way': 'Rathangan and Athy precede the river journey through Carlow, Leighlinbridge and Graiguenamanagh, where the old navigation works remain a constant presence. The Barrow broadens and becomes increasingly scenic on the wooded final reach to the monastic village of St Mullins.',
    'royal-canal-way': 'Maynooth and Mullingar are the principal towns, and the great Ryewater Aqueduct is among the clearest reminders of the canal’s ambitious construction. Farther west, Abbeyshrule and the quieter Longford countryside lead to Cloondara, where the canal meets the Shannon navigation.',
    'sligo-way': 'Lough Talt, Easky Lough, the Ox Mountains and Union Wood divide the eastbound walk into clear changes of scene. The closing woodland beside Lough Gill passes country associated with the Lake Isle of Innisfree before the trail reaches Dromahair and nearby Creevelea Friary.',
    'south-leinster-way': 'Mount Leinster and the Blackstairs dominate the opening stages before the route reaches Borris, Graiguenamanagh and the River Barrow. Brandon Hill, Inistioge and the wooded Kilkenny valleys then precede the long final approach to the River Suir at Carrick-on-Suir.',
    'blackwater-way': 'The Knockmealdown foothills and the Avondhu country lead through Kilworth, Fermoy and the Blackwater valley towards Mallow and Bweeng. Beyond, the Duhallow Way continues into the uplands around Millstreet, with a notable final climb below Caherbarnagh and the Paps near the Kerry border.',
    'mullerthal-trail': 'The eastern loop joins Echternach with the river country around Rosport; the central loop concentrates the best-known rock landscapes around Berdorf, Consdorf and Müllerthal; the western loop reaches the castles of Beaufort and Larochette through stream valleys and forest. The Wollefsschlucht fissure, Huel Lee cave, Kallektuff spring and Schéissendëmpel waterfall are among the trail’s defining landmarks.',
    'west-highland-way': 'Conic Hill, the rough eastern shore of Loch Lomond, the old military road across Rannoch Moor and the Devil’s Staircase are the route’s defining passages.',
    'john-muir-trail': 'Evolution Valley, Muir Pass, the Rae Lakes, Forester Pass and the final ascent of Whitney concentrate many of the Sierra Nevada’s best-known wilderness landscapes into one journey.',
    'tour-du-mont-blanc': 'Les Houches, Les Contamines, Courmayeur and Champex provide the principal valley stops, while the Col de la Seigne and Grand Col Ferret carry the route across national borders.',
    'gr20': 'The Cirque de la Solitude alternative history, the granite towers around Asco and the lakes near Vizzavona contrast with gentler forest and ridge walking in the south.',
    'rota-vicentina': 'Porto Covo, Vila Nova de Milfontes, Odeceixe and Carrapateira are among the coastal stages, while the inland branch reaches Santiago do Cacém and the lower Alentejo countryside.',
    'lycian-way': 'Ölüdeniz, the ruins of Xanthos and Patara, the long beach at Çıralı and the slopes of Mount Olympos provide a succession of classical and coastal landmarks.',
    'maclehose-trail': 'High Island Reservoir and Sai Kung’s beaches lead to Lion Rock and Tai Mo Shan, creating abrupt transitions between remote-looking coast and the edge of the city.',
}

# On constituent pages, describe what kind of walk this is without spending the
# paragraph touring parts of the route that lie on other maps.  The opening and
# named places then supply the local focus.
SECTION_CONTEXTS = {
    'national-blue-trail': 'Blue waymarks guide this part of Hungary’s cross-country trail through a changing mixture of wooded hills, settled valleys and historic places.',
    'snp-trail': 'Red waymarks follow the Slovak mountain spine here, moving repeatedly between long forested ridges, passes and communities below.',
    'kom-emine': 'This section keeps the west–east logic of the Balkan crest, with wooded traverses alternating with open summits and remote passes.',
    'haervejen': 'Old lanes, heath, forest and farm country give this part of Jutland’s historic travel corridor its quiet, lowland character.',
    'baltic-forest-trail': 'E11 waymarking joins forest roads, lake shores, protected landscapes and small settlements on this part of the Baltic journey.',
    'via-francigena': 'This stretch belongs to the historic Via Francigena pilgrimage, where cathedral towns, old roads and long rural stages carry walkers south towards Rome.',
    'via-de-la-plata': 'Roman roads, old bridges and broad inland landscapes give this part of the Vía de la Plata its distinctive northbound rhythm.',
    'camino-mozarabe': 'This southern Camino is shaped by Andalusian towns, olive country and the long historic approaches that eventually meet the Vía de la Plata.',
    'appalachian-trail': 'Wooded ridges, rocky summits and frequent changes of elevation are characteristic of this part of the Appalachian spine.',
    'pacific-crest-trail': 'This stretch follows the Pacific mountain axis, with the climate and vegetation changing markedly as the path gains or loses elevation.',
    'transcaucasian-trail': 'Mountain paths, remote villages and old travel routes give this published Transcaucasian section a character rooted in its particular Caucasus region.',
    'bibbulmun-track': 'Purpose-built shelters, forest tracks and the distinctive vegetation of south-west Western Australia set the character of this part of the Bibbulmun.',
    'australian-alps-walking-track': 'This is remote Australian high country, where forest roads, open uplands and long distances between services are central to the journey.',
    'te-araroa': 'This part of Te Araroa combines established tracks with the roads, beaches, rivers or rural links needed to make a continuous national journey.',
    'continental-divide-trail': 'The route stays close to the great Rocky Mountain watershed here, moving between exposed high ground and the valleys or basins below.',
    'via-alpina-red-trail': 'This part of the Red Trail joins Alpine valleys and high passes, with villages and local paths providing the links between mountain groups.',
    'gr34': 'The old customs path keeps returning to the sea here, rounding headlands and estuaries while passing beaches, ports and cliff-lined shore.',
    'gr92': 'This Mediterranean section alternates between shoreline walking, settled coast and the inland deviations needed to cross difficult headlands or developed areas.',
    'gr5': 'The GR5 climbs and descends between Alpine valleys on this section, using high passes and long-established mountain paths.',
    'gr131': 'Volcanic terrain, ocean views and the individual climate of the island give this GR131 crossing its own identity.',
    'wales-coast-path': 'This part of the Wales Coast Path stays closely tied to the shore while responding to estuaries, cliffs, settlements and the changing coastal geology.',
    'arizona-trail': 'Desert vegetation, high plateaux or pine-clad mountain country define this part of Arizona’s northbound trail, depending on elevation.',
    'pacific-northwest-trail': 'This is a rugged east–west journey, using mountain paths, forest roads and community links to cross a sparsely settled part of the north-west.',
    'heysen-trail': 'The Heysen changes character quickly here as it moves between farming country, wooded ranges and the drier landscapes farther north.',
    'pennine-way': 'Moorland, stone paths and sustained upland walking mark this part of England’s Pennine backbone.',
    'offas-dyke-path': 'The border landscape combines old earthwork, wooded valleys, farmland and open ridges on this part of the walk.',
    'southern-upland-way': 'Forest, open moor and quiet upland stages give this part of Scotland’s coast-to-coast trail its spacious character.',
    'western-way': 'Lake country, mountain passes and Atlantic bogland shape this part of the Western Way through the west of Ireland.',
    'colorado-trail': 'Long climbs through forest lead repeatedly to high, open ground on this part of the Colorado Rockies traverse.',
    'great-divide-trail': 'This section follows the Canadian Rockies through major protected landscapes and increasingly remote wilderness close to the Continental Divide.',
    'bruce-trail': 'Woodland, farmland and the cliff edge of the Niagara Escarpment provide the consistent thread on this part of the Bruce Trail.',
    'nordkalottleden': 'Open tundra, birch forest, lakes and exposed passes define this remote Arctic section, where settlements and road access are widely spaced.',
    'alpe-adria-trail': 'This part of the Alpe-Adria journey links valleys and mountain foothills as the landscape gradually changes between Alpine and Adriatic Europe.',
    'trans-bhutan-trail': 'Historic footpaths, dzongs, villages and repeated forested passes shape this east–west section across Bhutan.',
    'long-trail': 'The path keeps to Vermont’s Green Mountain ridge, crossing wooded summits and gaps with only occasional descents to roads and towns.',
    'jordan-trail': 'Old paths and desert or mountain landscapes carry this part of the Jordan Trail between communities and major historic sites.',
    'pekoe-trail': 'Tea estates, mountain villages and contouring paths through Sri Lanka’s Central Highlands define this part of the Pekoe Trail.',
    'sentiero-italia': 'This section uses regional paths to continue Sentiero Italia through the particular villages, passes and mountain landscapes of its province or island.',
    'pieterpad': 'Rural lanes, woodland and river or heath landscapes accompany this part of the Netherlands’ best-known long-distance walk.',
    'slovenian-mountain-trail': 'Red-and-white markers link mountain huts, forests and exposed limestone country on this part of Slovenia’s classic traverse.',
    'main-beskid-trail': 'Wooded Carpathian ridges, mountain villages and pastoral clearings give this part of the red-blazed Beskid route its character.',
    'gr99': 'The Ebro remains the thread of the journey here, leading through the particular gorges, towns, farmland or dry lowlands of this section.',
    'gr4': 'This section continues the GR4’s west–east crossing through a distinct French landscape of villages, forest, plateau or mountain country.',
    'gr6': 'Old paths and rural tracks carry the GR6 through the contrasting valleys, plateaux and uplands found on this section.',
    'gr7-france': 'The watershed theme remains present as this part of the GR7 crosses ridges, forest and the rural landscapes between its stage towns.',
    'gr9': 'This section follows the long southward transition from Jura and Alpine foothills towards the warmer, drier landscapes of Provence.',
    'israel-national-trail': 'This part of the national trail reflects its region closely, whether wooded northern hills, settled central country or the open Negev desert.',
    'via-adriatica': 'Limestone ridges, mountain paths and Adriatic viewpoints give this Croatian section its strong Dinaric character.',
    'tokai-nature-trail': 'Forested hills, temple country and historic settlements shape this part of the long nature trail between the Osaka and Tokyo regions.',
    'florida-trail': 'Pine forest, wetlands, rivers or prairie define this regional section, with marked road connectors retained where the footpath is unfinished.',
    'ice-age-trail': 'Moraines, kettle country, woodland and farmland reveal Wisconsin’s glacial history here, with road walks connecting unfinished trail segments.',
    'st-paul-trail': 'Roman roads, forest tracks and mountain paths give this inland section of the St Paul Trail its mixture of archaeology and wild Taurus country.',
    'carian-trail': 'Old stone paths, pine forest, villages and ancient sites shape this strand of the Carian Trail through south-west Turkey.',
}

SECTION_NOTES = {
    'national-blue-trail': 'The traditional checkpoint-stamping culture is part of the route, while services and transport vary considerably between upland sections.',
    'snp-trail': 'Long ridge days, rapidly changing mountain weather and seasonal water availability make current local information important.',
    'kom-emine': 'The maps cover the classic Kom–Emine route; the newly announced western E3 extension is not included until a complete redistribution-cleared line is available.',
    'haervejen': 'Much of the walking is gentle, but branch choices, accommodation and occasional route changes should be checked against current official information.',
    'baltic-forest-trail': 'The official route is arranged as 102 stages; surfaces and service spacing vary widely across the three countries.',
    'via-francigena': 'Waymarking and surfaces vary by country, but the succession of historic stopping places keeps the pilgrimage identity clear.',
    'via-de-la-plata': 'Long open stages and summer heat can matter as much as climbing on this largely inland Camino.',
    'camino-mozarabe': 'Distances between services can be substantial, particularly on the quieter approaches before the branches converge.',
    'appalachian-trail': 'White blazes, shelters and road crossings structure the walking, although weather and footing can change quickly on exposed ridges.',
    'pacific-crest-trail': 'Water availability, lingering snow and wildfire closures can all reshape the practical journey from one season to another.',
    'transcaucasian-trail': 'Some stages are newly developed and remote, so the quality of tread and waymarking is not uniform throughout.',
    'bibbulmun-track': 'Purpose-built campsites provide a regular rhythm, while fire conditions and seasonal water remain important practical considerations.',
    'australian-alps-walking-track': 'The route is deliberately remote and sometimes lightly marked, requiring self-reliance between infrequent road crossings.',
    'te-araroa': 'Road links, river crossings and occasional route changes are part of the trail’s character as well as its continuous footpaths.',
    'continental-divide-trail': 'Alternatives are integral to the CDT, allowing hikers to respond to snow, fire, water and personal route choices.',
    'via-alpina-red-trail': 'Daily climbs are often substantial, but huts, villages and public transport provide regular points of contact with the valleys.',
    'gr34': 'Tides affect a few estuary and beach passages, while the constant succession of coves makes even modest stages feel varied.',
    'gr92': 'Waymarking and continuity differ between regions, especially where development or natural obstacles push the path inland.',
    'gr5': 'Mountain huts and valley settlements support the route, but high passes remain sensitive to snow and fast-changing weather.',
    'gr131': 'Exposure to sun, wind and limited water is often more significant than altitude on the lower and drier islands.',
    'wales-coast-path': 'Tides, estuary crossings and repeated short climbs give the coast a more varied profile than its elevations suggest.',
    'arizona-trail': 'Water sources are widely spaced and seasonal, making current trail information especially important on the desert sections.',
    'pacific-northwest-trail': 'Navigation and resupply demand care because established trail alternates with road links and less-developed mountain sections.',
    'heysen-trail': 'The trail is generally walked outside the fire-danger closure season, when cooler conditions and available water are more dependable.',
    'pennine-way': 'Peat, rain and wind can make the uplands slow even where the route is well signed and heavily travelled.',
    'offas-dyke-path': 'Frequent villages break up the journey, but the border hills still deliver repeated steep climbs and exposed ridges.',
    'southern-upland-way': 'Long distances between settlements and the exposed moors reward careful stage planning despite generally clear waymarking.',
    'western-way': 'Wet ground and exposed passes are part of the western landscape, while road and village links provide natural stage breaks.',
    'colorado-trail': 'Altitude, afternoon storms and seasonal snow make the high passes the controlling factors on many stages.',
    'great-divide-trail': 'The route includes unbridged rivers and lightly developed wilderness, with alternatives and current conditions central to planning.',
    'bruce-trail': 'Side trails are extensive, but the main route is identified by its white blazes along the escarpment.',
    'nordkalottleden': 'Huts help divide the journey, though river crossings, insects and sudden Arctic weather can strongly affect progress.',
    'alpe-adria-trail': 'The route is arranged as village-to-village stages, balancing sustained walking with regular accommodation and transport access.',
    'trans-bhutan-trail': 'Repeated passes create significant ascent even where individual elevations appear moderate, and local arrangements remain important.',
    'long-trail': 'Roots, mud and steep rocky pitches make daily distances in the Green Mountains slower than mileage alone suggests.',
    'jordan-trail': 'Heat, water and the distance between communities shape the walking, particularly as the route moves into the south.',
    'pekoe-trail': 'Estate roads and footpaths provide the line, with mist, rain and working tea-country access all part of the experience.',
    'sentiero-italia': 'Waymarking and accommodation reflect regional traditions, so each section needs to be approached on its own terms.',
    'pieterpad': 'The route is readily staged around towns and public transport, making it unusually accessible for a long national trail.',
    'slovenian-mountain-trail': 'Some high sections are exposed and protected by cables, while lower stages use gentler forest and ridge paths.',
    'main-beskid-trail': 'Long forested ridges and limited shortcuts make sensible stage planning more important than the modest absolute elevations suggest.',
    'gr99': 'Floodplain conditions, heat and occasional river diversions can affect progress even though the route generally remains low.',
    'gr4': 'The route’s enormous regional range means waymarking, accommodation and terrain change substantially from one section to the next.',
    'gr6': 'Village spacing varies greatly, and the higher Massif Central and Alpine stretches require a different pace from the western lowlands.',
    'gr7-france': 'The long watershed line includes quiet, sparsely serviced uplands where careful stage planning matters more than technical difficulty.',
    'gr9': 'Summer heat becomes increasingly important in the south, while northern and higher stages can remain cool and wet.',
    'israel-national-trail': 'Water, heat and temporary access restrictions are essential considerations, especially on the long desert passages.',
    'via-adriatica': 'Karst terrain, scarce surface water and exposed ridges make this a demanding route despite frequent views of the coast.',
    'tokai-nature-trail': 'The path mixes mountain trail with roads, temple approaches and settled countryside rather than remaining continuously wild.',
    'florida-trail': 'Water levels, prescribed burns and seasonal closures can materially change conditions in the forests and wetlands.',
    'ice-age-trail': 'Road walks remain part of the official continuous route wherever purpose-built trail has not yet been completed.',
    'st-paul-trail': 'Heat, water and variable waymarking make current local information particularly valuable away from the better-used stages.',
    'carian-trail': 'The network is often rugged and lightly used, with water availability and local access varying around the peninsulas.',
}

# Sections with intentionally sparse destination labels receive a short local
# observation here, so their prose is still anchored to that particular map.
SECTION_DETAILS = {
    'florida-trail-1-western-panhandle': 'From Fort Pickens, the route begins among the dunes and coastal waters of Santa Rosa Island before turning inland through the pine country of the western Panhandle.',
    'florida-trail-2-eastern-panhandle': 'The eastern Panhandle brings sandy forest paths, clear creeks and long passages through public forest before the trail approaches the Aucilla country.',
    'florida-trail-3-north-florida-west': 'This section crosses the spring-fed rivers, hardwood hammocks and rural landscapes of north Florida between the Aucilla and Suwannee regions.',
    'florida-trail-4-north-florida-east': 'The Suwannee and north-eastern forest country lead towards the broad sand-pine and spring landscapes associated with Ocala.',
    'florida-trail-5-central-florida-north': 'Ocala National Forest, clear springs and the lakes and pinewoods of central Florida dominate this part of the trail.',
    'florida-trail-6-central-florida-south': 'The walking opens into central Florida’s cattle country, marshes and prairie, with the Kissimmee watershed becoming the principal landscape.',
    'florida-trail-7-south-florida-north': 'Canals, wetlands and the broad agricultural plain around Lake Okeechobee carry the route towards the wilder country of the south.',
    'florida-trail-8-big-cypress': 'Big Cypress is the trail’s celebrated wetland finish, where cypress strands, dwarf forest and seasonally flooded ground lead towards the Oasis Visitor Center.',
    'ice-age-trail-1-western-terminus-st-croix': 'The western journey begins beside the St Croix River at Interstate State Park, then follows moraines and wooded lake country across north-west Wisconsin.',
    'ice-age-trail-2-blue-hills-chippewa': 'The Blue Hills and Chippewa Moraine bring steep short climbs, kettle lakes and forested ridges left by the edge of the last ice sheet.',
    'ice-age-trail-3-rib-lake-central-wisconsin': 'Around Rib Lake and central Wisconsin, quiet forest and farmland alternate with long moraine ridges and connecting road walks.',
    'ice-age-trail-4-portage-south-central': 'The south-central section reaches the dramatic quartzite bluffs around Devil’s Lake before continuing through rolling glacial terrain near the Wisconsin River.',
    'ice-age-trail-5-kettle-moraine-janesville': 'The Kettle Moraine supplies the classic landscape of steep hummocks, lakes and wooded ridges, followed by gentler country towards Janesville.',
    'ice-age-trail-6-eastern-terminus-door-county': 'The final section passes the lakes and drumlin country of eastern Wisconsin before reaching the trail’s eastern terminus in Door County.',
    'bibbulmun-track-1-kalamunda-dwellingup': 'The opening stages leave the Perth Hills at Kalamunda for jarrah forest, granite outcrops and reservoir country on the way to Dwellingup.',
    'bibbulmun-track-2-dwellingup-donnelly-river': 'South of Dwellingup, river valleys and increasingly tall forest accompany the track through the Murray and Blackwood country towards Donnelly River.',
    'bibbulmun-track-3-donnelly-river-walpole': 'Karri forest, old timber towns and the lake country around Pemberton lead towards the giant tingle trees and inlets near Walpole.',
    'bibbulmun-track-4-walpole-albany': 'The final stages repeatedly meet the Southern Ocean, crossing beaches, granite headlands, coastal heath and the inlets around Denmark before Albany.',
    'australian-alps-walking-track-1-walhalla-hotham': 'From historic Walhalla, the track enters Victoria’s forested ranges and climbs through increasingly open high country towards Mount Hotham.',
    'australian-alps-walking-track-2-hotham-dead-horse-gap': 'The central Victorian section crosses the Bogong High Plains and remote headwaters before reaching the alpine country around Dead Horse Gap.',
    'australian-alps-walking-track-3-dead-horse-gap-tharwa': 'The northern section traverses the Snowy Mountains and Kosciuszko high country, then continues through Namadgi towards Tharwa in the ACT.',
    'te-araroa-1-northland': 'Cape Reinga, Ninety Mile Beach, kauri forest and the long estuaries of Northland create a remote and strongly maritime opening to Te Araroa.',
    'te-araroa-2-auckland': 'The Auckland section mixes wild west-coast beaches and forested ranges with ferries, suburbs and harbour crossings through New Zealand’s largest city.',
    'te-araroa-3-waikato': 'South of Auckland, the route crosses Waikato farmland, follows the river country and climbs towards the volcanic landscapes of the central plateau.',
    'te-araroa-4-whanganui': 'The Whanganui section includes the river journey itself, followed by hill country and rural tracks on the southward approach.',
    'te-araroa-5-manawatu': 'Farm tracks, river valleys and the forested Tararua foothills give the Manawatū section a gradual transition towards more sustained mountain terrain.',
    'te-araroa-6-wellington': 'The Tararua Range provides the demanding centrepiece before the route reaches the coast and threads through the Wellington hills to Cook Strait.',
    'te-araroa-7-marlborough': 'After crossing Cook Strait, the South Island journey begins with the Queen Charlotte country and the long mountain approaches of the Richmond Ranges.',
    'te-araroa-8-tasman': 'The Richmond Ranges and Nelson Lakes bring rugged ridges, beech forest and long valleys to this demanding northern South Island section.',
    'te-araroa-9-canterbury': 'High-country stations, braided rivers and broad tussock valleys dominate Canterbury, with river conditions often determining the practical line of travel.',
    'te-araroa-10-otago': 'Otago combines the Southern Alps foothills with open basins, old tracks and the settled lake country around Wānaka and Queenstown.',
    'te-araroa-11-southland': 'The final section crosses Southland’s farmland, forests and low hills before the trail reaches the southern coast at Bluff.',
    'gr34-1-mont-saint-michel-erquy': 'Mont-Saint-Michel Bay, Saint-Malo and the headlands of the Emerald Coast lead west towards the cliffs and beaches around Erquy.',
    'gr34-2-erquy-keriec': 'The path rounds the deeply indented north Breton coast through Saint-Brieuc Bay and the pink-granite landscapes farther west.',
    'gr34-3-keriec-portsall': 'Rocky coves, island views and the exposed headlands of northern Finistère accompany the route towards the coast around Portsall.',
    'gr34-4-portsall-pointe-du-raz': 'The Atlantic grows wilder around the western tip of Brittany, with major headlands and the roadsteads of Brest preceding the Pointe du Raz.',
    'gr34-5-pointe-du-raz-le-magouero': 'South Finistère brings surf beaches, fishing ports and the long sweep of the coast through Cornouaille towards Morbihan.',
    'gr34-6-le-magouero-le-tour-du-parc': 'The path explores the sheltered rias, islands and intricate shoreline around Lorient and the Gulf of Morbihan.',
    'gr34-7-le-tour-du-parc-saint-nazaire': 'The final stretch leaves the Gulf of Morbihan for the Guérande peninsula, salt-marsh country and the Loire estuary at Saint-Nazaire.',
    'gr92-1-portbou-baixador-vallvidrera': 'From the French border, the trail follows the Costa Brava past headlands, fishing towns and coves before entering the Barcelona hills.',
    'gr92-2-baixador-vallvidrera-les-cases-alcanar': 'South of Barcelona, coastal ranges, beaches and the Ebro Delta create a long transition towards the southern edge of Catalonia.',
    'gr92-3-guardamar-pilar-horadada': 'This Valencian section follows low Mediterranean shore, dunes, lagoons and intensely settled coastal country near the Segura mouth.',
    'gr92-4-san-pedro-pinatar-aguilas': 'Murcia’s route passes salt lagoons and the Mar Menor before reaching a drier, rockier coast towards Cartagena and Águilas.',
    'gr92-5-nerja-tarifa': 'The Andalusian line links the cliffs near Nerja with Málaga, the Costa del Sol and the wind-exposed shore approaching Tarifa.',
    'gr5-1-saint-gingolph-les-houches': 'The Alpine GR5 begins beside Lake Geneva, crosses the Chablais and approaches the Mont Blanc country through a succession of green mountain valleys.',
    'gr5-2-les-houches-tignes': 'From the Chamonix valley, the route crosses Beaufortain and the high Vanoise approaches towards the resort and lake country around Tignes.',
    'gr5-3-tignes-briancon': 'High passes through Vanoise and the Maurienne lead towards the fortified mountain town of Briançon, with some officially mapped discontinuities retained.',
    'gr5-4-briancon-saint-etienne-de-tinee': 'South of Briançon, the Queyras and Ubaye ranges bring drier valleys, larch forest and repeated high crossings towards the Tinée.',
    'gr5-5-saint-etienne-de-tinee-nice': 'The final section crosses Mercantour country before the mountains fall away through Mediterranean vegetation to the streets and seafront of Nice.',
    'gr131-1-lanzarote': 'Lanzarote’s crossing moves between volcanic cones, black lava and pale villages on an arid island with almost continuous Atlantic horizons.',
    'gr131-2-fuerteventura': 'Fuerteventura offers a long dry traverse of eroded hills, broad plains and sandy coast, with settlements widely spaced along the Camino Natural.',
    'gr131-3-gran-canaria': 'The Gran Canaria crossing climbs from the north-west into a rugged volcanic interior of deep barrancos, pine forest and high viewpoints.',
    'gr131-4-tenerife': 'Tenerife’s route rises through pine forest to the high, dry margins of Teide before descending across the southern slopes towards Arona.',
    'gr131-5-la-gomera': 'Steep barrancos and laurel forest shape the La Gomera crossing between San Sebastián and the northern valleys around Vallehermoso.',
    'gr131-6-la-palma': 'El Bastón crosses La Palma by way of the Caldera de Taburiente rim and the volcanic ridge of Cumbre Vieja towards Fuencaliente.',
    'gr131-7-el-hierro': 'The Camino de la Virgen traverses El Hierro’s high central ridge, linking village country, cloud forest and exposed volcanic slopes above the Atlantic.',
    'main-beskid-trail-1-ustron-lopuszna': 'From Ustroń, the red markers cross the Silesian and Żywiec Beskids, with Babia Góra and the long Gorce ridge providing the major high points before Łopuszna.',
    'main-beskid-trail-2-lopuszna-krempna': 'This central stretch passes through the lower, deeply forested Sącz and Low Beskids, where long ridges are broken by old Lemko villages and quiet passes.',
    'main-beskid-trail-3-krempna-wolosate': 'Beyond Krempna, the route reaches the Bieszczady and its open połoniny, finishing at Wołosate beneath the highest ridges of south-eastern Poland.',
    'pieterpad-1-pieterburen-vorden': 'The northern half leaves the Wadden coast, crosses Groningen and the heath and dolmen country of Drenthe, then follows the eastern Netherlands towards Vorden.',
    'pieterpad-2-vorden-sint-pietersberg': 'South of Vorden, the path crosses the Rhine, Waal and Maas landscapes before entering Limburg’s wooded hills and finishing above Maastricht at Sint Pietersberg.',
    'arizona-trail-1-mexico-border-oracle': 'From the Mexican border, the trail crosses the Huachuca, Santa Rita and Rincon sky islands, repeatedly climbing from Sonoran desert into pine and oak woodland.',
    'arizona-trail-2-oracle-flagstaff': 'North of Oracle, desert and the Gila River give way to the Mogollon Rim and the pine forests surrounding the high country near Flagstaff.',
    'arizona-trail-3-flagstaff-utah-border': 'The final section passes the San Francisco Peaks, crosses Grand Canyon from rim to rim and continues over the Kaibab Plateau to the Utah line.',
    'gr6-1-arcachon-esclottes': 'The route begins by Arcachon Bay, crosses the Landes forest and enters the vineyards and rolling country east of the Garonne on its way to Esclottes.',
    'gr6-2-esclottes-souillac': 'Bastide towns, limestone plateaux and the Dordogne valley shape the journey east towards Souillac and the edge of the Massif Central.',
    'gr6-3-souillac-espalion': 'From the Dordogne, the path crosses the limestone causses and Lot valley before reaching the volcanic and pastoral approaches to Aubrac near Espalion.',
    'gr6-4-espalion-cardet': 'Aubrac’s open high plateau gives way to the Cévennes, where old stone paths descend through chestnut forest and deep valleys towards Cardet.',
    'gr6-5-cardet-saint-saturnin-les-apt': 'The trail crosses Mediterranean foothills, the Rhône-side country and the limestone landscapes of Provence before reaching the Luberon village of Saint-Saturnin-lès-Apt.',
    'gr6-6-saint-saturnin-les-apt-saint-paul-sur-ubaye': 'The last section leaves the Luberon, crosses the Verdon and increasingly high Provençal Alps, and finishes in the Ubaye valley.',
    'gr9-1-saint-amour-loisieux': 'The northern section crosses the folded limestone ridges and forest of the Jura before turning towards the foothills above the Rhône.',
    'gr9-2-loisieux-saillans': 'Chartreuse and the broad Vercors plateau dominate this section, which moves from Alpine foothills into the Drôme valley at Saillans.',
    'gr9-3-saillans-apt': 'South of the Drôme, the route enters the Baronnies and reaches Mont Ventoux country before continuing among the ochre and limestone landscapes around Apt.',
    'gr9-4-apt-port-grimaud': 'The final stages cross the Luberon and wooded Var hills, then descend through increasingly Mediterranean country to the Gulf of Saint-Tropez.',
    'offas-dyke-path-1-chepstow-knighton': 'Chepstow and the Wye Valley lead to the Black Mountains and the rolling border country around Hay-on-Wye before the route reaches Knighton.',
    'offas-dyke-path-2-knighton-prestatyn': 'North of Knighton, long sections beside the dyke cross the Shropshire hills and Clwydian Range before descending to the Irish Sea at Prestatyn.',
    'gr4-1-royan-abjat-sur-bandiat': 'From the Gironde shore at Royan, the GR4 crosses the Saintonge and Angoulême country before entering the wooded limestone landscapes of Périgord.',
    'gr4-2-abjat-sur-bandiat-pontaumur': 'The trail leaves Périgord for the green uplands of Limousin and climbs towards the volcanic western approaches of the Auvergne.',
    'gr4-3-pontaumur-saint-alban-en-montagne': 'Puy de Dôme and the Auvergne volcanoes dominate the first half, followed by high pastoral country and the headwaters of the Loire.',
    'gr4-4-saint-alban-en-montagne-carpentras': 'The route crosses the Ardèche and enters Provence by way of limestone plateaux and the country around Mont Ventoux before reaching Carpentras.',
    'gr4-5-carpentras-grasse': 'The final section passes the southern flank of Mont Ventoux, the Verdon gorge and the pre-Alpine ridges before descending to Grasse.',
    'slovenian-mountain-trail-1-maribor-ljubno': 'The route begins in Maribor and crosses the forested Pohorje plateau, then follows a chain of lower summits and huts towards Ljubno.',
    'slovenian-mountain-trail-2-ljubno-kranjska-gora': 'The Kamnik–Savinja Alps bring steeper limestone peaks and exposed paths before the trail crosses towards the Julian Alps at Kranjska Gora.',
    'slovenian-mountain-trail-3-kranjska-gora-debeli-rtic': 'Triglav country, the Soča valley and the Karst lead from Slovenia’s highest mountains to the Adriatic finish at Debeli Rtič.',
    'via-alpina-red-trail-1-muggia-tarvisio': 'The Red Trail begins near the Adriatic, crosses Slovenia’s Karst and Julian Alps, and enters Austria near the mountain town of Tarvisio.',
    'via-alpina-red-trail-2-tarvisio-antholz': 'Carnic border ridges and the eastern Dolomites provide the high ground on the way towards the Antholz valley in South Tyrol.',
    'via-alpina-red-trail-3-antholz-garmisch-partenkirchen': 'This section crosses the central Tyrolean Alps through long valleys and high passes before reaching the Wetterstein country around Garmisch-Partenkirchen.',
    'via-alpina-red-trail-4-garmisch-partenkirchen-weisstannen': 'The route continues west through the Bavarian and Vorarlberg Alps, then enters eastern Switzerland on the approach to Weisstannen.',
    'via-alpina-red-trail-5-weisstannen-kandersteg': 'High Swiss passes link the Glarus country with the Bernese Oberland, where great peaks rise above valleys leading towards Kandersteg.',
    'via-alpina-red-trail-6-kandersteg-sainte-foy-tarentaise': 'The trail crosses the western Bernese and Valais Alps, passes French-speaking valleys and reaches the Tarentaise near Sainte-Foy.',
    'via-alpina-red-trail-8-ceillac-monaco': 'From the Queyras, the final section crosses the southern Alps and Mercantour before making its long descent through Mediterranean hills to Monaco.',
    'continental-divide-trail-1-crazy-cook-gila-wilderness': 'The route leaves the Mexican border through the Chihuahuan Desert and basin-and-range country before reaching the wooded mountains and canyons of the Gila.',
    'continental-divide-trail-2-gila-wilderness-cuba': 'Gila River crossings and volcanic uplands lead north through western New Mexico towards the mesas and badlands around Cuba.',
    'continental-divide-trail-3-cuba-wolf-creek-pass': 'From northern New Mexico the trail climbs into Colorado’s San Juan Mountains, where high ridges carry it towards Wolf Creek Pass.',
    'continental-divide-trail-4-wolf-creek-pass-leadville': 'The southern Rockies remain high and exposed through the San Juans and Sawatch approaches, with old mining country accompanying the route towards Leadville.',
    'continental-divide-trail-6-rabbit-ears-pass-wind-river-range': 'North of Rabbit Ears Pass, the divide crosses broad Wyoming basins and the remote Great Divide Basin before the Wind River Range rises ahead.',
    'continental-divide-trail-7-wind-river-range-west-yellowstone': 'The Wind River high country, Wyoming Range and geothermal landscapes around Yellowstone make this one of the most varied northern sections.',
    'continental-divide-trail-8-west-yellowstone-big-hole': 'The route leaves Yellowstone for the Centennial and Beaverhead ranges, following the Montana–Idaho divide towards the Big Hole valley.',
    'continental-divide-trail-9-big-hole-helena': 'Historic mining country and long forested ridges lead north from the Big Hole through the Anaconda and Butte region towards Helena.',
    'gr7-france-1-ballon-alsace-reulle-vergy': 'The GR7 begins on the high Vosges, follows long forested ridges and descends through Burgundy’s quieter uplands and vineyard country.',
    'gr7-france-2-reulle-vergy-villecheneve': 'Burgundy gives way to the wooded hills and pastoral ridges of the Beaujolais and Lyonnais on the southward journey.',
    'gr7-france-3-villecheneve-mende': 'The route crosses Pilat, the volcanic Velay and the high Margeride before reaching Mende in the upper Lot valley.',
    'gr7-france-4-mende-courniou': 'From the limestone causses near Mende, the trail enters the Cévennes and crosses the southern Massif Central towards Courniou.',
    'gr7-france-5-courniou-andorra-la-vella': 'The Montagne Noire and Corbières lead into increasingly high Pyrenean country before the route reaches Andorra la Vella.',
    'pacific-northwest-trail-1-chief-mountain-bonners-ferry': 'From Glacier National Park, the trail crosses the Whitefish Range and the forested border country of north-west Montana towards Bonners Ferry.',
    'pacific-northwest-trail-2-bonners-ferry-republic': 'The Selkirk Mountains, Kettle River country and isolated communities of north-eastern Washington shape the route towards Republic.',
    'pacific-northwest-trail-3-republic-ross-lake': 'West of Republic, the trail crosses the Kettle Range and remote Pasayten country before reaching the North Cascades around Ross Lake.',
    'pacific-northwest-trail-4-ross-lake-deception-pass': 'North Cascades passes give way to the Skagit valley and the salt water of Puget Sound, finishing this section at Deception Pass.',
    'heysen-trail-3-tanunda-burra': 'The route leaves the Barossa vineyards for open farming country and the historic copper-mining town of Burra.',
    'heysen-trail-4-burra-spalding': 'North of Burra, the landscape becomes drier and more spacious as the path crosses the Mid North towards Spalding.',
    'heysen-trail-5-spalding-wirrabara-forest': 'The trail follows ranges and agricultural valleys north, with Wirrabara Forest providing a cooler, wooded landmark before the Flinders approaches.',
    'gr99-1-fontibre-briones': 'From the Ebro’s spring at Fontibre, the route follows the young river through Cantabrian valleys and gorges before entering the vineyards around Briones.',
    'gr99-2-briones-ribaforada': 'La Rioja’s vineyards, Logroño and the broad middle Ebro valley lead east through Navarra towards Ribaforada.',
    'gr99-3-ribaforada-sastago': 'The river passes Tudela and Zaragoza, then winds through increasingly dry lowlands and old riverside towns towards Sástago.',
    'gr99-4-sastago-riumar': 'The final section follows the lower Ebro past historic crossings to Tortosa, then enters the rice fields and wetlands of the delta at Riumar.',
    'southern-upland-way-1-portpatrick-melrose': 'The west coast at Portpatrick gives way to Galloway forest, Loch Trool and the Lowther Hills before the route reaches the Eildons above Melrose.',
    'southern-upland-way-2-melrose-cockburnspath': 'From Melrose, the trail crosses the quieter Border hills and farmland before descending through the eastern Lammermuirs to the North Sea.',
    'via-de-la-plata-1-seville-zafra': 'The route leaves Seville through the Roman site of Itálica, crosses the Sierra Morena and continues among the dehesas of southern Extremadura towards Zafra.',
    'via-adriatica-3-knin-ploce': 'Dinara and the high Dalmatian ranges dominate this section, which crosses rugged limestone country above the coast before reaching the Neretva region.',
    'via-adriatica-4-ploce-prevlaka': 'The southern journey passes the mountains above Dubrovnik and the narrow coastal hinterland before reaching Prevlaka at Croatia’s far end.',
    'wales-coast-path-1-chester-caernarfon': 'The route follows the Dee estuary and north Wales resorts, rounds Great Orme and reaches the Menai Strait beneath Caernarfon Castle.',
    'wales-coast-path-3-aberystwyth-tenby': 'Cardigan Bay leads into the cliffs, beaches and tiny harbours of Pembrokeshire before the route reaches the historic port of Tenby.',
    'colorado-trail-2-collegiate-routes': 'The Collegiate East and West alternatives divide around the Sawatch Range, offering valley-side forest or a much higher traverse beneath the Collegiate Peaks.',
    'sentiero-italia-2-sicily': 'The Sicilian stages cross the island’s northern mountain chain through the Madonie, Nebrodi and Peloritani ranges between Trapani and the Strait of Messina.',
    'sentiero-italia-14-piedmont-west': 'This western Piedmont section follows high valleys and military roads through the Ligurian, Maritime and Cottian Alps towards the historic crossing at Susa.',
    'trans-bhutan-trail-2-yotong-la-trashigang': 'East of Yotong La, the trail crosses Bumthang’s cultural heartland and a succession of forested passes before descending towards Trashigang.',
    'western-way-galway': 'Oughterard, Maam and Lough Inagh lie beneath the Maumturks and Twelve Bens before the path reaches Killary Harbour at Leenaun.',
    'western-way-mayo': 'From Leenaun the route passes Croagh Patrick country, Newport and the Great Western Greenway approaches before entering the remote boglands around the Nephins.',
    'appalachian-trail-3-damascus-daleville': 'From Damascus, the trail crosses the high open country around Mount Rogers and follows long Virginia ridges towards the Roanoke valley at Daleville.',
    'appalachian-trail-7-north-adams-gorham': 'Mount Greylock, the Green Mountains and the White Mountains bring sustained New England climbing between North Adams and Gorham.',
    'via-francigena-1-canterbury-reims': 'Canterbury and the North Downs lead to Dover; after the Channel break at Calais, the pilgrimage continues through the plains and cathedral towns of northern France to Reims.',
    'via-francigena-2-reims-langres': 'Reims Cathedral, Châlons-en-Champagne and Vitry-le-François punctuate a largely rural journey through Champagne before the climb to the walled hill town of Langres.',
    'via-francigena-3-langres-lausanne': 'From Langres, the path crosses the wooded plateaux of eastern France and climbs through the Jura before descending to Lake Geneva and Lausanne.',
    'via-francigena-4-lausanne-vercelli': 'Lake Geneva and the Rhône valley lead to the Great St Bernard Pass, followed by the long descent through Aosta and Ivrea to the Piedmont plain.',
    'via-francigena-5-vercelli-lucca': 'Rice fields and the Po crossing precede Pavia and Fidenza; the Cisa Pass then carries the pilgrimage over the Apennines towards Lucca.',
    'via-francigena-6-lucca-rome': 'Lucca, San Gimignano and Siena lead through the Tuscan hills, followed by volcanic lakes and the old northern approaches to Rome.',
    'via-francigena-7-rome-benevento': 'South of Rome, the route crosses Lazio and the Apennine approaches of Campania, linking ancient roads, abbey country and inland towns on the way to Benevento.',
    'via-francigena-8-benevento-bari': 'From Benevento, recognised alternatives cross the southern Apennines and Gargano country or follow lower inland and coastal lines towards Bari.',
    'via-francigena-9-bari-leuca': 'The final Puglian journey passes Romanesque towns, olive country and the Adriatic shore before reaching Santa Maria di Leuca at the heel of Italy.',
    'via-de-la-plata-2-zafra-caceres': 'Zafra and the dehesas of Extremadura lead to Roman Mérida, after which old tracks continue north across open country to Cáceres.',
    'via-de-la-plata-3-caceres-salamanca': 'Beyond Cáceres, the route passes the reservoirs and granite country near Plasencia, crosses the Tagus system and approaches Salamanca across the Castilian plateau.',
    'via-de-la-plata-4-salamanca-granja-de-moreruela': 'Salamanca and Zamora anchor a largely level northern section that ends at Granja de Moreruela, where the Camino Sanabrés turns west.',
    'camino-mozarabe-1-almeria-granada': 'From Almería, the path crosses the dry interior through Guadix and the Sierra Nevada foothills before reaching Granada beneath the Alhambra.',
    'camino-mozarabe-2-granada-malaga-jaen-cordoba': 'Separate approaches from Granada, Málaga and Jaén cross olive-growing country and converge before the shared route enters Córdoba.',
    'camino-mozarabe-3-cordoba-merida': 'The trail leaves Córdoba for the Sierra Morena and the quieter landscapes of northern Andalucía and Extremadura, with a mapped branch through Trujillo before Mérida.',
    'appalachian-trail-1-springer-davenport': 'Springer Mountain begins the northbound trail; Blood Mountain, Fontana Dam and the crest of the Great Smoky Mountains then lead towards Davenport Gap.',
    'appalachian-trail-2-davenport-damascus': 'Hot Springs, the Roan Highlands and long wooded ridges carry the trail from the Smokies towards the celebrated trail town of Damascus.',
    'appalachian-trail-4-daleville-harpers-ferry': 'The Blue Ridge leads to Rockfish Gap and Shenandoah, where the trail follows Skyline Drive country before descending towards Harpers Ferry.',
    'appalachian-trail-5-harpers-ferry-delaware-water-gap': 'This lower, more settled stretch crosses Maryland and Pennsylvania by way of South Mountain, the Cumberland Valley and the long ridges above the Susquehanna.',
    'appalachian-trail-6-delaware-water-gap-north-adams': 'New Jersey wetlands and ridges give way to the Hudson crossing, Connecticut hills and the Berkshires before North Adams.',
    'appalachian-trail-8-gorham-katahdin': 'Western Maine’s lakes and rugged ranges precede the Hundred-Mile Wilderness and the final ascent of Katahdin in Baxter State Park.',
    'pacific-crest-trail-1-campo-cajon': 'From the Mexican border, the trail crosses the Laguna Mountains and dry Southern California ranges through Warner Springs and Big Bear towards Cajon Pass.',
    'pacific-crest-trail-2-cajon-walker': 'The San Gabriel and Tehachapi ranges provide repeated climbs before the path skirts the Mojave and reaches Walker Pass at the southern Sierra.',
    'pacific-crest-trail-3-walker-tuolumne': 'Kennedy Meadows marks the entrance to the high Sierra, followed by Forester Pass, the John Muir Trail country and Yosemite’s Tuolumne Meadows.',
    'pacific-crest-trail-4-tuolumne-donner': 'North of Tuolumne, the route crosses volcanic and granite ridges through Sonora Pass and the Tahoe region before Donner Summit.',
    'pacific-crest-trail-5-donner-burney': 'The northern Sierra becomes lower and more forested through Sierra City and Belden, then the path enters volcanic country near Lassen and Burney Falls.',
    'pacific-crest-trail-6-burney-ashland': 'Castle Crags, the Trinity Alps approaches and the Klamath Mountains create a rugged northern California passage before the Oregon border and Ashland.',
    'pacific-crest-trail-7-ashland-willamette': 'Southern Oregon’s forested volcanic spine passes Fish Lake, Crater Lake country and Mount Thielsen on the way to Willamette Pass.',
    'pacific-crest-trail-8-willamette-cascade-locks': 'The Three Sisters, Mount Jefferson and Mount Hood dominate this Cascade section before the trail drops to the Columbia River at Cascade Locks.',
    'pacific-crest-trail-9-cascade-locks-snoqualmie': 'Washington begins with Mount Adams and the exposed ridges of Goat Rocks, followed by White and Chinook passes on the approach to Snoqualmie.',
    'pacific-crest-trail-10-snoqualmie-canada-border': 'Stevens Pass, Glacier Peak Wilderness and the remote North Cascades precede the final border approach through Harts Pass to Monument 78.',
    'transcaucasian-dilijan': 'Forest paths and village tracks cross Dilijan National Park between the Gosh and Hovk areas, revealing a greener face of the Armenian highlands.',
    'transcaucasian-gegham-mountains': 'The route crosses Armenia’s volcanic Gegham range near Mount Azhdahak, linking the Selim Caravanserai country with the shores of Lake Sevan.',
    'transcaucasian-vayots-dzor': 'Dry canyons, high pasture and historic village paths carry the trail from the Yeghegnadzor area across Vayots Dzor towards Sisian.',
    'transcaucasian-upper-svaneti': 'High Caucasus valleys connect Kvemo Marghi, Mestia and Ushguli beneath Svaneti’s towers and major mountain walls.',
    'transcaucasian-imereti-racha': 'This Georgian section crosses the forested ridge between Imereti and Racha, linking the Sachkhere road approaches with Oni.',
    'transcaucasian-samtskhe-javakheti': 'Borjomi’s wooded mountain country gives way to the open volcanic plateau and Lake Tabatskuri before the route reaches Gandzani.',
    'transcaucasian-siyazan': 'From the sacred mountain of Besh Barmag, the path enters the dry foothills above Siyazan and continues towards the Afurja valley.',
    'transcaucasian-guba': 'Afurja, Khinalig and Laza are linked by steep valleys and high grazing country in Azerbaijan’s Greater Caucasus.',
    'transcaucasian-gabala-oghuz': 'Mountain paths cross the highlands between Laza, Gabala and Oghuz, with forested valleys below the main Caucasus ridge.',
    'transcaucasian-sheki': 'The trail approaches the historic city of Sheki through foothill forest and rural valleys between Gashgachay and Dashagil.',
    'transcaucasian-gakh': 'Ilisu is the focal point of this section, which crosses forested slopes and mountain valleys between Gashgachay and Mamrukh.',
    'transcaucasian-zagatala': 'The route links Mamrukh and Gabizdara through the Zaqatala foothills, a landscape of forest, villages and steep Caucasus valleys.',
    'continental-divide-trail-5-leadville-rabbit-ears-pass': 'From Leadville, the route crosses the high Mosquito and Tenmile country, passes the Colorado River headwaters and continues towards Rabbit Ears Pass.',
    'continental-divide-trail-10-helena-canada-border': 'The final Montana section crosses the Scapegoat and Bob Marshall wilderness complex before entering Glacier National Park and reaching Canada.',
    'via-alpina-red-trail-7-sainte-foy-tarentaise-ceillac': 'The route crosses the French Alps through the Tarentaise, Vanoise approaches and Queyras, linking high passes and valley villages between Sainte-Foy and Ceillac.',
    'wales-coast-path-2-caernarfon-aberystwyth': 'The path follows the Menai shore, circles the Llŷn Peninsula and continues around Cardigan Bay through Porthmadog and Barmouth to Aberystwyth.',
    'wales-coast-path-4-tenby-chepstow': 'South Pembrokeshire gives way to Carmarthen Bay, Gower, the Glamorgan coast and the Severn estuary before Chepstow.',
    'pacific-northwest-trail-5-deception-pass-cape-alava': 'After Deception Pass, the route crosses Whidbey and the Olympic Peninsula before finishing among rainforest and Pacific beaches at Cape Alava.',
    'heysen-trail-1-cape-jervis-kuitpo-forest': 'The opening section follows the Fleurieu Peninsula’s cliffs and beaches from Cape Jervis, then turns inland through farming country towards Kuitpo Forest.',
    'heysen-trail-2-kuitpo-forest-tanunda': 'Wooded Mount Lofty ridges, Adelaide’s eastern hills and the vineyards of the Barossa carry the trail towards Tanunda.',
    'heysen-trail-6-wirrabara-forest-dutchmans-stern': 'Beyond Wirrabara, the trail enters the southern Flinders Ranges, crossing dry ridges and pastoral country towards Dutchmans Stern.',
    'heysen-trail-7-dutchmans-stern-mernmerna-creek': 'The route moves deeper into the Flinders through rugged ranges, gorges and historic station country between Dutchmans Stern and Mernmerna Creek.',
    'heysen-trail-8-mernmerna-creek-parachilna-gorge': 'The final stages pass the folded ridges and red-rock gorges of the central Flinders before ending at Parachilna Gorge.',
    'pennine-way-1-edale-middleton': 'Kinder Scout begins the northward journey, followed by the South Pennines, Malham’s limestone country and the climb towards Cross Fell and Teesdale.',
    'pennine-way-2-middleton-kirk-yetholm': 'High Force and the upper Tees lead to Hadrian’s Wall, the Cheviots and the final border descent into Kirk Yetholm.',
    'colorado-trail-1-waterton-canyon-twin-lakes': 'The route leaves Denver through Waterton Canyon, crosses the Front Range and South Park, then approaches the Sawatch Mountains at Twin Lakes.',
    'colorado-trail-3-monarch-pass-durango': 'West of Monarch Pass, the trail crosses the Cochetopa Hills and the high San Juan country before its long descent towards Durango.',
    'great-divide-trail-1-sections-a-b': 'Waterton Lakes and the Castle–Crown country lead north through the southern Canadian Rockies towards the Kananaskis valleys.',
    'great-divide-trail-2-sections-c-d': 'Kananaskis gives way to the national-park corridor around Banff, Kootenay and Yoho before the route reaches the North Saskatchewan.',
    'great-divide-trail-3-sections-e-f': 'The route continues through the Rockies north of the Saskatchewan crossing, entering Jasper’s vast valleys and mountain passes.',
    'great-divide-trail-4-sections-g': 'Beyond Jasper, the trail becomes increasingly remote through Mount Robson country and the northern Rockies towards Kakwa Lake.',
    'bruce-trail-1-niagara-toronto': 'The trail begins beside the Niagara River, follows the escarpment past Hamilton and Burlington, and reaches the rural edge of the Toronto region near Caledon.',
    'bruce-trail-2-caledon-beaver-valley': 'Caledon’s rolling escarpment leads through the Blue Mountains and wooded cliff country towards the orchards and slopes of Beaver Valley.',
    'bruce-trail-3-sydenham-peninsula': 'From the Sydenham section near Owen Sound, the path follows Georgian Bay’s limestone cliffs and clear-water shore to Tobermory.',
    'nordkalottleden-1-buletjavri-rostahytta': 'The northern section crosses open tundra and border country between Buletjávri and Rostahytta, with long distances between road access points.',
    'nordkalottleden-2-daertahytta-sitashytta': 'Remote huts, broad valleys and exposed passes define the central crossing between Dærtahytta and Sitashytta.',
    'nordkalottleden-3-pauro-sulitjelma-kvikkjokk': 'From Pauro, the route enters lake and mountain country around Sulitjelma before its branches reach Kvikkjokk and the Swedish trail network.',
    'alpe-adria-trail-1-grossglockner-noreia': 'The route begins beneath the Grossglockner and Pasterze, descends through the Hohe Tauern valleys and continues across Carinthia towards Noreia.',
    'alpe-adria-trail-2-noreia-bovec': 'Carinthian lakes and the border mountains lead into Slovenia’s Julian Alps and the turquoise Soča valley at Bovec.',
    'alpe-adria-trail-3-bovec-muggia': 'From Bovec, the path follows the Soča through wine country and the Karst before reaching the Adriatic shore near Muggia.',
    'trans-bhutan-trail-1-haa-yotong-la': 'Haa, Thimphu, Punakha and Trongsa lie along the western half, connected by forest paths, suspension bridges and a succession of high passes.',
    'long-trail-1-massachusetts-us-4': 'The southern Long Trail shares the Appalachian Trail across Stratton, Bromley and Killington before reaching US 4 at Sherburne Pass.',
    'long-trail-2-us-4-canada': 'North of US 4, the route becomes rougher and quieter across Camel’s Hump, Mount Mansfield and the northern Green Mountains towards Canada.',
    'jordan-trail-1-um-qais-dana': 'From Um Qais, the trail crosses Ajloun’s wooded hills, village country and the Dead Sea escarpment before reaching the vast Dana landscape.',
    'jordan-trail-dana-petra-wadi-rum': 'Dana, Feynan and the back route into Petra precede the desert stages through Al-Humeima towards Wadi Rum’s sandstone mountains.',
    'jordan-trail-3-wadi-rum-aqaba': 'The final section leaves Wadi Rum for a remote desert crossing, then descends through rugged mountains to the Red Sea at Aqaba.',
    'pekoe-trail-1-hantana-udaweriya': 'The western half leaves the hills above Kandy, crosses working tea estates and reaches the high plateaux and valleys around Udaweriya.',
    'pekoe-trail-2-udaweriya-pedro-estate': 'Tea-country paths continue through Haputale and the higher estates around Nuwara Eliya before the finish at Pedro Estate.',
    'sentiero-italia-1-sardinia': 'The Sardinian stages cross granite uplands, pastoral interiors and the rugged Gennargentu landscapes between the island’s northern and south-eastern trailheads.',
    'sentiero-italia-3-calabria': 'From Reggio Calabria, the route crosses Aspromonte, Sila and Pollino, following the mountain backbone north towards Morano Calabro.',
    'sentiero-italia-4-basilicata': 'The Basilicata section traverses Pollino and the Lucanian Apennines, linking remote ridges and inland villages between Morano Calabro and Fortino.',
    'sentiero-italia-5-campania': 'Campania’s stages cross the Cilento interior and southern Apennines, connecting mountain villages on the journey from Fortino towards Termini.',
    'sentiero-italia-6-apulia-molise': 'The trail leaves Grottaglie, crosses the Murgia and inland Apulia, then enters the rolling mountain country of Molise towards San Marco La Catola.',
    'sentiero-italia-7-molise-abruzzo': 'From San Marco La Catola, the route climbs through Molise and the Abruzzo Apennines towards the high plateau and villages around Rivisondoli.',
    'sentiero-italia-8-abruzzo-lazio': 'This section crosses the protected mountain country around Pescasseroli, linking Abruzzo’s high valleys with the Lazio borderlands.',
    'sentiero-italia-9-lazio-abruzzo': 'The route moves through the central Apennines between Alvito, the Laga Mountains and Accumoli, crossing several major protected landscapes.',
    'sentiero-italia-10-umbria-marche': 'The path follows the wooded Apennine watershed through Umbria and the Marche between San Martino and Bocca Trabaria.',
    'sentiero-italia-11-tuscany-emilia': 'Bocca Trabaria begins a long northern Apennine crossing through Tuscany and Emilia towards Passo dei Due Santi.',
    'sentiero-italia-12-liguria-piedmont': 'The Ligurian section follows the mountain divide above the sea, then turns inland through the western Apennines towards Piedmont.',
    'sentiero-italia-13-aosta-piedmont': 'High Alpine paths link Rifugio Savoia with the valleys and passes of Aosta and northern Piedmont on the way to Alpe Garte.',
    'sentiero-italia-15-piedmont-lombardy': 'From Susa, the trail crosses Piedmont’s Alpine valleys and high passes before reaching Carcoforo near the Lombardy approaches.',
    'sentiero-italia-16-lombardy-west': 'Monte Rosa country and the lakes and valleys of western Lombardy shape the route between Rifugio Pastore and Cannobio.',
    'sentiero-italia-17-lombardy-east': 'The eastern Lombardy stages connect lake country with the Bergamasque Alps and their high rifugi before Brunone.',
    'sentiero-italia-18-trentino': 'From Filorera, the route crosses the high valleys and passes of Trentino towards Rifugio Bozzi and the Tonale region.',
    'sentiero-italia-19-trentino-veneto': 'The trail continues through Trentino’s eastern ranges and the Dolomites, linking Rifugio Bozzi with Arabba.',
    'sentiero-italia-20-veneto-friuli': 'Marmolada and the eastern Dolomites give way to the Carnic Alps as the route approaches Friuli and Rifugio Calvi.',
    'sentiero-italia-21-friuli-julian': 'The final north-eastern stages cross the Carnic and Julian border ranges before reaching San Bartolomeo.',
    'israel-national-trail-1-hermon-tel-aviv': 'The northern section descends from Mount Hermon through Galilee, the Carmel region and Mediterranean landscapes towards Tel Aviv.',
    'israel-national-trail-2-tel-aviv-arad': 'From Tel Aviv, the trail crosses central Israel and the Jerusalem hills before reaching the edge of the Negev at Arad.',
    'israel-national-trail-3-arad-mitzpe-ramon': 'This desert section passes major wadis and the rim of Makhtesh Ramon before reaching Mitzpe Ramon.',
    'israel-national-trail-4-mitzpe-ramon-eilat': 'The final Negev journey crosses remote desert ridges, craters and canyons before descending to Eilat on the Gulf of Aqaba.',
    'via-adriatica-1-kamenjak-oltari': 'The northern section begins in Istria, crosses Učka and follows the first great Velebit ridges towards Oltari.',
    'via-adriatica-2-oltari-knin': 'Velebit’s limestone peaks, Paklenica and the inland ranges above northern Dalmatia lead south towards Knin.',
    'tokai-nature-trail-1-minoo-nabari': 'From Minoo, the trail crosses the wooded hills and historic temple country around Osaka, Kyoto and Nara towards Nabari.',
    'tokai-nature-trail-2-nabari-kameyama': 'The route continues through the forested uplands and old travel corridors of Mie between Nabari and Kameyama.',
    'tokai-nature-trail-3-kameyama-ibigawa': 'From Kameyama, hill paths and settled valleys cross the Suzuka and western Gifu country towards Ibigawa.',
    'tokai-nature-trail-4-ibigawa-shitara': 'This central section crosses the forested interior of Gifu and Aichi through river valleys and quiet mountain settlements.',
    'tokai-nature-trail-5-shitara-shizuoka': 'The trail passes through the mountain country of eastern Aichi and western Shizuoka on its approach to the Mount Fuji region.',
    'tokai-nature-trail-6-shizuoka-mount-takao': 'Mount Fuji landscapes, lakes and wooded hills accompany the final eastern journey through Yamanashi and Kanagawa to Mount Takao.',
    'st-paul-trail-1-antalya-sutculer': 'The southern approaches begin near Perge and Aspendos, then climb from Mediterranean foothills into forested Taurus country around Sütçüler.',
    'st-paul-trail-2-sutculer-yalvac': 'Beyond Sütçüler, mountain paths cross the Taurus interior towards Lake Eğirdir and ancient Antioch in Pisidia at Yalvaç.',
    'carian-trail-1-bozburun-datca': 'Old paths circle the rugged Bozburun and Datça peninsulas through pine forest, fishing villages and long Aegean headlands.',
    'carian-trail-2-dalyan-gokova': 'The route follows the coast and hills between Dalyan and the Gulf of Gökova, passing wetlands, ancient sites and pine-backed bays.',
    'carian-trail-3-inner-caria-mugla': 'This inland strand explores the hills, villages and archaeological landscapes of historic Caria around Muğla.',
    'national-blue-trail-1-irottko-nagyvazsony': 'From Írott-kő the blue route crosses the Kőszeg and Bakony uplands, passing old hill towns and extensive forest before Nagyvázsony.',
    'national-blue-trail-2-nagyvazsony-budapest': 'The route continues through the Bakony and Balaton-felvidék, then approaches Budapest through the wooded Buda Hills.',
    'national-blue-trail-3-budapest-szarvasko': 'Leaving Budapest, this section crosses the Danube country and the Börzsöny, Cserhát and Mátra ranges on the way to Szarvaskő.',
    'national-blue-trail-4-szarvasko-hollohaza': 'The final eastern section traverses the Bükk, Aggtelek karst and Zemplén hills before reaching Hollóháza near the Slovak border.',
    'snp-trail-1-devin-trencin': 'Devín Castle and the Danube mark the western start before the trail follows the Little and White Carpathians towards Trenčín.',
    'snp-trail-2-trencin-telgart': 'From Trenčín the route crosses a succession of central Slovak ranges and historic upland settlements to Telgárt beneath the Low Tatras.',
    'snp-trail-3-telgart-dukla': 'The eastern journey follows long forested ridges through Slovenský raj approaches and the eastern Carpathians to the Dukla Pass memorial landscape.',
    'kom-emine-1-kom-zlatitsa': 'Mount Kom begins the long Balkan crest, with open western ridges and deep forest leading towards the Zlatitsa basin.',
    'kom-emine-2-zlatitsa-vratnik': 'The central traverse climbs the highest and most sustained part of the range, passing major summits and remote mountain shelters before Vratnik.',
    'kom-emine-3-vratnik-cape-emine': 'The eastern Balkan gradually lowers through forest and pastoral country before the route reaches the Black Sea cliffs at Cape Emine.',
    'haervejen-1-padborg-jelling': 'From Padborg the route follows old Jutland lanes north through heath, forest and glacial landscapes towards the royal monuments at Jelling.',
    'haervejen-2-jelling-viborg': 'Quiet tracks and farm country lead north from Jelling to Viborg, one of the historic gathering points on the old road.',
    'haervejen-3-viborg-aars': 'North of Viborg, lakes, woodland and broad open agricultural country accompany the route towards Aars.',
    'haervejen-4-northern-branches': 'The northern network divides beyond Aars, with signed walking branches continuing through Vendsyssel towards both Hirtshals and Frederikshavn.',
    'baltic-forest-trail-1-lazdijai-kaunas': 'The Baltic journey begins among southern Lithuania’s forests and lakes, follows the Nemunas country and reaches Kaunas at the confluence.',
    'baltic-forest-trail-2-kaunas-gaulenai': 'Beyond Kaunas, river valleys and rolling central Lithuanian countryside lead north-west through small towns towards Gaulėnai.',
    'baltic-forest-trail-3-pavandene-kalvene': 'Žemaitija’s lake districts, forest and historic villages carry the route from Pavandenė across western Lithuania and into Latvia near Kalvene.',
    'baltic-forest-trail-4-kalvene-riga': 'Western Latvia brings manor towns, the Abava valley and forests around Tukums before the trail reaches the Gulf of Rīga and the capital.',
    'baltic-forest-trail-5-riga-gaujiena': 'From old Rīga the route moves through the Gauja landscapes, passing Sigulda, Līgatne, Cēsis and Valmiera on its way to Gaujiena.',
    'baltic-forest-trail-6-gaujiena-varnja': 'The trail crosses into Estonia, climbs the Haanja uplands and continues through Setomaa and lake country to Varnja beside Lake Peipus.',
    'baltic-forest-trail-7-varnja-mahu': 'Lake Peipus shores, Alutaguse forests and Estonia’s north-eastern landscapes lead from Varnja to the Baltic coast at Mahu.',
    'baltic-forest-trail-8-mahu-tallinn': 'The final stages follow the north Estonian coast through Lahemaa’s forests and peninsulas before entering Tallinn from the east.',
}

# The 2026-12-20 route programme deliberately gives each new page the same
# route-first editorial treatment as the established catalogue: landscape,
# history and practical character lead, while packaging details stay secondary.
FAMILY_LINKS['skaneleden'] = 'https://www.skaneleden.se/'

ROUTE_WAYPOINTS.update({
    'cateran-trail': ('Blairgowrie', 'Kirkmichael', 'Spittal of Glenshee', 'Alyth'),
    'great-trossachs-path': ('Callander', 'Brig o’ Turk', 'Loch Katrine', 'Stronachlachar', 'Inversnaid'),
    'moray-coast-trail': ('Forres', 'Burghead', 'Lossiemouth', 'Buckie', 'Cullen'),
    'dava-way': ('Grantown-on-Spey', 'Dava Moor', 'Dunphail', 'Forres'),
    'forth-clyde-union-canal-towpath': ('Bowling', 'Glasgow', 'Falkirk Wheel', 'Linlithgow', 'Edinburgh'),
    'grand-canal-way': ('Lucan Bridge', 'Sallins', 'Tullamore', 'Shannon Harbour'),
    'east-munster-way': ('Carrick-on-Suir', 'Clonmel', 'Newcastle', 'Clogheen'),
    'sli-gaeltacht-mhuscrai': ('Kealkill', 'Gougane Barra', 'Béal Átha an Ghaorthaidh', 'Millstreet'),
    'miners-way-historical-trail': ('Arigna', 'Keadue', 'Boyle', 'Castlebaldwin', 'Drumkeeran'),
    'lough-derg-way': ('Limerick', 'Clonlara', 'Killaloe', 'Dromineer'),
    'corfu-trail': ('Kavos', 'Lefkimmi', 'Pelekas', 'Mount Pantokrator', 'Agios Spyridon'),
})

ROUTE_CONTEXTS.update({
    'cateran-trail': 'The Cateran Trail circles the glens and uplands of eastern Perthshire and Angus, following old drove roads between Blairgowrie, Kirkmichael, Spittal of Glenshee and Alyth through a landscape long associated with cattle raiders and Highland trade.',
    'great-trossachs-path': 'The Great Trossachs Path crosses the wooded heart of Loch Lomond and The Trossachs National Park, travelling from Callander past Loch Venachar and Loch Katrine to the remote eastern shore of Loch Lomond at Inversnaid.',
    'moray-coast-trail': 'The Moray Coast Trail follows a varied North Sea shore of dunes, forest, fishing harbours and sandstone cliffs between Forres and Cullen, with long views across the firth and a strong chance of seeing seals or dolphins.',
    'dava-way': 'The Dava Way uses the former Highland Railway line between Grantown-on-Spey and Forres, climbing gently through pine country to the open moors around Dava before descending beside rivers and farmland towards the Moray plain.',
    'forth-clyde-union-canal-towpath': 'This coast-to-capital towpath journey follows the Forth & Clyde and Union canals from the Clyde at Bowling through Glasgow and Falkirk to Edinburgh, linking industrial heritage, aqueducts, locks and the remarkable Falkirk Wheel.',
    'grand-canal-way': 'The Grand Canal Way follows Ireland’s historic waterway west from the Dublin fringe to Shannon Harbour, passing locks, peatland, farmland and canal-side towns on a level green corridor built for eighteenth-century trade.',
    'east-munster-way': 'The East Munster Way links the Suir valley with the foothills of the Comeraghs and Knockmealdowns, moving from Carrick-on-Suir through wooded and pastoral country around Clonmel to Clogheen.',
    'sli-gaeltacht-mhuscrai': 'Slí Gaeltacht Mhúscraí crosses the Irish-speaking uplands of west Cork, joining Kealkill, Gougane Barra, Béal Átha an Ghaorthaidh and Millstreet by forest roads, old tracks and quiet mountain country.',
    'miners-way-historical-trail': 'The Miners’ Way and Historical Trail forms a broad linked network through the Arigna coalfield and the lake-and-drumlin country of counties Roscommon, Leitrim and Sligo, connecting mining heritage with ancient monuments and rural settlements.',
    'lough-derg-way': 'The Lough Derg Way follows the Shannon from Limerick towards Killaloe, then continues along the lake’s eastern side to Dromineer through riverside paths, farmland, woodland and low hills.',
    'skaneleden': 'Skåneleden is a seven-route walking network across Sweden’s southernmost county, ranging from the rocky Kullaberg and Öresund coast to beech forest, inland lakes, the rolling farmland of Österlen and the long beaches of the south coast.',
    'corfu-trail': 'The Corfu Trail makes a south-to-north journey through the island beyond its resorts, linking olive groves, old villages, lagoons, beaches and limestone uplands before crossing Mount Pantokrator country to Agios Spyridon.',
})

ROUTE_DETAILS.update({
    'cateran-trail': 'Glenisla and Glenshee provide the wildest passages, while ruined shielings, stone bridges and the return through Strathardle reveal how closely the circuit follows historic movement through the glens.',
    'great-trossachs-path': 'The route connects Callander’s Highland Boundary setting with the Great Trossachs Forest restoration landscape, the steamship waters of Loch Katrine and Rob Roy country around Inversnaid.',
    'moray-coast-trail': 'Findhorn Bay, Burghead’s promontory, Lossiemouth’s beaches and the fishing settlements around Buckie create a succession of estuary, dune and cliff landscapes rather than one unchanging shoreline.',
    'dava-way': 'Railway cuttings, surviving station buildings and the great Divie Viaduct punctuate the route; its exposed central moor feels markedly more remote than the settled valleys at either end.',
    'forth-clyde-union-canal-towpath': 'The contrast between urban Glasgow, the engineering complex at Falkirk and the quiet high-level Union Canal gives the route an unusually clear journey through two centuries of Scottish transport history.',
    'grand-canal-way': 'Locks and lifting bridges keep the canal’s engineering visible, while the transition from suburban Kildare through the Bog of Allen to the Shannon gives the westward walk a steadily more rural character.',
    'east-munster-way': 'The River Suir, wooded slopes above Clonmel and the approaches to the Knockmealdowns provide the principal changes of scene, with small villages giving the route a distinctly local rhythm.',
    'sli-gaeltacht-mhuscrai': 'Gougane Barra and its forested valley form the landscape centrepiece, while Irish place-names and Gaeltacht communities give the route a cultural identity as strong as its mountain setting.',
    'miners-way-historical-trail': 'Arigna’s industrial story sits beside a much older landscape of passage tombs, abbeys and estate towns; the branching plan is intrinsic to the route and rewards several possible circuits.',
    'lough-derg-way': 'The early riverside miles and Ardnacrusha country lead to the twin towns of Killaloe and Ballina, after which wooded slopes and lake views dominate the northward journey.',
    'skaneleden': 'Orange waymarks unite the network, but each numbered route has its own geography. Together they connect more than a thousand kilometres of coast, ridge, wetland, forest and cultivated countryside.',
    'corfu-trail': 'Lake Korission, the west-coast cliffs, traditional villages around central Corfu and the high northern ridge create a varied island traverse whose quieter inland stages are as important as its beaches.',
})

SECTION_CONTEXTS['skaneleden'] = 'Orange-marked paths cross coastal reserves, beech woods, ridge country, lake districts and settled farmland; the precise balance changes substantially between the seven numbered routes.'
SECTION_NOTES['skaneleden'] = 'Skåneleden is a branched network rather than one continuous end-to-end line. Check current official stage information for temporary diversions, accommodation, water and seasonal access.'
SECTION_DETAILS.update({
    'skaneleden-1-kust-till-kust': 'SL1 crosses northern Skåne from the wooded lake country around Bjäre and Örkelljunga towards the province’s north-eastern forests, alternating quiet inland paths with open cultural landscapes.',
    'skaneleden-2-nord-till-syd': 'SL2 makes a long north–south crossing through central Skåne, linking deep forest and lakes in the north with beech woods, estates and the gentler country approaching the south coast.',
    'skaneleden-3-as-till-as': 'SL3 joins the wooded Söderåsen and Ås-to-Ås landscapes, with ravines, high beech forest and long ridge walking giving this compact route a distinctly upland feel.',
    'skaneleden-4-osterlen': 'SL4 explores Österlen’s rolling farmland, orchards, fishing villages and Baltic shore, reaching sandy beaches and the unusual heath and hill country of south-eastern Skåne.',
    'skaneleden-5-oresund': 'SL5 follows western Skåne beside the Öresund, combining Malmö and Helsingborg approaches with beaches, coastal grassland and the dramatic rocky peninsula of Kullaberg.',
    'skaneleden-6-vattenriket': 'SL6 is shaped by Kristianstad Vattenrike, where wetlands, lakes, rivers and broad sandy shores support rich birdlife before the trail reaches forested inland sections.',
    'skaneleden-7-sydkust': 'SL7 keeps close to Skåne’s southern Baltic shore, linking fishing towns, open farmland, dunes and long beaches on a relatively gentle coastal journey.',
})

# The original North American IAT and the two Great Lakes trails use the same
# route-first editorial structure as the established long-distance sets.
ROUTE_CONTEXTS.update({
    'north-country-trail': 'The North Country National Scenic Trail makes an immense journey from the Missouri River country of North Dakota through Minnesota, Wisconsin and both Michigan peninsulas, then across Ohio, Pennsylvania and New York to Vermont. Forest, prairie, lake shore, working landscapes and small towns recur in very different proportions across the eight states.',
    'superior-hiking-trail': 'The Superior Hiking Trail follows the high ground above Lake Superior’s North Shore. Its footpath crosses a succession of rocky ridges, boreal forest, river gorges and waterfalls between the Duluth area and the Canadian-border country, repeatedly returning to wide views over the lake.',
    'international-appalachian-trail': 'The original connected International Appalachian Trail continues the Appalachian mountain story north from Katahdin Woods and Waters. It crosses rural northern Maine and New Brunswick before climbing into Québec’s Matane and Gaspésie mountains, then turns east beside the Gulf of St Lawrence to the cliffs of Cap Gaspé.',
    'sunshine-coast-trail': 'The Sunshine Coast Trail makes a long hut-to-hut journey from Sarah Point to Saltery Bay above British Columbia’s Salish Sea. Coastal forest, lakes, old-growth stands and working forest give way to high viewpoints on Tin Hat Mountain and Mount Troubridge.',
    'chilkoot-trail': 'The Chilkoot Trail crosses the Coast Mountains from the tidal forest at Dyea to Bennett Lake, following the historic Tlingit trade route and Klondike stampeders’ trail through river valleys, the Golden Stairs and exposed Chilkoot Pass.',
    'jirisan-dulle-gil': 'Jirisan Dulle-gil circles the foothills of Jirisan through three provinces, five cities and counties and more than a hundred mountain villages. Traditional paths, forest roads and old passes keep the route close to community life rather than the national park’s summit ridge.',
    'camino-del-mayab': 'Camino del Mayab crosses Yucatán’s hacienda and cenote country from Dzoyaxché to the archaeological landscape of Mayapán. Old henequen railway alignments, dirt roads and village links connect Maya communities, estates, forest and groundwater landscapes.',
})

ROUTE_DETAILS.update({
    'north-country-trail': 'Lake Sakakawea, the Minnesota lake country, the Boundary Waters region, the western Lake Superior uplands and the long passages beside three Great Lakes provide the northern chapters. Farther east, canal corridors, wooded Appalachian plateaux, the Finger Lakes and Adirondack approaches lead to the Green Mountains.',
    'superior-hiking-trail': 'Jay Cooke and the Duluth-area ridges introduce the route before the path reaches Two Harbors and the increasingly rugged North Shore. Gooseberry, Split Rock, Tettegouche and the Temperance, Cascade and Judge C. R. Magney river country punctuate the long north-eastern half.',
    'international-appalachian-trail': 'The Maine section uses logging roads, rural roads and forest paths to reach the international border. New Brunswick adds the Tobique valley and Mount Carleton country; Québec brings the route’s sustained mountain terrain around Mont Logan, Mont Albert and Mont Jacques-Cartier before the final coastal passage through Forillon.',
    'sunshine-coast-trail': 'Fourteen backcountry huts support the route, while Powell River, Inland Lake, Confederation Lake, Fiddlehead Landing and the high Tin Hat and Troubridge sections create a varied progression from shore to mountain and back to the sea.',
    'chilkoot-trail': 'Canyon City, Sheep Camp, the Golden Stairs, Happy Camp and Lindeman City preserve a remarkable sequence of natural and cultural landmarks. The Canadian half becomes gentler towards Bennett but remains remote, unmarked in places and exposed to rapidly changing mountain weather.',
    'jirisan-dulle-gil': 'The numbered sections link Jucheon, Unbong, Inwol, Geumgye, Sancheong, Hadong and Gurye landscapes. Terraced fields, forested passes, river valleys and village centres reveal the inhabited foothills around Korea’s first national park.',
    'camino-del-mayab': 'Yaxnic, Tzacalá, Pebá, Yaxcopoil, San Antonio Mulix, Abalá, Yunkú, Mucuyché, Uayalceh, Lepán and Xcanchacán provide the route’s rhythm of food, accommodation, hacienda remains and cenote visits before Mayapán.',
})

SECTION_CONTEXTS.update({
    'north-country-trail': 'This section belongs to the North Country trail’s long west-to-east progression, combining purpose-built footpath with rural roads, multi-use corridors and established regional trails where the national route uses them.',
    'superior-hiking-trail': 'Blue blazes lead through North Shore forest, rocky ridges and deeply cut river valleys, with repeated climbs away from Lake Superior and broad returns to its horizon.',
    'international-appalachian-trail': 'This section follows the northern Appalachian chain through forest, working landscapes and mountain country, with trail surfaces and remoteness changing substantially between jurisdictions.',
    'jirisan-dulle-gil': 'This half of the circuit follows red-and-black waymarks through mountain villages, forest paths, farm lanes and old passes around the lower slopes of Jirisan.',
})

SECTION_NOTES.update({
    'north-country-trail': 'The route remains under development in places and uses road walks or temporary alignments. Check the North Country Trail Association’s current map and local chapter notices before travel.',
    'superior-hiking-trail': 'River crossings, storm damage, seasonal closures and campsite conditions can alter itineraries; current Superior Hiking Trail Association notices remain authoritative.',
    'international-appalachian-trail': 'Waymarking, access, services and road-walking conditions differ between Maine, New Brunswick and Québec. Check each chapter’s current guidance and protected-area rules.',
    'sunshine-coast-trail': 'Backcountry huts are shared and cannot be reserved. Check the trail society’s current conditions, wildfire notices, water information and access arrangements before setting out.',
    'chilkoot-trail': 'The international border on the trail is closed. Hikers must remain on the U.S. or Canadian side and turn around at Chilkoot Pass; permits, orientations and current official hazard guidance apply.',
    'jirisan-dulle-gil': 'Seasonal closures, storm damage and village services can change. Check current local trail-centre guidance and respect farms, residents and protected-area boundaries.',
    'camino-del-mayab': 'The line is an OSM-routed representation through the official community sequence, not an operator GPX. Waymarking, guided access, gates, services and archaeological-site access must be checked locally.',
})

SECTION_DETAILS.update({
    'north-country-trail-1-north-dakota': 'From Lake Sakakawea the route crosses open prairie, badland edges, river valleys and farm country on its long eastward passage towards the Red River and Fargo.',
    'north-country-trail-2-minnesota-west': 'Western Minnesota brings tallgrass prairie remnants, river corridors and the lake-and-forest transition, gradually leaving the open Red River country for the wooded interior near Grand Rapids.',
    'north-country-trail-3-minnesota-east': 'From the central lake country the trail enters the Chippewa and Superior national forests, reaches the Boundary Waters region and Lake Superior uplands, then turns south-west towards Jay Cooke.',
    'north-country-trail-4-wisconsin': 'The Wisconsin passage crosses the wooded north of the state through glacial lake country and established regional trails before reaching the Michigan border near Lake Superior.',
    'north-country-trail-5-upper-michigan-west': 'The western Upper Peninsula combines the Porcupine Mountains, Lake Superior shore, waterfalls, old mining country and long forest stages on the approach to Marquette.',
    'north-country-trail-6-upper-michigan-east': 'East of Marquette the route continues through Superior shore country and the forests of the central Upper Peninsula, then reaches the Straits of Mackinac.',
    'north-country-trail-7-lower-michigan': 'The Lower Peninsula section moves through northern forest, the Manistee river country and a chain of state forests and rural communities before reaching the Ohio line.',
    'north-country-trail-8-ohio-west': 'Western Ohio uses towpaths, wooded river corridors, reservoirs and rural connections, revealing a landscape shaped as much by canal history as by natural ridges.',
    'north-country-trail-9-ohio-east': 'The eastern half reaches hillier Appalachian Ohio, crossing state forests, reclaimed landscapes and the Muskingum and Ohio river country towards Pennsylvania.',
    'north-country-trail-10-pennsylvania': 'Pennsylvania’s route traverses the wooded Allegheny Plateau and the Allegheny National Forest, with river valleys and small towns separating long forested passages.',
    'north-country-trail-11-new-york-west': 'From the Pennsylvania line the trail crosses the Southern Tier and Finger Lakes region, using gorges, lake country, forest and rural paths on its way towards central New York.',
    'north-country-trail-12-new-york-east': 'The eastern New York section links canal and forest corridors with the Adirondack approaches before turning towards the state line in the Champlain valley.',
    'north-country-trail-13-vermont': 'The final Vermont passage crosses the Champlain valley and wooded Green Mountain country to the North Country Trail’s eastern connection with the Appalachian Trail.',
    'superior-hiking-trail-1-southern-terminus-two-harbors': 'The southern section begins beside the Wisconsin border, crosses Jay Cooke and the ridges above Duluth, then follows forested high ground and river valleys towards Two Harbors.',
    'superior-hiking-trail-2-two-harbors-270-overlook': 'North of Two Harbors the trail passes the celebrated waterfalls and rocky uplands of the North Shore parks, continuing through increasingly remote forest to the 270° Overlook near the Canadian border.',
    'international-appalachian-trail-1-maine': 'From Katahdin Loop Road the trail follows the East Branch of the Penobscot, logging roads, rural paths and the Aroostook countryside to the international boundary near Fort Fairfield.',
    'international-appalachian-trail-2-new-brunswick': 'The New Brunswick line follows the Tobique country through Plaster Rock, reaches Mount Carleton and continues by road, rail trail and valley routes to the Restigouche crossing at Flatlands.',
    'international-appalachian-trail-3-quebec-inland': 'From Matapédia the route climbs through the Matapédia valley, Réserve faunique de Matane and Parc national de la Gaspésie, crossing the high Chic-Chocs before reaching the north coast.',
    'international-appalachian-trail-4-quebec-coast': 'The final section follows the Haute-Gaspésie and Côte-de-Gaspé landscapes, alternating coastal settlements and high ground before entering Forillon and ending above the sea at Cap Gaspé.',
    'jirisan-dulle-gil-1-jucheon-hadongho': 'The first half moves east from Jucheon through Unbong and Inwol, then rounds the northern and eastern foothills through Geumgye, Donggang, Sucheol, Unri, Deoksan and Witae to Hadongho.',
    'jirisan-dulle-gil-2-hadongho-jucheon': 'The second half returns through Samhwasil, Daechuk, Hadong, Gurye and Sandong landscapes, including the official Hadong branch before the main circuit closes at Jucheon.',
})

# The 2026-12-21 Europe wave uses the same whole-route and section-specific
# editorial structure as the established numbered route sets above.
ROUTE_DETAILS.update({
    'baltic-coastal-hiking': 'The route changes markedly around the Curonian Spit, Cape Kolka, the Gulf of Rīga, Pärnu Bay and the Matsalu coast. Long sandy shores alternate with forest tracks, reed-fringed wetlands, ferry or bridge crossings and stretches through the three Baltic capitals’ wider coastal regions.',
    'via-czechia-north': 'Its west-to-east line joins the Ore Mountains and Elbe sandstone landscapes to the Krkonoše, Orlické and Jeseníky ranges before reaching the Beskids. Borderland villages, spa towns and protected mountain areas provide frequent cultural and natural changes along the traverse.',
    'main-sudetes-trail': 'Red waymarks link the Jizera and Karkonosze highlands with the Table Mountains, Kłodzko Basin and the lower wooded ridges towards Prudnik. Mountain resorts and spa towns punctuate a route whose western and eastern halves have distinctly different scale and atmosphere.',
    'bohusleden': 'The trail begins close to metropolitan Gothenburg but soon settles into a rhythm of pine and spruce forest, clear lakes, wetland and exposed granite. Farther north, the rocky inland landscapes of Bohuslän and increasing distance between settlements give the journey a wilder character.',
    'via-dinarica-white-trail': 'This high route connects the Julian and Croatian limestone ranges with Velebit, Dinara, Prenj, Sutjeska, Durmitor and Prokletije country. Shepherd settlements, old mountain roads and deep karst valleys lie between sustained ridge traverses, while water and services can be sparse on the exposed plateaux.',
})

SECTION_CONTEXTS.update({
    'baltic-coastal-hiking': 'This part of the E9 follows the Baltic shoreline through a local mixture of beach, dune, coastal forest, wetland and fishing settlements.',
    'via-czechia-north': 'Border paths and mountain waymarks carry this part of the northern traverse through a distinct Czech range or sandstone landscape.',
    'main-sudetes-trail': 'Red waymarks cross forested ridges, mountain settlements and the varied geology of the Sudetes on this part of the trail.',
    'bohusleden': 'Orange waymarks lead through western Sweden’s forest, lake country, wetland and granite hills on this part of the northbound route.',
    'via-dinarica-white-trail': 'This section follows the White Trail through a particular Dinaric mountain group of limestone ridges, karst valleys and upland settlements.',
})

SECTION_NOTES.update({
    'baltic-coastal-hiking': 'Tides are modest, but storms, soft sand, seasonal services and occasional mapped gaps can influence daily stages along the three-country coast.',
    'via-czechia-north': 'Mountain weather, seasonal accommodation and temporary forest diversions vary across the many protected landscapes and border ranges.',
    'main-sudetes-trail': 'The route is well established, although exposed summits, winter conditions and substantial daily climbing still require appropriate planning.',
    'bohusleden': 'Shelters and water points help with staging, but conditions and services become more widely spaced towards the remote northern sections.',
    'via-dinarica-white-trail': 'Karst water scarcity, high summer temperatures, snow and uneven waymarking make current local information important throughout the route.',
})

SECTION_DETAILS.update({
    'baltic-coastal-trail-1-nida-latvia-border': 'The journey begins among the Curonian Spit’s immense dunes and pine forest, crosses the Klaipėda channel, and continues north by Palanga’s beaches and coastal settlements towards the Latvian frontier.',
    'baltic-coastal-trail-2-latvia-border-riga': 'Latvia’s western coast leads through Liepāja and Ventspils before rounding Cape Kolka, where the open Baltic meets the Gulf of Rīga, then follows the long gulf shore towards the capital.',
    'baltic-coastal-trail-3-riga-ikla': 'From Rīga and Jūrmala, the route follows the gulf through resort towns, pine-backed beaches and the Salaca coast before reaching the Estonian border at Ikla.',
    'baltic-coastal-trail-4-ikla-parnu': 'South-west Estonia brings quiet villages, reed-fringed bays and long sandy strands, culminating in the broad beach, river mouth and historic resort centre of Pärnu.',
    'baltic-coastal-trail-5-parnu-haapsalu': 'Beyond Pärnu, low forest and wetland coast lead towards Matsalu Bay, an internationally important bird area, before the route reaches Haapsalu’s shallow bays and wooden old town.',
    'baltic-coastal-trail-6-haapsalu-tallinn': 'The final coastal stretch passes the beaches and pine woods of Nõva, the cliffs and former military landscapes around Paldiski, then approaches Tallinn through the western shore settlements.',
    'via-czechia-north-1-westernmost-decin': 'From Czechia’s westernmost point, the path crosses the wooded border hills and long Ore Mountains crest before descending through Elbe sandstone country towards Děčín.',
    'via-czechia-north-2-decin-broumov': 'Bohemian Switzerland’s rock towers and ravines lead east through the Lusatian and Jizera mountains to the Krkonoše, followed by the sandstone walls and monastic landscape around Broumov.',
    'via-czechia-north-3-broumov-krnov': 'The route crosses the Orlické Mountains and the broad uplands around Králický Sněžník, then traverses the Jeseníky before descending towards Krnov in Czech Silesia.',
    'via-czechia-north-4-krnov-easternmost': 'From Krnov, wooded Silesian and Moravian hills lead towards the Beskids, where long border ridges carry the traverse to Czechia’s easternmost point near Bukovec.',
    'main-sudetes-trail-1-swieradow-zdroj-klodzko': 'Świeradów-Zdrój and the Jizera Mountains open the trail before it crosses the Karkonosze beneath Śnieżka, continuing through spa and ridge country towards the Kłodzko Basin.',
    'main-sudetes-trail-2-klodzko-prudnik': 'East of Kłodzko, the route reaches the Table Mountains and quieter ridges of the eastern Sudetes, then gradually descends through forest and settled foothills towards Prudnik.',
    'bohusleden-1-alvsaker-uddevalla': 'Leaving Älvsåker, the southern half threads the forest-and-lake hinterland east of Gothenburg, passing nature reserves and granite hills before reaching the coastal approaches around Uddevalla.',
    'bohusleden-2-uddevalla-stromstad': 'North of Uddevalla, the trail enters increasingly rugged Bohuslän terrain of bare granite, conifer forest and remote lakes, continuing towards the border country and Strömstad.',
    'via-dinarica-white-1-postojna-velebit': 'The northern journey links Slovenia’s Alpine and karst landscapes with Croatia’s forested limestone ranges, where high plateaux and deep valleys begin the long Dinaric progression.',
    'via-dinarica-white-2-velebit-dinara': 'This section traverses the long Velebit chain above the Adriatic, passes the dramatic Paklenica canyons and continues inland towards the open limestone country around Dinara.',
    'via-dinarica-white-3-dinara-prenj': 'From the Dinara borderlands, the route enters Bosnia and Herzegovina through karst poljes, river valleys and high ridges, eventually reaching the austere limestone massifs around Prenj.',
    'via-dinarica-white-4-prenj-sutjeska': 'Prenj’s rocky uplands give way to the deep Neretva country and a succession of Bosnian mountain groups before the trail reaches the forests and peaks of Sutjeska.',
    'via-dinarica-white-5-sutjeska-prokletije': 'The southern section crosses from Sutjeska towards Montenegro’s Durmitor, Tara canyon and high limestone plateaux, finishing among the sharper ridges and glacial valleys of Prokletije.',
})

# The 2026-12-21 worldwide wave retains the fuller route-first narrative used
# by the established long-distance sets rather than describing map mechanics.
ROUTE_CONTEXTS.update({
    'south-coast-track': 'Tasmania’s South Coast Track makes a remote wilderness crossing between Melaleuca and Cockle Creek. The route moves through buttongrass plains, rainforest, coastal heath and long ocean beaches beneath the rugged ranges of Southwest National Park, with few signs of settlement between its air-accessed western end and the road at Cockle Creek.',
    'travessia-petropolis-teresopolis': 'The Travessia Petrópolis–Teresópolis crosses the high granite spine of Serra dos Órgãos National Park. From the Petrópolis side it climbs through Atlantic Forest to open campos de altitude, follows exposed ridges and rock formations around Açu and Pedra do Sino, then descends towards the Teresópolis park entrance.',
    'fish-river-canyon-trail': 'The Fish River Canyon Trail follows the river floor through one of southern Africa’s great arid landscapes, from the descent west of Hobas to Ai-Ais. Canyon walls, boulder fields, river bends and hot-spring country define a journey with no ordinary resupply and very limited possibilities for leaving the gorge.',
    'benton-mackaye-trail': 'The Benton MacKaye Trail follows a quieter line through the southern Appalachians from Springer Mountain to Big Creek. High forest ridges, the Cohutta and Big Frog wildernesses, the Ocoee and Hiwassee rivers, Tellico country, Fontana Lake and Great Smoky Mountains National Park give the route a sustained backcountry character.',
    'mountains-to-sea-trail': 'North Carolina’s Mountains-to-Sea Trail links Kuwohi in the Great Smoky Mountains with Jockey’s Ridge on the Outer Banks. Its current hiking route crosses the Blue Ridge, Piedmont river and reservoir country, the agricultural coastal plain, longleaf-pine landscapes, Croatan forest and barrier islands in a single west-to-east journey.',
})

ROUTE_DETAILS.update({
    'south-coast-track': 'New River Lagoon, Prion Beach, the Ironbound Range and South Cape Range provide the principal changes of scene. Unbridged creeks and rivers, deep mud, rapidly changing weather and the boat crossing at New River make the low elevations no indication of an easy walk.',
    'travessia-petropolis-teresopolis': 'Castelos do Açu, Morro do Marco, Vale da Luva, Pedra do Sino and the steep descent through montane forest create a compact but demanding traverse. Cloud, rain and exposed scrambling terrain can change conditions quickly on the high ridge.',
    'fish-river-canyon-trail': 'Sulphur Springs, broad gravel reaches, narrow bends and the final approach to Ai-Ais punctuate several days of travel beside or across the Fish River. Heat, water availability and river level determine whether the trail can operate safely in a given season.',
    'benton-mackaye-trail': 'The route shares Springer Mountain country with the Appalachian Trail before turning towards Blue Ridge, the Georgia–Tennessee border and the Ocoee. North of the Tellico River it climbs through the Unicoi and Joyce Kilmer–Slickrock country, crosses Fontana Dam and makes a long passage through the Smokies.',
    'mountains-to-sea-trail': 'The Blue Ridge Parkway and its surrounding high country dominate the western chapters. Pilot Mountain, Hanging Rock, the Eno and Falls Lake lead into greenways and road links across the Piedmont; farther east, Carolina bays, game lands, the Neusiok Trail and ferry-linked Outer Banks provide a very different finish.',
})

SECTION_CONTEXTS.update({
    'benton-mackaye-trail': 'White diamond blazes mark a backcountry route of forest paths, wilderness trail and a small amount of road walking through the southern Appalachians.',
    'mountains-to-sea-trail': 'This part of the current MST combines completed footpath with necessary road links while North Carolina’s state trail continues to develop.',
})

SECTION_NOTES.update({
    'benton-mackaye-trail': 'Check current BMTA and land-manager conditions; dogs are not allowed in Great Smoky Mountains National Park.',
    'mountains-to-sea-trail': 'Check the Friends of the Mountains-to-Sea Trail’s live updates before walking.',
})

SECTION_DETAILS.update({
    'benton-mackaye-trail-1-springer-tellico-river': 'From Springer Mountain the route crosses Georgia’s Blue Ridge and the Cohutta Wilderness, enters Tennessee near Big Frog Mountain and reaches the Ocoee and Hiwassee river country before finishing beside the Tellico River.',
    'benton-mackaye-trail-2-tellico-river-big-creek': 'North of the Tellico River, high forest and bald country lead through the Unicoi Mountains to Fontana Dam. The route then traverses the remote southern and eastern Great Smoky Mountains by Lakeshore, Deep Creek, Balsam Mountain and Mount Sterling country to Big Creek.',
    'mountains-to-sea-trail-1-kuwohi-black-mountain': 'Segments 1–3 leave Kuwohi through Great Smoky Mountains National Park, cross the Balsams and follow long stretches of Blue Ridge Parkway high country past Pisgah landscapes and Asheville to Black Mountain Campground.',
    'mountains-to-sea-trail-2-black-mountain-pilot-mountain': 'Segments 4–6 cross the Black Mountains and Linville country, continue through the High Country around Boone and Stone Mountain, then descend through the Elkin Valley to Pilot Mountain State Park.',
    'mountains-to-sea-trail-3-pilot-mountain-eno-river': 'Segments 7–9 connect Pilot Mountain and Hanging Rock, then follow watershed trails, rail corridors and rural links through the northern Piedmont towards Greensboro, Hillsborough and Eno River State Park.',
    'mountains-to-sea-trail-4-eno-river-suggs-mill-pond': 'Segments 10–12 follow the Eno and Falls Lake, use the Neuse River greenway system and continue through farming country around Smithfield, Bentonville and Roseboro to Suggs Mill Pond Game Land.',
    'mountains-to-sea-trail-5-suggs-mill-pond-stella': 'Segments 13–15 cross Carolina bay and longleaf-pine landscapes through Bladen Lakes, Moores Creek and Holly Shelter before reaching Jacksonville and the Onslow Bight on the way to Stella.',
    'mountains-to-sea-trail-6-stella-jockeys-ridge': 'Segments 16–18 use the Croatan National Forest and Neusiok Trail, reach the coast at Cedar Island, then continue by ferry-linked barrier islands through Ocracoke and Hatteras to Jockey’s Ridge.',
})

GENERIC_DESTINATIONS = {'island', 'start', 'finish', 'centre', 'center'}
GENERIC_DESTINATION_PATTERN = re.compile(
    r'(?:(?:route|section|stage|part|map)-?\d+|(?:gr\d+|hrp)-(?:atlantic|mediterranean))$', re.I,
)
GENERIC_PLACE_LABEL = re.compile(
    r'(?:route|trail|map|section|stage|part|boundary|centre|center)(?:\s|$)', re.I,
)
WORD = re.compile(r"[\wÀ-ÖØ-öø-ÿĀ-ž’'-]+", re.UNICODE)

ROUTE_TITLES_WITHOUT_ARTICLE = {
    'Nordkalottleden', 'Sentiero Italia', 'Te Araroa',
}


def _boundary_reference(region):
    path = ROOT / 'regions' / region / 'boundary-source.json'
    if not path.is_file():
        return None
    reference = json.loads(path.read_text()).get('reference') or {}
    return reference.get('url')


def route_link(region, family=None):
    """Return the best maintained route-information page available."""
    return (_boundary_reference(region) or ROUTE_LINKS.get(region)
            or FAMILY_LINKS.get(family))


def _display_destination(value):
    replacements = {
        'st': 'St', 'us': 'US', 'uk': 'UK', 'nz': 'NZ', 'gr': 'GR',
        'la': 'La', 'le': 'Le', 'de': 'de', 'del': 'del', 'da': 'da',
        'di': 'di', 'du': 'du', 'van': 'van', 'von': 'von',
    }
    words = value.replace('_', '-').split('-')
    rendered = []
    for word in words:
        if word.isdigit():
            rendered.append(word)
        else:
            rendered.append(replacements.get(word.lower(), word.capitalize()))
    return ' '.join(rendered)


def _join_places(values):
    if len(values) == 1:
        return values[0]
    if len(values) == 2:
        return f'{values[0]} and {values[1]}'
    return f'{", ".join(values[:-1])}, and {values[-1]}'


@lru_cache(maxsize=None)
def _route_coordinates(region):
    metadata = profile(region)
    document = json.loads(region_path(region, route_overlay_id(metadata) + '.geojson').read_text())
    coordinates = []
    for feature in document.get('features', ()):
        geometry = feature.get('geometry') or {}
        values = geometry.get('coordinates') or ()
        if geometry.get('type') == 'LineString':
            coordinates.extend(values)
        elif geometry.get('type') == 'MultiLineString':
            for line in values:
                coordinates.extend(line)
    return tuple((float(value[0]), float(value[1])) for value in coordinates)


def _route_position(region, destination):
    lon, lat = destination[:2]
    coordinates = _route_coordinates(region)
    return min(
        range(len(coordinates)),
        key=lambda index: (coordinates[index][0] - lon) ** 2 + (coordinates[index][1] - lat) ** 2,
    )


def route_points(region, limit=5, metadata=None):
    if region in ROUTE_WAYPOINTS:
        return list(ROUTE_WAYPOINTS[region][:limit])
    metadata = metadata or profile(region)
    labels = metadata.get('destinationLabels', {})
    destinations = []
    for key, value in metadata.get('destinations', {}).items():
        label = labels.get(key) or _display_destination(key)
        if key.lower() == 'island':
            continue
        if GENERIC_PLACE_LABEL.search(label):
            continue
        generic_key = (key.lower() in GENERIC_DESTINATIONS
                       or GENERIC_DESTINATION_PATTERN.fullmatch(key))
        if generic_key and (not label or GENERIC_PLACE_LABEL.search(label)):
            continue
        destinations.append((label, value))
    destinations.sort(key=lambda item: _route_position(region, item[1]))
    destinations = [label for label, _value in destinations]
    destinations = list(dict.fromkeys(destinations))
    if len(destinations) <= limit:
        return destinations
    # Keep both ends and distribute the remaining choices across the route list.
    indexes = [round(index * (len(destinations) - 1) / (limit - 1)) for index in range(limit)]
    return [destinations[index] for index in dict.fromkeys(indexes)]


def word_count(value):
    return len(WORD.findall(value))


def _choice(key, values):
    return values[sum(map(ord, key)) % len(values)]


def public_opening(coverage):
    """Turn terse build coverage metadata into a natural route opening."""
    parts = coverage.strip().split('. ')
    first = parts[0].rstrip('.')
    first = re.sub(r',\s*(?:with|in)\s+[^.]*?10 km\b.*$', '', first, flags=re.I)
    first = re.sub(r'\bcomplete mapped\b', 'complete', first, flags=re.I)
    first = re.sub(r'\bformally mapped\b', 'established', first, flags=re.I)
    first = re.sub(r'\b(?:implemented|established|official|formal|principal)\b\s*', '', first, flags=re.I)
    first = re.sub(r'\s{2,}', ' ', first).strip()
    numbered = re.fullmatch(r'(.+?)\s+\d+/\d+\s+(.+)', first)
    if numbered:
        route, section = numbered.groups()
        route = re.sub(r'^(?:The\s+)?complete\s+', '', route, flags=re.I)
        route = re.sub(r'^The\s+', '', route, flags=re.I)
        endpoints = re.fullmatch(r'(.+?)\s*[–—]\s*(.+)', section)
        if endpoints:
            opening = f'Between {endpoints.group(1)} and {endpoints.group(2)}, the {route} crosses a distinct part of its longer journey.'
        elif section.lower().startswith('section'):
            opening = f'Here the {route} follows {section}.'
        else:
            opening = f'The {route} crosses the {section} on this part of the trail.'
    else:
        complete = re.fullmatch(r'The complete\s+(.+)', first, flags=re.I)
        if complete:
            opening = ''
        elif re.fullmatch(r'The (.+?) from (.+?) to (.+)', first, flags=re.I):
            match = re.fullmatch(r'The (.+?) from (.+?) to (.+)', first, flags=re.I)
            opening = f'The {match.group(1)} runs from {match.group(2)} to {match.group(3)}.'
        elif first.startswith('The '):
            opening = f'{first}.'
        else:
            opening = ''
    remainder = '. '.join(parts[1:]).strip()
    remainder = re.sub(r'\bThis edition covers\b', 'It covers', remainder)
    remainder = re.sub(r'\bThis edition follows\b', 'It follows', remainder)
    remainder = re.sub(r'\bThe highlighted (?:line|route)\b', 'The route shown', remainder)
    if remainder and not remainder.endswith('.'):
        remainder += '.'
    return f'{opening} {remainder}'.strip()


def section_card_opening(region, route_title, metadata=None):
    """Give a constituent card an explicitly subordinate, section-led opening."""
    metadata = metadata or profile(region)
    route_name = (route_title if route_title in ROUTE_TITLES_WITHOUT_ARTICLE
                  else f'the {route_title}')
    label = metadata['label']
    labelled = re.fullmatch(rf'{re.escape(route_title)}.*?\s+\d+/\d+\s+(.+)', label)
    if labelled:
        endpoints = re.fullmatch(r'(.+?)\s*[–—]\s*(.+)', labelled.group(1))
        if endpoints:
            return f'This section of {route_name} runs from {endpoints.group(1)} to {endpoints.group(2)}.'

    opening = public_opening(metadata['coverage'])
    opening = re.sub(r',\s*with 10 km\b.*$', '.', opening, flags=re.I)

    between = re.match(r'^Between (.+?) and (.+?), the .+? crosses a distinct part', opening)
    if between:
        return f'This section of {route_name} runs from {between.group(1)} to {between.group(2)}.'

    for prefix in (f'The {route_title}', route_title):
        if opening.startswith(prefix + ' '):
            result = f'This section of {route_name}{opening[len(prefix):]}'
            result = re.sub(
                r'^This section of Sentiero Italia CAI stages (?:runs )?from ',
                'This section of Sentiero Italia runs from ', result,
            )
            return result

    if labelled:
        return f'This section of {route_name} crosses {labelled.group(1)}.'

    points = route_points(region, limit=2, metadata=metadata)
    if len(points) == 2:
        return f'This section of {route_name} runs between {points[0]} and {points[1]}.'
    if points:
        return f'This section of {route_name} passes {points[0]}.'
    return f'This section of {route_name} continues the longer route.'


def point_sentence(region, points):
    if len(points) < 2:
        return ''
    places = _join_places(points)
    if len(points) == 2:
        return _choice(region, (
            f'{points[0]} and {points[1]} are the principal places along this part of the walk.',
            f'Places en route include {points[0]} and {points[1]}.',
            f'This stretch of trail takes in {points[0]} and {points[1]}.',
        ))
    return _choice(region, (
        f'Places along the way include {places}.',
        f'The trail passes through or close to {places}.',
        f'Among the principal places along the way are {places}.',
        f'Notable places en route include {places}.',
        f'Key points on this part of the trail include {places}.',
        f'Walkers encounter {places} along the way.',
    ))


def inferred_context(region, metadata):
    text = f'{region} {metadata["label"]}'.lower()
    if any(value in text for value in ('coast', 'coastal', 'littoral', 'fishermen')):
        return 'Sea cliffs, beaches, estuaries and harbour settlements give the walk its coastal rhythm, with frequent changes between exposed shoreline and more sheltered inland stretches.'
    if any(value in text for value in ('camino', 'via ', 'pilgrim', 'henro', 'kora', 'fatima', 'fátima')):
        return 'Pilgrimage history shapes the journey, linking religious sites and historic towns with the rural paths, old roads and landscapes between them.'
    if any(value in text for value in ('alpine', 'alps', 'mountain', 'haute', 'trek', 'tour ', 'gr20')):
        return 'Mountain valleys, sustained climbs and high passes define much of the walk, with terrain and exposure changing markedly between the lower approaches and upland stages.'
    if any(value in text for value in ('island', 'gr131', 'gr130', 'gr132')):
        return 'The route is shaped by its island setting, combining ocean views with distinctive local terrain, settlements and a strong sense of geographical separation.'
    if any(value in text for value in ('river', 'thames', 'ebro')):
        return 'The river provides the thread of the journey, leading the path through changing valley landscapes, settlements and historic crossing points.'
    if any(value in text for value in ('way', 'trail', 'path', 'track', 'gr')):
        return 'The walk develops through a succession of rural paths, tracks and settlements, with the landscape changing gradually from one stage to the next.'
    return 'The route brings together local paths, settlements and characteristic landscapes in a continuous long-distance journey.'


def route_context(region, family, metadata, *, section=False):
    if section and family in SECTION_CONTEXTS:
        return ' '.join(filter(None, (
            SECTION_CONTEXTS[family], SECTION_DETAILS.get(region), SECTION_NOTES.get(family),
        )))
    key = region if region in ROUTE_CONTEXTS else family
    overview = ROUTE_CONTEXTS.get(key) or inferred_context(region, metadata)
    detail = ROUTE_DETAILS.get(key) or ROUTE_DETAILS.get(family)
    return ' '.join(filter(None, (overview, detail, ROUTE_WARNINGS.get(region))))


def corridor_sentence(key):
    return _choice(key, (
        'Offline mapping extends 10 km beyond the trail on both sides.',
        'The map continues for 10 km on either side of the route.',
        'A 10 km topographic corridor is included on each side of the trail.',
        'Topographic coverage reaches 10 km beyond the route on both sides.',
    ))


def route_narrative(region, *, family=None, section=False, metadata=None):
    """Build route-specific public copy, keeping product detail subordinate."""
    metadata = metadata or profile(region)
    sentences = [public_opening(metadata['coverage'])]
    sentences.append(route_context(region, family, metadata, section=section))
    places = point_sentence(region, route_points(region, metadata=metadata))
    if places:
        sentences.append(places)
    parks = SECTION_NATIONAL_PARKS.get(region, ()) if section else ROUTE_NATIONAL_PARKS.get(region, ())
    parks_copy = park_sentence(parks, section=section)
    if parks_copy:
        sentences.append(parks_copy)
    sentences.append(corridor_sentence(region))
    return ' '.join(filter(None, sentences))


def route_section_card_narrative(region, *, family, route_title, metadata=None):
    """Build concise, wholly local copy for a constituent card on a route-set page."""
    metadata = metadata or profile(region)
    detail = SECTION_DETAILS.get(region)
    points = route_points(region, metadata=metadata)
    places = point_sentence(region, points) if not detail else ''
    parks = park_sentence(SECTION_NATIONAL_PARKS.get(region, ()), section=True)
    return ' '.join(filter(None, (
        section_card_opening(region, route_title, metadata), detail, places, parks,
    )))


def route_set_points(item, limit=8):
    values = []
    for region in item['members']:
        for value in route_points(region, limit=3):
            if value not in values:
                values.append(value)
    if len(values) <= limit:
        return values
    indexes = [round(index * (len(values) - 1) / (limit - 1)) for index in range(limit)]
    return [values[index] for index in dict.fromkeys(indexes)]


def route_set_opening(item):
    opening = item['description'].strip()
    before, separator, after = opening.rpartition(', presented ')
    if separator and re.search(r'\b(?:maps?|editions?|sections?)\.?$', after, flags=re.I):
        opening = before + '.'
    opening = re.sub(r'\bformally mapped\b', 'established', opening, flags=re.I)
    return re.sub(r'\bcomplete mapped\b', 'complete', opening, flags=re.I)


def route_card_summary(region):
    opening = public_opening(profile(region)['coverage'])
    if not opening:
        opening = f'Follow {profile(region)["label"]}.'
    parks = park_sentence(SECTION_NATIONAL_PARKS.get(region, ()), section=True)
    return ' '.join(filter(None, (opening, 'The map includes a 10 km route corridor.', parks)))


def route_set_narrative(item):
    """Build a broader whole-route overview for a multi-map route page."""
    count = len(item['members'])
    metadata = profile(item['members'][0])
    sentences = [route_set_opening(item), route_context(item['slug'], item['slug'], metadata)]
    places = point_sentence(item['slug'], route_set_points(item))
    if places:
        sentences.append(places)
    parks_copy = park_sentence(ROUTE_NATIONAL_PARKS.get(item['slug'], ()))
    if parks_copy:
        sentences.append(parks_copy)
    sentences.append(f'The full route is divided across {count} maps, available separately or as a complete set.')
    sentences.append(corridor_sentence(item['slug']))
    return ' '.join(sentences)

