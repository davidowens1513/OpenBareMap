import java.awt.geom.Path2D;
import java.util.*;
import uk.me.parabola.imgfmt.sys.ImgFS;
import uk.me.parabola.imgfmt.fs.ImgChannel;
import uk.me.parabola.imgfmt.app.trergn.*;
import uk.me.parabola.imgfmt.app.lbl.LBLFileReader;

/** Inspect the installable binary, including every native detail level. */
public class CheckRegionalBackgrounds {
 static class Reader extends TREFileReader {
  Reader(ImgChannel channel) { super(channel); }
  TREHeader header() { return (TREHeader)getHeader(); }
 }
 public static void main(String[] args) throws Exception {
  if(args.length!=2)throw new IllegalArgumentException("region image");
  double[][] excluded=switch(args[0]) {
   case "england-wales" -> new double[][]{{-6.2603,53.3493},{-5.93,54.60}};
   case "ireland" -> new double[][]{{-5.606,55.426},{-3.179,51.482},{-3.188,55.953}};
   case "scotland" -> new double[][]{{-5.93,54.60},{-6.2603,53.3493},{-.128,51.507}};
   case "sierra-nevada" -> new double[][]{{-3.8,37.4},{-2.7,37.4},{-3.7038,40.4168},{-4.4214,36.7213}};
   case "pyrenees" -> new double[][]{{-3.7038,40.4168},{2.3522,48.8566},{-2.3,43.0},{0.0,44.0},{3.5,42.5}};
   case "dolomites" -> new double[][]{{9.19,45.46},{12.5,41.9},{10.4,46.3},{13.4,46.3},{11.8,47.3}};
   case "faroe-islands" -> new double[][]{{-3.188,55.953},{-1.25,60.3},{-21.94,64.15},{5.32,60.39},{-8.1,62.0},{-5.9,62.0}};
   case "norway-south" -> new double[][]{{18.06,59.33},{25.784,71.1725},{15.65,78.22}};
   case "norway-central" -> new double[][]{{10.7522,59.9139},{18.9553,69.6492},{15.65,78.22}};
   case "norway-north" -> new double[][]{{10.3951,63.4305},{24.94,60.17},{15.65,78.22}};
   case "balearic-islands" -> new double[][]{{-0.376,39.47},{2.173,41.385},{8.738,41.926}};
   case "corsica" -> new double[][]{{9.413,41.219},{9.33,40.32},{10.31,42.81}};
   case "sardinia" -> new double[][]{{9.16,41.39},{9.151,42.304},{13.36,38.12}};
   case "sicily" -> new double[][]{{15.65,38.11},{14.51,35.90},{10.18,36.81}};
   case "crete" -> new double[][]{{25.43,36.42},{22.95,36.15},{26.92,35.42}};
   case "cyprus" -> new double[][]{{32.50,36.08},{35.10,35.93},{34.62,33.89}};
   case "malta" -> new double[][]{{14.81,36.73},{12.60,35.50},{12.87,35.86}};
   case "canary-islands" -> new double[][]{{-16.909,32.650},{-15.872,30.144},{-13.20,27.66}};
   case "madeira" -> new double[][]{{-16.60,28.31},{-15.59,27.97},{-13.61,29.03}};
   case "alps-west" -> new double[][]{{4.90,45.65},{7.72,44.70},{8.952,46.004}};
   case "alps-central" -> new double[][]{{10.60,45.22},{8.95,47.60},{11.404,47.266}};
   case "alps-tyrol-bavaria" -> new double[][]{{9.90,47.86},{13.60,48.14},{11.1211,46.0679}};
   case "alps-east" -> new double[][]{{14.50,45.70},{16.61,48.10},{12.30,46.619}};
   case "us-yosemite" -> new double[][]{{-120.482,37.302},{-118.972,38.113}};
   case "us-great-smoky-mountains" -> new double[][]{{-83.921,35.961},{-83.204,35.318}};
   case "us-zion" -> new double[][]{{-113.584,37.097},{-112.526,37.048}};
   case "us-yellowstone-grand-teton" -> new double[][]{{-111.797,44.076},{-109.476,44.524}};
   case "us-grand-canyon" -> new double[][]{{-111.658,35.198},{-112.527,36.814}};
   case "us-rocky-mountain" -> new double[][]{{-105.084,40.585},{-105.508,39.938}};
   case "us-acadia" -> new double[][]{{-68.772,44.802},{-67.704,44.537}};
   case "us-olympic" -> new double[][]{{-122.444,47.251},{-123.001,47.956}};
   case "us-glacier" -> new double[][]{{-114.312,48.195},{-113.905,49.108}};
   case "picos-de-europa" -> new double[][]{{-5.67,43.36},{-4.12,43.37},{-4.84,42.69}};
   case "high-tatras" -> new double[][]{{19.47,49.20},{20.67,49.23},{20.14,49.61}};
   case "canadian-rockies-banff" -> new double[][]{{-114.06,51.05},{-118.08,52.87},{-113.90,49.05}};
   case "canadian-rockies-jasper" -> new double[][]{{-115.57,51.18},{-116.04,53.58},{-121.0,53.01}};
   case "canadian-rockies-kananaskis-waterton" -> new double[][]{{-113.98,48.91},{-116.18,51.43},{-114.06,51.05}};
   case "iceland-southern-highlands" -> new double[][]{{-21.94,64.15},{-17.96,64.06},{-19.49,63.27}};
   case "patagonia-torres-del-paine" -> new double[][]{{-72.89,-49.33},{-72.26,-50.34},{-73.03,-51.91}};
   case "patagonia-el-chalten" -> new double[][]{{-72.51,-51.73},{-73.09,-51.07},{-72.77,-48.75}};
   case "nepal-everest" -> new double[][]{{86.72,27.48},{87.06,27.84},{86.72,28.20}};
   case "nepal-annapurna" -> new double[][]{{83.36,28.65},{84.61,28.45},{83.94,29.02}};
   case "camino-frances" -> new double[][]{{-5.9,43.3},{-4.7,42.0},{-8.7,42.4}};
   case "cinque-terre" -> new double[][]{{9.06,44.35},{10.04,44.14},{9.45,44.53}};
   case "amalfi-bay-of-naples" -> new double[][]{{13.75,40.73},{14.90,40.67},{14.25,40.94}};
   case "cusco-inca-trail" -> new double[][]{{-72.75,-13.33},{-71.73,-13.52},{-72.23,-13.73}};
   case "kilimanjaro" -> new double[][]{{36.83,-3.18},{37.82,-3.28},{37.34,-3.52}};
   case "fiordland" -> new double[][]{{167.48,-45.42},{168.86,-45.03},{168.17,-44.47}};
   case "rota-vicentina" -> new double[][]{{-8.15,37.50},{-8.72,38.22},{-9.24,37.32}};
   case "high-atlas-toubkal" -> new double[][]{{-8.30,31.15},{-7.50,31.25},{-7.91,30.92}};
   case "lycian-way" -> new double[][]{{28.70,36.70},{29.72,37.05},{30.80,36.81}};
   case "camino-portugues" -> new double[][]{{-8.41,41.55},{-8.43,42.23},{-8.89,42.67}};
   case "camino-del-norte" -> new double[][]{{-5.67,43.36},{-4.84,42.69},{-7.65,42.86}};
   case "camino-primitivo" -> new double[][]{{-8.30,43.20},{-7.15,42.87},{-6.50,43.45},{-5.67,43.36}};
   case "reunion" -> new double[][]{{55.10,-21.08},{55.97,-21.08},{55.50,-20.76},{55.50,-21.50}};
   case "gros-morne" -> new double[][]{{-58.34,49.68},{-57.28,49.68},{-57.82,49.25},{-57.82,50.12}};
   case "chapada-diamantina" -> new double[][]{{-42.04,-12.98},{-41.07,-12.98},{-41.55,-13.67},{-41.55,-12.30}};
   case "northern-kungsleden" -> new double[][]{{17.57,67.87},{20.05,67.87},{18.81,67.17},{18.81,68.56}};
   case "kumano-kodo" -> new double[][]{{135.02,34.00},{137.01,34.00},{136.02,33.30},{136.02,34.69}};
   case "grampians-gariwerd" -> new double[][]{{142.11,-37.27},{142.89,-37.27},{142.49,-37.86},{142.49,-36.69}};
   case "heaphy-northwest-kahurangi" -> new double[][]{{171.88,-40.98},{172.92,-40.98},{172.40,-41.47},{172.40,-40.49}};
   case "rila-bulgaria" -> new double[][]{{22.84,42.16},{24.17,42.16},{23.50,41.78},{23.50,42.53}};
   case "azores" -> new double[][]{{-30.0,39.15},{-26.6,38.2},{-25.2,37.35}};
   case "peaks-of-the-balkans" -> new double[][]{{19.51,42.40},{20.30,42.82},{20.40,42.60}};
   case "durmitor" -> new double[][]{{18.86,43.15},{19.10,43.30},{19.37,43.15}};
   case "zagori-vikos-gorge" -> new double[][]{{20.62,39.95},{20.90,39.74},{21.16,39.90}};
   case "mount-olympus" -> new double[][]{{22.21,40.06},{22.50,40.21},{22.64,39.91}};
   case "menalon-trail" -> new double[][]{{21.90,37.65},{22.10,37.83},{22.30,37.65}};
   case "gran-sasso" -> new double[][]{{13.20,42.50},{14.00,42.50},{13.60,42.20}};
   case "northern-drakensberg" -> new double[][]{{28.55,-28.95},{29.85,-28.95},{29.20,-29.45}};
   case "cape-peninsula" -> new double[][]{{18.20,-34.10},{18.65,-34.10},{18.42,-33.75}};
   case "mount-rainier" -> new double[][]{{-122.10,46.85},{-121.40,46.85},{-121.75,47.10}};
   case "vancouver-island-west-coast-trail" -> new double[][]{{-125.40,48.70},{-124.20,48.70},{-124.80,49.05}};
   case "garibaldi-whistler" -> new double[][]{{-123.35,50.00},{-122.60,50.00},{-123.00,50.30},{-123.00,49.60}};
   case "cotopaxi-quilotoa" -> new double[][]{{-79.20,-0.75},{-78.20,-0.75},{-78.70,-1.15}};
   case "aconcagua" -> new double[][]{{-70.40,-32.80},{-69.20,-32.80},{-70.05,-33.30}};
   case "north-cascades" -> new double[][]{{-121.65,48.50},{-120.65,48.50},{-121.15,48.85},{-121.15,48.15}};
   case "white-mountains" -> new double[][]{{-72.05,44.15},{-70.95,44.15},{-71.50,44.55},{-71.50,43.75}};
   case "san-juan-mountains" -> new double[][]{{-108.25,37.90},{-107.25,37.90},{-107.75,38.25},{-107.75,37.55}};
   case "aoraki-mount-cook-westland" -> new double[][]{{169.65,-43.50},{170.55,-43.50},{170.10,-43.10},{170.10,-43.90}};
   case "upper-svaneti" -> new double[][]{{42.10,42.95},{43.45,42.95},{42.75,43.35},{42.75,42.55}};
   case "jordan-trail-dana-petra-wadi-rum" -> new double[][]{{35.18,30.76},{35.76,30.08},{35.12,29.55},{35.82,29.72}};
   case "cordillera-blanca" -> new double[][]{{-78.05,-9.25},{-76.95,-9.25},{-77.50,-8.20},{-77.50,-10.20}};
   case "cordillera-huayhuash" -> new double[][]{{-77.45,-10.25},{-76.45,-10.25},{-76.95,-9.70},{-76.95,-10.85}};
   case "cerro-castillo" -> new double[][]{{-72.65,-46.00},{-71.55,-46.00},{-72.10,-45.45},{-72.10,-46.55}};
   case "northern-japan-alps" -> new double[][]{{137.20,36.45},{138.16,36.45},{137.68,37.04},{137.68,35.90}};
   case "cradle-mountain-overland-track" -> new double[][]{{145.66,-41.86},{146.46,-41.86},{146.07,-41.37},{146.07,-42.36}};
   case "us-sequoia-kings-canyon" -> new double[][]{{-119.38,36.68},{-117.90,36.68},{-118.65,37.43},{-118.65,35.93}};
   case "us-shenandoah" -> new double[][]{{-79.14,38.46},{-77.88,38.46},{-78.51,39.16},{-78.51,37.77}};
   case "tasman-peninsula-three-capes" -> new double[][]{{147.39,-43.06},{148.26,-43.06},{147.83,-42.70},{147.83,-43.43}};
   case "tongariro" -> new double[][]{{175.10,-39.20},{175.98,-39.20},{175.55,-38.81},{175.55,-39.59}};
   case "saxon-bohemian-switzerland" -> new double[][]{{13.82,50.88},{14.79,50.88},{14.32,51.17},{14.32,50.60}};
   case "hornstrandir" -> new double[][]{{-23.85,66.25},{-21.40,66.25},{-22.55,66.61},{-22.55,65.82}};
   case "abel-tasman-coast-track" -> new double[][]{{172.63,-40.92},{173.40,-40.92},{173.02,-40.56},{173.02,-41.27}};
   case "blue-mountains" -> new double[][]{{149.98,-33.70},{150.81,-33.70},{150.40,-33.36},{150.40,-34.05}};
   case "larapinta-trail" -> new double[][]{{132.23,-23.76},{134.11,-23.76},{133.17,-23.31},{133.17,-24.22}};
   case "chianti-via-romea-sanese" -> new double[][]{{10.88,43.53},{11.73,43.53},{11.31,43.95},{11.31,43.12}};
   case "manaslu-circuit" -> new double[][]{{84.10,28.45},{85.14,28.45},{84.62,28.94},{84.62,27.97}};
   case "tuscan-archipelago" -> new double[][]{{9.680,42.825},{11.190,42.825},{10.435,42.140},{10.435,43.510}};
   case "pontine-islands" -> new double[][]{{12.780,40.880},{13.520,40.880},{13.150,40.710},{13.150,41.050}};
   case "tremiti-islands" -> new double[][]{{15.410,42.170},{15.810,42.170},{15.610,42.050},{15.610,42.290}};
   case "dalmatian-islands" -> new double[][]{{14.490,43.510},{18.120,43.510},{16.305,42.540},{16.305,44.480}};
   case "kvarner-islands" -> new double[][]{{14.100,44.760},{15.360,44.760},{14.730,44.210},{14.730,45.310}};
   case "ionian-islands" -> new double[][]{{19.260,38.795},{21.270,38.795},{20.265,37.560},{20.265,40.030}};
   case "cyclades" -> new double[][]{{24.110,37.175},{26.210,37.175},{25.160,36.240},{25.160,38.110}};
   case "dodecanese" -> new double[][]{{26.150,36.410},{29.740,36.410},{27.945,35.270},{27.945,37.550}};
   case "evia-sporades" -> new double[][]{{22.750,38.725},{24.790,38.725},{23.770,37.880},{23.770,39.570}};
   case "saronic-islands" -> new double[][]{{22.990,37.600},{23.740,37.600},{23.365,37.150},{23.365,38.050}};
   case "north-east-aegean-islands" -> new double[][]{{24.430,39.220},{27.170,39.220},{25.800,37.460},{25.800,40.980}};
   case "kythira-antikythira" -> new double[][]{{22.820,36.120},{23.410,36.120},{23.115,35.770},{23.115,36.470}};
   case "camino-ingles" -> new double[][]{{-8.708,43.199},{-7.987,43.199},{-8.348,42.750},{-8.348,43.647},{-8.643,42.825},{-8.052,43.572}};
   case "camino-de-invierno" -> new double[][]{{-8.708,42.633},{-6.428,42.633},{-7.568,42.256},{-7.568,43.010},{-8.643,42.331},{-6.493,42.935}};
   case "camino-sanabres" -> new double[][]{{-8.708,42.345},{-5.581,42.345},{-7.145,41.680},{-7.145,43.010},{-8.603,41.795},{-5.686,42.895}};
   case "appalachian-trail-1-springer-davenport" -> new double[][]{{-83.10833,34.57962},{-84.25018,35.74911},{-83.67925,34.57962},{-83.67925,35.74911}};
   case "appalachian-trail-2-davenport-damascus" -> new double[][]{{-81.92551,35.75955},{-83.11374,36.58112},{-82.51962,35.75955},{-82.51962,36.58112}};
   case "appalachian-trail-3-damascus-daleville" -> new double[][]{{-79.96338,36.56485},{-81.85735,37.44553},{-80.91037,36.56485},{-80.91037,37.44553}};
   case "appalachian-trail-4-daleville-harpers-ferry" -> new double[][]{{-77.80499,37.47449},{-79.81922,39.24402},{-78.81211,37.47449},{-78.81211,39.24402}};
   case "appalachian-trail-5-harpers-ferry-delaware-water-gap" -> new double[][]{{-75.23423,39.38093},{-77.62001,40.92532},{-76.42712,39.38093},{-76.42712,40.92532}};
   case "appalachian-trail-6-delaware-water-gap-north-adams" -> new double[][]{{-73.20229,41.03438},{-75.08122,42.64530},{-74.14175,41.03438},{-74.14175,42.64530}};
   case "appalachian-trail-7-north-adams-gorham" -> new double[][]{{-71.16275,42.77025},{-73.09942,44.34972},{-72.13108,42.77025},{-72.13108,44.34972}};
   case "appalachian-trail-8-gorham-katahdin" -> new double[][]{{-68.99206,44.45462},{-71.08427,45.86061},{-70.03817,44.45462},{-70.03817,45.86061}};
   case "pacific-crest-trail-1-campo-cajon" -> new double[][]{{-116.30500,32.50008},{-117.57565,34.43651},{-116.94033,32.50008},{-116.94033,34.43651}};
   case "pacific-crest-trail-2-cajon-walker" -> new double[][]{{-117.35506,34.19518},{-118.77122,35.75422},{-118.06314,34.19518},{-118.06314,35.75422}};
   case "pacific-crest-trail-3-walker-tuolumne" -> new double[][]{{-117.87011,35.57361},{-119.46787,37.96677},{-118.66899,35.57361},{-118.66899,37.96677}};
   case "pacific-crest-trail-4-tuolumne-donner" -> new double[][]{{-119.23836,37.78782},{-120.44431,39.40593},{-119.84133,37.78782},{-119.84133,39.40593}};
   case "pacific-crest-trail-5-donner-burney" -> new double[][]{{-120.20247,39.22752},{-121.77296,41.10319},{-120.98772,39.22752},{-120.98772,41.10319}};
   case "pacific-crest-trail-6-burney-ashland" -> new double[][]{{-121.53325,40.92147},{-123.37913,42.17221},{-122.45619,40.92147},{-122.45619,42.17221}};
   case "pacific-crest-trail-7-ashland-willamette" -> new double[][]{{-121.86196,41.94108},{-122.72446,43.68675},{-122.29321,41.94108},{-122.29321,43.68675}};
   case "pacific-crest-trail-8-willamette-cascade-locks" -> new double[][]{{-121.55257,43.50190},{-122.15804,45.76505},{-121.85531,43.50190},{-121.85531,45.76505}};
   case "pacific-crest-trail-9-cascade-locks-snoqualmie" -> new double[][]{{-121.16759,45.56329},{-122.17504,47.51778},{-121.67132,45.56329},{-121.67132,47.51778}};
   case "pacific-crest-trail-10-snoqualmie-canada-border" -> new double[][]{{-120.53004,47.33315},{-121.54693,49.09129},{-121.03849,47.33315},{-121.03849,49.09129}};
   case "john-muir-trail" -> new double[][]{{-118.17879,36.46961},{-119.67314,37.96133},{-118.92597,36.46961},{-118.92597,37.96133}};
   case "via-francigena-1-canterbury-reims" -> new double[][]{{0.93764,50.26520},{4.17017,50.26520},{2.55391,49.16108},{2.55391,51.36931}};
   case "via-francigena-2-reims-langres" -> new double[][]{{3.89392,48.55618},{5.46674,48.55618},{4.68033,47.76918},{4.68033,49.34318}};
   case "via-francigena-3-langres-lausanne" -> new double[][]{{5.19980,47.19397},{6.75661,47.19397},{5.97820,46.41633},{5.97820,47.97161}};
   case "via-francigena-4-lausanne-vercelli" -> new double[][]{{6.49634,45.72155},{8.55047,45.72155},{7.52340,44.84583},{7.52340,46.59727}};
   case "via-francigena-5-vercelli-lucca" -> new double[][]{{8.29570,44.58491},{10.62629,44.58491},{9.46099,43.75260},{9.46099,45.41722}};
   case "via-francigena-6-lucca-rome" -> new double[][]{{10.37819,42.87562},{12.57855,42.87562},{11.47837,41.80972},{11.47837,43.94152}};
   case "via-francigena-7-rome-benevento" -> new double[][]{{12.33911,41.51757},{14.89798,41.51757},{13.61855,41.04226},{13.61855,41.99288}};
   case "via-francigena-8-benevento-bari" -> new double[][]{{14.65470,41.19830},{16.98827,41.19830},{15.82149,40.57177},{15.82149,41.82484}};
   case "via-francigena-9-bari-leuca" -> new double[][]{{16.75102,40.46341},{18.63235,40.46341},{17.69168,39.70592},{17.69168,41.22090}};
   case "camino-finisterre-muxia" -> new double[][]{{-9.39442,42.99364},{-8.42340,42.99364},{-8.90891,42.78510},{-8.90891,43.20219}};
   case "via-de-la-plata-1-seville-zafra" -> new double[][]{{-6.53401,37.91254},{-5.87211,37.91254},{-6.20306,37.29507},{-6.20306,38.53001}};
   case "via-de-la-plata-2-zafra-caceres" -> new double[][]{{-6.53401,38.94997},{-6.12137,38.94997},{-6.32769,38.31994},{-6.32769,39.58001}};
   case "via-de-la-plata-3-caceres-salamanca" -> new double[][]{{-6.59108,40.21248},{-5.54542,40.21248},{-6.06825,39.37002},{-6.06825,41.05494}};
   case "via-de-la-plata-4-salamanca-granja-de-moreruela" -> new double[][]{{-5.92946,41.39749},{-5.54350,41.39749},{-5.73648,40.87500},{-5.73648,41.91997}};
   case "camino-mozarabe-1-almeria-granada" -> new double[][]{{-3.70845,37.07778},{-2.32183,37.07778},{-3.01514,36.74858},{-3.01514,37.40698}};
   case "camino-mozarabe-2-granada-malaga-jaen-cordoba" -> new double[][]{{-4.91383,37.37858},{-3.48079,37.37858},{-4.19731,36.63061},{-4.19731,38.12656}};
   case "camino-mozarabe-3-cordoba-merida" -> new double[][]{{-6.43895,39.06198},{-4.64623,39.06198},{-5.54259,37.77228},{-5.54259,40.35168}};
   case "camino-lebaniego-vadiniense" -> new double[][]{{-5.52973,42.94355},{-4.27712,42.94355},{-4.90343,42.41283},{-4.90343,43.47427}};
   case "serra-da-estrela" -> new double[][]{{-7.950,40.415},{-7.090,40.415},{-7.520,40.080},{-7.520,40.750}};
   case "montserrat-sant-llorenc-del-munt" -> new double[][]{{1.670,41.650},{2.160,41.650},{1.915,41.490},{1.915,41.810}};
   case "vosges-hautes-chaumes" -> new double[][]{{6.390,48.070},{7.510,48.070},{6.950,47.670},{6.950,48.470}};
   case "via-dinarica-bosnia" -> new double[][]{{17.340,43.515},{18.900,43.515},{18.120,43.120},{18.120,43.910}};
   case "velebit-paklenica" -> new double[][]{{14.600,44.620},{16.000,44.620},{15.300,44.080},{15.300,45.160}};
   case "llogara-karaburun" -> new double[][]{{19.170,40.340},{19.770,40.340},{19.470,40.010},{19.470,40.670}};
   case "kackar-mountains" -> new double[][]{{40.540,40.930},{41.630,40.930},{41.085,40.580},{41.085,41.280}};
   case "pirin" -> new double[][]{{22.970,41.720},{23.870,41.720},{23.420,41.400},{23.420,42.040}};
   case "fagaras-mountains" -> new double[][]{{24.030,45.560},{25.300,45.560},{24.665,45.260},{24.665,45.860}};
   case "bucegi-piatra-craiului" -> new double[][]{{24.970,45.470},{25.740,45.470},{25.355,45.180},{25.355,45.760}};
   case "via-transilvanica-terra-saxonum" -> new double[][]{{23.960,46.175},{25.370,46.175},{24.665,45.920},{24.665,46.430}};
   case "us-canyonlands-needles" -> new double[][]{{-110.270,38.140},{-109.370,38.140},{-109.820,37.890},{-109.820,38.390}};
   case "us-capitol-reef" -> new double[][]{{-111.610,38.170},{-110.610,38.170},{-111.110,37.590},{-111.110,38.750}};
   case "us-big-bend" -> new double[][]{{-104.100,29.350},{-102.720,29.350},{-103.410,28.870},{-103.410,29.830}};
   case "us-guadalupe-mountains" -> new double[][]{{-105.130,31.985},{-104.420,31.985},{-104.775,31.690},{-104.775,32.280}};
   case "us-isle-royale" -> new double[][]{{-89.430,48.025},{-88.280,48.025},{-88.855,47.710},{-88.855,48.340}};
   case "us-denali-park-road" -> new double[][]{{-150.380,63.735},{-148.580,63.735},{-149.480,63.450},{-149.480,64.020}};
   case "central-kungsleden" -> new double[][]{{15.70,66.66},{18.88,66.66},{17.29,65.72},{17.29,67.60}};
   case "southern-kungsleden" -> new double[][]{{14.82,65.915},{16.44,65.915},{15.63,65.61},{15.63,66.22}};
   case "sarek-padjelanta" -> new double[][]{{16.04,67.335},{18.55,67.335},{17.30,66.76},{17.30,67.91}};
   case "oulanka-karhunkierros" -> new double[][]{{28.77,66.34},{29.71,66.34},{29.24,66.02},{29.24,66.66}};
   case "east-iceland-viknaslodir" -> new double[][]{{-14.38,65.385},{-13.41,65.385},{-13.895,65.07},{-13.895,65.70}};
   case "trollaskagi" -> new double[][]{{-19.60,65.86},{-18.27,65.86},{-18.935,65.42},{-18.935,66.30}};
   case "greenland-arctic-circle-trail" -> new double[][]{{-54.03,66.985},{-50.35,66.985},{-52.19,66.67},{-52.19,67.30}};
   case "via-podiensis" -> new double[][]{{-1.52226,44.02646},{4.09089,44.02646},{1.28432,42.83682},{1.28432,45.21611}};
   case "via-tolosana-camino-aragones" -> new double[][]{{-2.01737,43.12326},{4.84121,43.12326},{1.41192,42.33353},{1.41192,43.91299}};
   case "via-di-francesco" -> new double[][]{{11.72938,42.81284},{13.10679,42.81284},{12.41809,41.73224},{12.41809,43.89344}};
   case "camino-ignaciano" -> new double[][]{{-2.78753,42.32979},{2.04014,42.32979},{-0.37369,41.31048},{-0.37369,43.34911}};
   case "fatima-ways" -> new double[][]{{-9.32830,40.37234},{-8.22249,40.37234},{-8.77540,38.53971},{-8.77540,42.20496}};
   case "quebrada-de-humahuaca" -> new double[][]{{-65.90000,-23.25000},{-64.90000,-23.25000},{-65.40000,-24.13000},{-65.40000,-22.37000}};
   case "mount-kenya" -> new double[][]{{36.84000,-0.17000},{37.80000,-0.17000},{37.32000,-0.66000},{37.32000,0.32000}};
   case "mount-fuji-five-lakes" -> new double[][]{{138.34000,35.46000},{139.26000,35.46000},{138.80000,35.02000},{138.80000,35.90000}};
   case "tiger-leaping-gorge" -> new double[][]{{99.22000,27.22000},{100.38000,27.22000},{99.80000,26.64000},{99.80000,27.80000}};
   case "uk-lake-district" -> new double[][]{{-3.731,54.479},{-2.348,54.479},{-3.039,54.921}};
   case "uk-peak-district" -> new double[][]{{-2.337,53.316},{-1.286,53.316},{-1.812,53.756}};
   case "uk-yorkshire-dales" -> new double[][]{{-2.883,54.262},{-1.525,54.262},{-2.204,54.727}};
   case "uk-north-york-moors" -> new double[][]{{-1.565,54.377},{-0.184,54.377},{-0.875,54.729}};
   case "uk-northumberland" -> new double[][]{{-2.859,55.286},{-1.609,55.286},{-2.234,55.776}};
   case "uk-dartmoor" -> new double[][]{{-4.385,50.567},{-3.412,50.567},{-3.899,50.899}};
   case "uk-exmoor" -> new double[][]{{-4.264,51.134},{-3.078,51.134},{-3.671,51.405}};
   case "uk-new-forest" -> new double[][]{{-1.995,50.856},{-1.109,50.856},{-1.552,51.145}};
   case "uk-south-downs" -> new double[][]{{-1.529,50.963},{0.464,50.963},{-0.533,51.333}};
   case "uk-broads" -> new double[][]{{1.120,52.631},{1.896,52.631},{1.508,52.933}};
   case "uk-eryri" -> new double[][]{{-4.507,52.914},{-3.248,52.914},{-3.878,53.447}};
   case "uk-bannau-brycheiniog" -> new double[][]{{-4.214,51.890},{-2.728,51.890},{-3.471,52.236}};
   case "uk-pembrokeshire-coast" -> new double[][]{{-5.548,51.857},{-4.437,51.857},{-4.993,52.258}};
   case "uk-cairngorms" -> new double[][]{{-4.774,57.076},{-2.503,57.076},{-3.639,57.595}};
   case "uk-loch-lomond-trossachs" -> new double[][]{{-5.392,56.230},{-3.789,56.230},{-4.590,56.663}};
   case "ie-burren" -> new double[][]{{-9.313,53.029},{-8.687,53.029},{-9.000,53.253}};
   case "ie-connemara" -> new double[][]{{-10.189,53.531},{-9.597,53.531},{-9.893,53.717}};
   case "ie-glenveagh" -> new double[][]{{-8.480,54.983},{-7.648,54.983},{-8.064,55.231}};
   case "ie-killarney" -> new double[][]{{-9.861,52.004},{-9.250,52.004},{-9.555,52.227}};
   case "ie-wicklow-mountains" -> new double[][]{{-6.765,53.086},{-5.977,53.086},{-6.371,53.391}};
   case "ie-wild-nephin" -> new double[][]{{-10.115,54.076},{-9.153,54.076},{-9.634,54.394}};
   case "ie-dowth-bru-na-boinne" -> new double[][]{{-6.678,53.703},{-6.220,53.703},{-6.449,53.859}};
   case "ie-mara-ciarrai" -> new double[][]{{-10.921,51.993},{-9.740,51.993},{-10.330,52.411}};
   case "south-west-coast-path" -> new double[][]{{-5.935,50.600},{-1.703,50.600},{-3.819,49.790},{-3.819,51.411}};
   case "west-highland-way" -> new double[][]{{-5.358,56.382},{-4.078,56.382},{-4.718,55.772},{-4.718,56.992}};
   case "kerry-way" -> new double[][]{{-10.446,51.910},{-9.267,51.910},{-9.857,51.587},{-9.857,52.234}};
   case "dingle-way" -> new double[][]{{-10.690,52.206},{-9.480,52.206},{-10.085,51.929},{-10.085,52.483}};
   case "wicklow-way" -> new double[][]{{-6.876,52.986},{-5.975,52.986},{-6.426,52.526},{-6.426,53.447}};
   default -> throw new IllegalArgumentException(args[0]);
  };
  int tiles=0,polygons=0;Set<Integer> resolutions=new TreeSet<>();
  var flagsMethod=TREHeader.class.getDeclaredMethod("getPoiDisplayFlags");flagsMethod.setAccessible(true);
  try(var fs=ImgFS.openFs(args[1])) {
   for(var e:fs.list())if(e.getExt().equals("TRE")) {
    tiles++;
    try(var tc=fs.open(e.getFullName(),"r");var rc=fs.open(e.getName()+".RGN","r");var lc=fs.open(e.getName()+".LBL","r")) {
     var tre=new Reader(tc);var header=tre.header();
     int flags=(int)flagsMethod.invoke(header);
     if((flags&TREHeader.POI_FLAG_TRANSPARENT)==0||header.getDisplayPriority()!=25)
      throw new IllegalStateException("Wrong transparency/priority: "+e.getName());
     var rgn=new RGNFileReader(rc);rgn.setLblFile(new LBLFileReader(lc));
     for(var zoom:tre.getMapLevels())if(zoom.getResolution()>=16) {
      resolutions.add(zoom.getResolution());
      for(var sub:tre.subdivForLevel(zoom.getLevel()))for(var polygon:rgn.shapesForSubdiv(sub,true)) {
       int type=polygon.getType();polygons++;
       if(type==0x4b)throw new IllegalStateException("Automatic rectangular background: "+e.getName());
       if(type!=0x32&&type!=0x54)continue;
       var path=new Path2D.Double(Path2D.WIND_EVEN_ODD);boolean first=true;
       for(var c:polygon.getPoints()) {
        if(first){path.moveTo(c.getLonDegrees(),c.getLatDegrees());first=false;}
        else path.lineTo(c.getLonDegrees(),c.getLatDegrees());
       }
       path.closePath();
       for(var xy:excluded)if(path.contains(xy[0],xy[1]))
        throw new IllegalStateException("Foreign background at "+Arrays.toString(xy)+", resolution "+zoom.getResolution()+", tile "+e.getName());
      }
     }
    }
   }
  }
  if(tiles==0||!resolutions.equals(Set.of(16,18,20,22,23,24)))throw new IllegalStateException("Missing tiles/detail levels");
  System.out.println("PASS: "+args[0]+"; "+tiles+" transparent sections at priority 25; "+polygons+" polygons checked across "+resolutions+"; no rectangular filler or backgrounds at foreign-region reference points.");
 }
}
