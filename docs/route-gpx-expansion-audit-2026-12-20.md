# Route and GPX expansion audit — 20 December 2026

## Outcome

The best immediate expansion is a ten-edition Britain and Ireland tranche:

- Scotland: Kintyre Way, Arran Coastal Way, Loch Lomond & Cowal Way,
  Borders Abbeys Way and Romans and Reivers Route.
- Ireland: Barrow Way, Royal Canal Way, Sligo Way, South Leinster Way and
  Blackwater Way.

All ten are official, useful long-distance routes whose pinned OpenStreetMap
geometry is already present in the repository's 9 December source extracts.
Each is close to its official length and resolves to one continuous geometry.
This tranche would add ten map editions and ten individual GPX downloads.

Continental Europe should follow in two stages: first the compact Mullerthal
and Juliana trails, then sectioned national routes led by Hungary's National
Blue Trail, Slovakia's Cesta hrdinov SNP, Bulgaria's Kom–Emine and Denmark's
Hærvejen. The Baltic Forest Trail is strategically valuable but is large
enough to warrant its own release.

## Current inventory and integrity

| Item | Audited result |
| --- | ---: |
| Catalogue editions | 539 |
| Editions with canonical route overlays | 384 |
| Complete route sets | 48 |
| Published GPX assets | 432 |
| UK and Ireland route editions | 43 |

Both live app catalogues and `config/preview-regions.json` each contain the same
539 edition IDs. `distribution/route-gpx-v1.json` contains 384 individual-route
and 48 route-set records, with a unique SHA-256 for every asset. Every recorded
route source checksum matches its current canonical overlay, no manifest asset
has zero bytes or fewer than two points, and `tests.test_route_gpx` passes.

The README's former 399-edition statement was stale and has been corrected to
539. Historical counts elsewhere in the release history are left unchanged
because they describe earlier releases.

## Selection method

Candidates were scored for:

1. formal or official trail status;
2. usefulness as a multi-day offline map;
3. new geographic coverage rather than a renamed duplicate;
4. a redistributable official or OpenStreetMap route source;
5. route length and continuity in the pinned source;
6. suitability for the established 10 km route-corridor build; and
7. the ability to generate deterministic GPX through `scripts/route_gpx.py`.

Local geometry checks expand nested OSM route relations, dissolve shared ways,
and measure the resulting line on WGS 84. Separate line components are
preserved: they are never joined with invented straight lines.

## Britain

England is already close to complete at the formal National Trail level. The
catalogue contains every named English National Trail except the evolving King
Charles III England Coast Path. That coast path should remain deferred until a
stable, complete and non-duplicative route scope can be pinned. In Wales, the
three National Trails are already represented: Offa's Dyke Path and Glyndŵr's
Way have dedicated editions, while the Pembrokeshire Coast Path is contained
inside the four Wales Coast Path editions.

Scotland is therefore the strongest source of genuinely new British coverage.
NatureScot's official Scotland's Great Trails list has 29 routes; OpenBareMap
currently has eight of its walking routes.

### Recommended first tranche

| Priority | Candidate | Official km | Pinned OSM root | Measured km | Components | Decision |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | Kintyre Way | 161 | 1756629 | 161.58 | 1 | Build |
| 2 | Arran Coastal Way | 107 | 4640636 | 104.01 | 1 | Build |
| 3 | Loch Lomond & Cowal Way | 92 | 3548216 | 90.95 | 1 | Build |
| 4 | Borders Abbeys Way | 109 | 1713853 | 108.14 | 1 | Build |
| 5 | Romans and Reivers Route | 84 | 11141946 | 84.34 | 1 | Build |

