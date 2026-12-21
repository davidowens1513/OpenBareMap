"""National parks crossed by routes featured on the National Parks page.

Route-level entries describe the whole walk.  Section-level entries are
deliberately narrower: a numbered map names only parks crossed by that map's
route line, never every park crossed by the complete route.
"""


ROUTE_NATIONAL_PARKS = {
    # Ireland and the British Isles.
    'west-highland-way': ('Loch Lomond & The Trossachs National Park',),
    'wicklow-way': ('Wicklow Mountains National Park',),
    'speyside-way': ('Cairngorms National Park',),
    'pennine-bridleway': (
        'Peak District National Park', 'Yorkshire Dales National Park',
    ),
    'rob-roy-way': ('Loch Lomond & The Trossachs National Park',),
    'cateran-trail': ('Cairngorms National Park',),
    'great-trossachs-path': ('Loch Lomond & The Trossachs National Park',),
    'dava-way': ('Cairngorms National Park',),
    'wales-coast-path': (
        'Eryri National Park', 'Pembrokeshire Coast National Park',
    ),
    'hadrians-wall-path': ('Northumberland National Park',),
    'coast-to-coast-path': (
        'Lake District National Park', 'Yorkshire Dales National Park',
        'North York Moors National Park',
    ),
    'pennine-way': (
        'Peak District National Park', 'Yorkshire Dales National Park',
        'Northumberland National Park',
    ),

    # Continental Europe and its island routes.
    'gr10-gr11-pyrenees': (
        'Pyrénées National Park', 'Ordesa y Monte Perdido National Park',
        'Aigüestortes i Estany de Sant Maurici National Park',
    ),
    'malerweg': ('Saxon Switzerland National Park',),
    'harzer-hexenstieg': ('Harz National Park',),
    'gr5': ('Vanoise National Park', 'Mercantour National Park'),
    'gr50-peneda-geres': ('Peneda-Gerês National Park',),
    'gr52-traversee-du-mercantour': ('Mercantour National Park',),
    'gr54-oisans-ecrins': ('Écrins National Park',),
    'gr70-stevenson': ('Cévennes National Park',),
    'sentiero-italia': (
        'Gennargentu National Park', 'Aspromonte National Park',
        'Sila National Park', 'Pollino National Park',
        'Appennino Lucano Val d’Agri Lagonegrese National Park',
        'Cilento, Vallo di Diano and Alburni National Park',
        'Matese National Park', 'Alta Murgia National Park',
        'Abruzzo, Lazio e Molise National Park', 'Maiella National Park',
        'Gran Sasso e Monti della Laga National Park',
        'Monti Sibillini National Park',
        'Foreste Casentinesi, Monte Falterona and Campigna National Park',
        'Tuscan-Emilian Apennines National Park',
        'Gran Paradiso National Park', 'Val Grande National Park',
        'Stelvio National Park',
    ),
    'nordkalottleden': (
        'Øvre Dividal National Park', 'Reisa National Park',
        'Abisko National Park', 'Padjelanta/Badjelánnda National Park',
    ),
    'via-alpina-red-trail': (
        'Triglav National Park', 'Stelvio National Park',
        'Vanoise National Park', 'Mercantour National Park',
    ),
    'alpe-adria-trail': (
        'Hohe Tauern National Park', 'Triglav National Park',
    ),
    'via-adriatica': (
        'Risnjak National Park', 'Northern Velebit National Park',
        'Paklenica National Park',
    ),
    'lycian-way': ('Beydağları Coastal National Park',),
    'gr131': (
        'Teide National Park', 'Garajonay National Park',
        'Caldera de Taburiente National Park',
    ),
    'camino-lebaniego-vadiniense': ('Picos de Europa National Park',),
    'skaneleden': ('Söderåsen National Park', 'Stenshuvud National Park'),
    'via-czechia-north': (
        'Bohemian Switzerland National Park', 'Krkonoše National Park',
    ),
    'main-sudetes-trail': (
        'Karkonosze National Park', 'Table Mountains National Park',
    ),
    'via-dinarica-white-trail': (
        'Triglav National Park', 'Northern Velebit National Park',
        'Paklenica National Park', 'Sutjeska National Park',
    ),

    # South America.
    'torres-del-paine-treks': ('Torres del Paine National Park',),
    'travessia-petropolis-teresopolis': ('Serra dos Órgãos National Park',),

    # North America.
    'appalachian-trail': (
        'Great Smoky Mountains National Park', 'Shenandoah National Park',
    ),
    'pacific-crest-trail': (
        'Sequoia National Park', 'Kings Canyon National Park',
        'Yosemite National Park', 'Lassen Volcanic National Park',
        'Crater Lake National Park', 'Mount Rainier National Park',
        'North Cascades National Park',
    ),
    'continental-divide-trail': (
        'Rocky Mountain National Park', 'Yellowstone National Park',
        'Glacier National Park',
    ),
    'pacific-northwest-trail': (
        'Glacier National Park', 'North Cascades National Park',
        'Olympic National Park',
    ),
    'john-muir-trail': (
        'Yosemite National Park', 'Kings Canyon National Park',
        'Sequoia National Park',
    ),
    'great-divide-trail': (
        'Waterton Lakes National Park', 'Banff National Park',
        'Kootenay National Park', 'Yoho National Park',
        'Jasper National Park',
    ),
    'north-country-trail': ('Cuyahoga Valley National Park',),
    'international-appalachian-trail': (
        'Parc national de la Gaspésie', 'Forillon National Park',
    ),
    'chilkoot-trail': (
        'Klondike Gold Rush National Historical Park',
        'Chilkoot Trail National Historic Site',
    ),
    'benton-mackaye-trail': ('Great Smoky Mountains National Park',),
    'jirisan-dulle-gil': ('Jirisan National Park',),

    # Africa.
    'otter-trail': ('Garden Route National Park',),
    'fish-river-canyon-trail': ('/Ai-/Ais-Richtersveld Transfrontier Park',),

    # Oceania.
    'bibbulmun-track': (
        'Kalamunda National Park', 'Helena National Park',
        'Monadnocks National Park', 'Greater Preston National Park',
        'Greater Beedelup National Park', 'Gloucester National Park',
        'Warren National Park', 'Shannon National Park',
        'D’Entrecasteaux National Park', 'Walpole-Nornalup National Park',
        'William Bay National Park', 'West Cape Howe National Park',
        'Torndirrup National Park',
    ),
    'australian-alps-walking-track': (
        'Baw Baw National Park', 'Alpine National Park',
        'Kosciuszko National Park', 'Namadgi National Park',
    ),
    'te-araroa': (
        'Tongariro National Park', 'Whanganui National Park',
        'Nelson Lakes National Park',
    ),
    'heysen-trail': (
        'Deep Creek National Park', 'Cleland National Park',
        'Mount Remarkable National Park',
        'Ikara-Flinders Ranges National Park',
    ),
    'great-ocean-walk': (
        'Great Otway National Park', 'Port Campbell National Park',
    ),
    'cape-to-cape-track': ('Leeuwin-Naturaliste National Park',),
    'great-north-walk': (
        'Lane Cove National Park', 'Berowra Valley National Park',
        'Ku-ring-gai Chase National Park', 'Brisbane Water National Park',
        'Watagans National Park',
    ),
    'tongariro-northern-circuit': ('Tongariro National Park',),
    'heaphy-track': ('Kahurangi National Park',),
    'routeburn-track': ('Mount Aspiring National Park', 'Fiordland National Park'),
    'milford-track': ('Fiordland National Park',),
    'kepler-track': ('Fiordland National Park',),
    'rakiura-track': ('Rakiura National Park',),
    'hump-ridge-track': ('Fiordland National Park',),
    'south-coast-track': ('Southwest National Park',),

    # Existing single-edition route cards in the Oceania park group.
    'abel-tasman-coast-track': ('Abel Tasman National Park',),
    'paparoa-track': ('Paparoa National Park',),
    'rakiura-stewart-island': ('Rakiura National Park',),
}