Official reference: [Scotland's Great Trails](https://www.scotlandsgreattrails.com/trails/).
The Kintyre, Arran and Cowal routes also form a useful western Scotland cluster,
although ferry and road transfers mean they must remain individual routes or a
map collection, not one claimed continuous-route GPX.

### Second tranche after route repair

| Candidate | Official km | Pinned OSM root | Measured km | Components | Finding |
| --- | ---: | ---: | ---: | ---: | --- |
| Cateran Trail | 103 | 1756395 | 94.23 | 2 | About 9 km short; repair/verify before build |
| Great Trossachs Path | 45 | 3170152 | 48.69 | 6 | Branch or gap review required |
| Moray Coast Trail | 72 | 1754599 | 74.16 | 11 | Too fragmented for first tranche |
| Dava Way | 38 | 1754624 | 38.00 | 4 | Correct length but continuity review required |
| Forth & Clyde/Union Canal Towpath | 106 | 1756398 | 101.62 | 3 | Small source gaps require review |
| Pembrokeshire Coast Path | 299 | 77964 | 298.33 | 7 | Official and complete, but duplicates existing Wales Coast Path geography |

The Pembrokeshire Coast Path is a good future discoverability/GPX addition,
not a coverage-expansion priority. Its current top-level relation includes the
main route and variants; the build must decide explicitly which are included.

## Ireland

Ireland has the clearest low-risk expansion. Sport Ireland supplies official
scope and status information, while the pinned all-island OSM extract already
contains strong national-waymarked route relations.

### Recommended first tranche

| Priority | Candidate | Official km | Pinned OSM root | Measured km | Components | Decision |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | Barrow Way | 116.9 | 1330012 | 116.46 | 1 | Build |
| 2 | Royal Canal Way | 146.3 | 3466963 | 148.22 | 1 | Build |
| 3 | Sligo Way | 78.5 | 1686070 | 80.30 | 1 | Build |
| 4 | South Leinster Way | 103.6 | 1352495 | 103.25 | 1 | Build with current closure notice |
| 5 | Blackwater Way | 168 | 14702739 | 169.38 | 1 | Build; parent expands Avondhu and Duhallow relations |

Official references: [Barrow Way](https://www.sportireland.ie/outdoors/walking/trails/barrow-way),
[Royal Canal Way](https://www.sportireland.ie/outdoors/walking/trails/royal-canal-way),
[Sligo Way](https://www.sportireland.ie/outdoors/walking/trails/sligo-way),
[South Leinster Way](https://www.sportireland.ie/outdoors/walking/trails/south-leinster-way),
and [Blackwater Way](https://www.sportireland.ie/outdoors/walking/trails/blackwater-way-avondhu).

### Strong second tranche

| Candidate | Official km | Pinned OSM root | Measured km | Components | Finding |
| --- | ---: | ---: | ---: | ---: | --- |
| Grand Canal Way | 117.1 | 1330089 | 116.76 | 3 | Near-complete; inspect the two breaks |
| East Munster Way | 69 | 2177435 | 69.18 | 3 | Correct length; inspect breaks and status |
| Slí Gaeltacht Mhúscraí | about 71 | 10520310 | 71.17 | 2 | Verify formal current scope and naming |
| Miners Way & Historical Trail | 144.6 | 2885025 | 143.64 | 13 | Correct length but heavily fragmented |
| Lough Derg Way | 68.9 | 14358339 | 68.91 | 5 | Route condition and continuity need review |

### Irish E8 caution

The [European Hiking Federation describes the Irish E8](https://www.era-ewv-ferp.org/e-paths/e8/e8-in-ireland/)
as a 596 km route using the Beara Way, Slí Gaeltacht Mhúscraí, Blackwater Way,
East Munster Way, South Leinster Way and Wicklow Way. Adding the missing named
trails is worthwhile, but those full OSM relations total 749.38 km because the
Beara relation contains its complete loop and branches. The pinned geometries
also leave gaps of about 10.4 km between Beara and Slí Gaeltacht Mhúscraí,
0.27 km before South Leinster Way, and 2.81 km before Wicklow Way.

Do not publish a "complete Irish E8" GPX by simply concatenating the six full
trail overlays. First extract and document the exact E8 spine, preserving real
transfer gaps as separate GPX segments. Until then, these routes may be
published individually or as a map collection, not a continuous Route set.

## Continental Europe

The present catalogue is deep in France, Spain and Italy but has no route
edition catalogued under Hungary, Slovakia, Luxembourg, Denmark, Lithuania,
Latvia or Estonia. Filling those country gaps gives more value than adding yet
another French or Spanish GR in the next cycle.

### Wave 1: compact, official routes

| Priority | Candidate | Scope | Source readiness | Proposed packaging |
| ---: | --- | --- | --- | --- |
| 1 | Mullerthal Trail, Luxembourg | 112 km; three loops | Official Luxembourg open-data GeoJSON is CC0 1.0 | One edition and one GPX, with loops as separate tracks |
| 2 | Juliana Trail, Slovenia | 270 km main circuit; 16 stages | Official GPX is available, but no redistribution licence is stated | One edition and one GPX for the main circuit; exclude extensions initially |

References: [Mullerthal Trail](https://www.mullerthal.lu/discover-the-mullerthal-region/hiking/mullerthal-trail),
[Luxembourg open GPX data](https://data.public.lu/en/datasets/sentiers-de-randonnee-mullerthal-trail/),
and [Juliana Trail](https://www.soca-valley.com/en/activities-presentation/juliana-trail/1000/).

These are good pilots for official GPX ingestion because OpenBareMap currently
derives public GPX from canonical GeoJSON rather than redistributing arbitrary
third-party files. The preparation step should record the source licence,
checksum and transformation into the canonical overlay.

Implementation update, 20 December 2026: Mullerthal is prepared as one map
edition from the three official CC0 route features. The official loops remain
separate tracks in the derived GPX; the five Extra Tours are intentionally out
of scope. The prepared route is 112.6 km, uses a 10 km map corridor, and has
reviewed named-summit and permanent-ice audits.

Juliana has been source-audited but is not cleared for publication. The official
270 km download is suitable for comparison, but its website does not state a
redistribution licence. The current OpenStreetMap top-level relation expands to
only about 161 km and is therefore not a complete ODbL substitute. Publication
must wait for either explicit permission/licensing from the official publisher
or a complete redistributable route source. Do not copy the official GPX into a
public OpenBareMap download without that clearance.

### Wave 2: sectioned national routes

| Priority | Candidate | Current official/reported scope | Initial split | GPX gain |
| ---: | --- | --- | ---: | ---: |
| 1 | National Blue Trail, Hungary | 1,184 km; 27 official sections | 4 map editions | 4 section GPX + 1 route-set GPX |
| 2 | Cesta hrdinov SNP, Slovakia | about 765 km | 3 map editions | 3 section GPX + 1 route-set GPX |
| 3 | Kom–Emine / Bulgarian E3 | traditional route plus a new western extension; now over 725 km | 3 map editions | 3 section GPX + 1 route-set GPX |
| 4 | Hærvejen, Denmark | expanding network, reported up to 925 km | 4 map editions | 4 section GPX + 1 route-set GPX |

References: [Hungary's National Blue Trail](https://visithungary.com/en/things-to-do-en/active-programs/adventures-along-the-blue-trail.html),
[Cesta hrdinov SNP](https://snptrail.com/),
[Bulgarian E3](https://www.era-ewv-ferp.org/e-paths/e3/e3-in-bulgaria/),
and [official Danish Hærvejen GPX](https://udinaturen.dk/rute/vandrerute/?routeid=67d3512a-3dc0-11ef-8def-0d9dc0953e61).

The National Blue Trail has a known OSM top-level relation, 3020505, and Cesta
hrdinov SNP has relation 7700604. Both still require a fresh Geofabrik snapshot,
relation expansion, route-anchor checks and sensible section boundaries. The
Bulgarian and Danish scopes changed recently, so their release must pin a dated
official definition rather than rely on an old route name.

### Wave 3: Baltic Forest Trail

The [Baltic Forest Trail](https://baltictrails.eu/en/forest/route/facts) is a
2,141 km E11 route from the Polish–Lithuanian border through Lithuania and
Latvia to Tallinn. It would fill three missing catalogue countries and its
official site supplies day-section data. Plan it as roughly eight adjoining
editions plus one complete route-set GPX. Because it has 102 day sections and
crosses three national extracts, source/licence review, section boundaries and
storage estimates should be completed in a dedicated release.

## Expected GPX growth

| Release | New map editions | New individual GPX | New complete-route GPX | Total new GPX |
| --- | ---: | ---: | ---: | ---: |
| Britain and Ireland first tranche | 10 | 10 | 0 | 10 |
| Europe compact wave | 2 | 2 | 0 | 2 |
| Four sectioned national routes | about 14 | about 14 | 4 | about 18 |
| Baltic Forest Trail | about 8 | about 8 | 1 | about 9 |
| **Roadmap total** | **about 34** | **about 34** | **5** | **about 39** |

Section counts are planning figures. Final boundaries should be selected from
route length, download size, source-extract boundaries and natural transport
points, then locked by tests.

## Implementation requirements

For every accepted route:

1. pin and checksum the source, route relation or licensed official GPX;
2. record official scope, licence, access date, relation versions and warnings;
3. validate termini, intermediate anchors, measured length and line components;
4. build the canonical route overlay and projected 10 km corridor without
   inventing connectors;
5. allocate a collision-free Garmin family and register the country,
   classification, preview group and optional map set;
6. build and validate all platform packages and coverage graphics;
7. regenerate `distribution/route-gpx-v1.json`, route pages, set pages, sitemap,
   statistics catalogue and both app catalogues; and
8. update the explicit inventory guards in `tests/test_route_gpx.py`.

New countries also require entries in `COUNTRY_PRESENTATION`: Hungary,
Slovakia, Luxembourg, Denmark, Lithuania, Latvia and Estonia. Bulgaria and
Slovenia are already supported.

The catalogue limit is not a blocker: 539 current editions plus the roughly 34
planned here remains well below the 1,024-region application ceiling.

## European roadmap implementation update

The source-ready roadmap is implemented as 22 editions and five route sets,
using Geofabrik extracts dated 19 December 2026 and pinned ODbL relation
graphs. National Blue Trail relation 3020505 measures 1,179.6 km and is split
into four maps; Cesta hrdinov SNP relation 7700604 measures 737.8 km and is
split into three. The classic Kom–Emine relation 254283 measures 580.2 km and
is split into three maps. The 2026 western Bulgarian E3 extension is documented
but excluded because a complete redistribution-cleared route graph is not yet
available.

Hærvejen relation 1792585 expands its mapped stage network to 645.5 km and is
packaged as four maps, with both Hirtshals and Frederikshavn branches retained.
The Baltic Forest Trail uses the three national E11 parent relations 6519670,
11116577 and 11346181. Its 102 numbered stage relations and direct parent
connectors produce a 2,113.5 km canonical merged line and
are grouped into eight adjoining maps, preserving genuine separate components
and never inventing connectors.

Juliana Trail remains the only blocked roadmap item. The official 270 km GPX
still has no stated redistribution licence, while the available ODbL relation
is incomplete at about 161 km. It must not be published until the official
publisher grants permission or a complete redistributable source becomes
available.

## Next route programme implementation update

The follow-on programme is implemented from Geofabrik extracts and recursively
expanded OpenStreetMap relation graphs pinned on 20 December 2026. Ten new
Scotland and Ireland editions cover the Cateran Trail, Great Trossachs Path,
Moray Coast Trail, Dava Way, Forth & Clyde / Union Canal Towpath, Grand Canal
Way, East Munster Way, Slí Gaeltacht Mhúscraí, Miners’ Way & Historical Trail,
and Lough Derg Way. Their canonical overlays retain the mapped branches and
small genuine breaks as separate line components; no connector is invented.

Skåneleden is implemented as seven editions corresponding to SL1–SL7 and one
seven-track route set. It is explicitly a network, not a continuous linear
trail. The OSM parent graphs preserve branches and the disconnected SL5
component rather than forcing a false end-to-end line. Corfu Trail is one
edition using OSM relation 1659988; alternative relation 13268789 is excluded
from the main-route GPX.

The route-page copy follows the expanded narrative standard used by the recent
catalogue: landscape, history, settlements, protected areas and practical
route character lead each page, with packaging and map-source limitations
reported separately. All 18 editions enable glacier and permanent-snow
rendering with reviewed explicit-zero results where the locked source contains
none.

Juliana was rechecked on 21 December 2026. The official pages still make GPX
coordinates available for personal navigation but state no licence permitting
redistribution in OpenBareMap. The official main circuit remains 270 km, while
the available ODbL relation remains incomplete. The publication block therefore
stands: no official Juliana GPX is copied or republished.

The legacy permanent-ice catalogue audit was also repaired without restoring
cleaned raw extracts. Every one of the 166 former source warnings had an older
reviewed audit whose OSM SHA-256 exactly matched the current source lock. The
auditor now accepts those dated counts only on an exact checksum match; the
21 December catalogue report records 572 reviewed editions, zero rebuilds and
zero source problems.