SECTION_NATIONAL_PARKS = {
    'torres-del-paine-w-trek': ('Torres del Paine National Park',),
    'torres-del-paine-o-circuit': ('Torres del Paine National Park',),
    'benton-mackaye-trail-2-tellico-river-big-creek': (
        'Great Smoky Mountains National Park',
    ),
    'skaneleden-3-as-till-as': ('Söderåsen National Park',),
    'skaneleden-4-osterlen': ('Stenshuvud National Park',),
    'wales-coast-path-1-chester-caernarfon': ('Eryri National Park',),
    'wales-coast-path-2-caernarfon-aberystwyth': ('Eryri National Park',),
    'wales-coast-path-3-aberystwyth-tenby': ('Pembrokeshire Coast National Park',),
    'wales-coast-path-4-tenby-chepstow': ('Pembrokeshire Coast National Park',),
    'pennine-way-1-edale-middleton': (
        'Peak District National Park', 'Yorkshire Dales National Park',
    ),
    'pennine-way-2-middleton-kirk-yetholm': ('Northumberland National Park',),

    'gr5-2-les-houches-tignes': ('Vanoise National Park',),
    'gr5-3-tignes-briancon': ('Vanoise National Park',),
    'gr5-4-briancon-saint-etienne-de-tinee': ('Mercantour National Park',),
    'gr5-5-saint-etienne-de-tinee-nice': ('Mercantour National Park',),

    'sentiero-italia-1-sardinia': ('Gennargentu National Park',),
    'sentiero-italia-3-calabria': (
        'Aspromonte National Park', 'Sila National Park', 'Pollino National Park',
    ),
    'sentiero-italia-4-basilicata': (
        'Pollino National Park',
        'Appennino Lucano Val d’Agri Lagonegrese National Park',
    ),
    'sentiero-italia-5-campania': (
        'Cilento, Vallo di Diano and Alburni National Park',
        'Matese National Park',
    ),
    'sentiero-italia-6-apulia-molise': (
        'Alta Murgia National Park',
    ),
    'sentiero-italia-7-molise-abruzzo': (
        'Matese National Park', 'Maiella National Park',
    ),
    'sentiero-italia-8-abruzzo-lazio': (
        'Abruzzo, Lazio e Molise National Park', 'Maiella National Park',
        'Gran Sasso e Monti della Laga National Park',
    ),
    'sentiero-italia-9-lazio-abruzzo': (
        'Gran Sasso e Monti della Laga National Park',
    ),
    'sentiero-italia-10-umbria-marche': (
        'Gran Sasso e Monti della Laga National Park',
        'Monti Sibillini National Park',
    ),
    'sentiero-italia-11-tuscany-emilia': (
        'Foreste Casentinesi, Monte Falterona and Campigna National Park',
        'Tuscan-Emilian Apennines National Park',
    ),
    'sentiero-italia-13-aosta-piedmont': ('Gran Paradiso National Park',),
    'sentiero-italia-15-piedmont-lombardy': ('Gran Paradiso National Park',),
    'sentiero-italia-16-lombardy-west': ('Val Grande National Park',),
    'sentiero-italia-18-trentino': ('Stelvio National Park',),
    'sentiero-italia-19-trentino-veneto': ('Stelvio National Park',),

    'nordkalottleden-1-buletjavri-rostahytta': (
        'Reisa National Park', 'Øvre Dividal National Park',
    ),
    'nordkalottleden-2-daertahytta-sitashytta': (
        'Øvre Dividal National Park', 'Abisko National Park',
    ),
    'nordkalottleden-3-pauro-sulitjelma-kvikkjokk': (
        'Padjelanta/Badjelánnda National Park',
    ),

    'via-alpina-red-trail-1-muggia-tarvisio': ('Triglav National Park',),
    'via-alpina-red-trail-4-garmisch-partenkirchen-weisstannen': (
        'Stelvio National Park',
    ),
    'via-alpina-red-trail-7-sainte-foy-tarentaise-ceillac': (
        'Vanoise National Park',
    ),
    'via-alpina-red-trail-8-ceillac-monaco': ('Mercantour National Park',),
    'alpe-adria-trail-1-grossglockner-noreia': ('Hohe Tauern National Park',),
    'alpe-adria-trail-2-noreia-bovec': ('Triglav National Park',),
    'alpe-adria-trail-3-bovec-muggia': ('Triglav National Park',),
    'via-adriatica-1-kamenjak-oltari': (
        'Risnjak National Park', 'Northern Velebit National Park',
    ),
    'via-adriatica-2-oltari-knin': (
        'Northern Velebit National Park', 'Paklenica National Park',
    ),
    'gr131-4-tenerife': ('Teide National Park',),
    'gr131-5-la-gomera': ('Garajonay National Park',),
    'gr131-6-la-palma': ('Caldera de Taburiente National Park',),

    'north-country-trail-9-ohio-east': ('Cuyahoga Valley National Park',),
    'international-appalachian-trail-3-quebec-inland': (
        'Parc national de la Gaspésie',
    ),
    'international-appalachian-trail-4-quebec-coast': (
        'Forillon National Park',
    ),
    'jirisan-dulle-gil-1-jucheon-hadongho': ('Jirisan National Park',),
    'jirisan-dulle-gil-2-hadongho-jucheon': ('Jirisan National Park',),
    'appalachian-trail-1-springer-davenport': (
        'Great Smoky Mountains National Park',
    ),
    'appalachian-trail-4-daleville-harpers-ferry': ('Shenandoah National Park',),
    'pacific-crest-trail-3-walker-tuolumne': (
        'Sequoia National Park', 'Kings Canyon National Park',
        'Yosemite National Park',
    ),
    'pacific-crest-trail-4-tuolumne-donner': ('Yosemite National Park',),
    'pacific-crest-trail-5-donner-burney': ('Lassen Volcanic National Park',),
    'pacific-crest-trail-7-ashland-willamette': ('Crater Lake National Park',),
    'pacific-crest-trail-9-cascade-locks-snoqualmie': (
        'Mount Rainier National Park',
    ),
    'pacific-crest-trail-10-snoqualmie-canada-border': (
        'North Cascades National Park',
    ),
    'continental-divide-trail-5-leadville-rabbit-ears-pass': (
        'Rocky Mountain National Park',
    ),
    'continental-divide-trail-7-wind-river-range-west-yellowstone': (
        'Yellowstone National Park',
    ),
    'continental-divide-trail-8-west-yellowstone-big-hole': (
        'Yellowstone National Park',
    ),
    'continental-divide-trail-10-helena-canada-border': ('Glacier National Park',),
    'pacific-northwest-trail-1-chief-mountain-bonners-ferry': (
        'Glacier National Park',
    ),
    'pacific-northwest-trail-4-ross-lake-deception-pass': (
        'North Cascades National Park',
    ),
    'pacific-northwest-trail-5-deception-pass-cape-alava': (
        'Olympic National Park',
    ),
    'great-divide-trail-1-sections-a-b': ('Waterton Lakes National Park',),
    'great-divide-trail-2-sections-c-d': (
        'Banff National Park', 'Kootenay National Park', 'Yoho National Park',
    ),
    'great-divide-trail-3-sections-e-f': ('Jasper National Park',),
    'great-divide-trail-4-sections-g': ('Jasper National Park',),

    'bibbulmun-track-1-kalamunda-dwellingup': (
        'Kalamunda National Park', 'Helena National Park',
        'Monadnocks National Park',
    ),
    'bibbulmun-track-2-dwellingup-donnelly-river': (
        'Greater Preston National Park',
    ),
    'bibbulmun-track-3-donnelly-river-walpole': (
        'Greater Beedelup National Park', 'Gloucester National Park',
        'Warren National Park', 'Shannon National Park',
        'D’Entrecasteaux National Park', 'Walpole-Nornalup National Park',
    ),
    'bibbulmun-track-4-walpole-albany': (
        'Walpole-Nornalup National Park', 'William Bay National Park',
        'West Cape Howe National Park', 'Torndirrup National Park',
    ),
    'australian-alps-walking-track-1-walhalla-hotham': (
        'Baw Baw National Park', 'Alpine National Park',
    ),
    'australian-alps-walking-track-2-hotham-dead-horse-gap': (
        'Alpine National Park', 'Kosciuszko National Park',
    ),
    'australian-alps-walking-track-3-dead-horse-gap-tharwa': (
        'Kosciuszko National Park', 'Namadgi National Park',
    ),
    'te-araroa-4-whanganui': (
        'Tongariro National Park', 'Whanganui National Park',
    ),
    'te-araroa-8-tasman': ('Nelson Lakes National Park',),
    'heysen-trail-1-cape-jervis-kuitpo-forest': ('Deep Creek National Park',),
    'heysen-trail-2-kuitpo-forest-tanunda': ('Cleland National Park',),
    'heysen-trail-6-wirrabara-forest-dutchmans-stern': (
        'Mount Remarkable National Park',
    ),
    'heysen-trail-7-dutchmans-stern-mernmerna-creek': (
        'Ikara-Flinders Ranges National Park',
    ),
    'heysen-trail-8-mernmerna-creek-parachilna-gorge': (
        'Ikara-Flinders Ranges National Park',
    ),
}


def park_sentence(parks, *, section=False):
    """Return a compact sentence naming one or more national parks."""
    parks = tuple(parks)
    if not parks:
        return ''
    if len(parks) == 1:
        names = parks[0]
    elif len(parks) == 2:
        names = f'{parks[0]} and {parks[1]}'
    else:
        names = f'{", ".join(parks[:-1])}, and {parks[-1]}'
    subject = 'This section' if section else 'The route'
    return f'{subject} passes through {names}.'


def with_national_parks(description, parks, *, section=False):
    sentence = park_sentence(parks, section=section)
    return f'{description.rstrip()} {sentence}' if sentence else description
