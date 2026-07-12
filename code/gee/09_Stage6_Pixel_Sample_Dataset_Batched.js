// ==========================================================
// GeoTwin-Heat — Stage 6 (BATCHED, BEGINNER-SAFE VERSION)
// Pixel-level machine-learning samples, 2021–2025
//
// Why this version exists:
// The earlier all-years calculation triggered:
// "Too many concurrent aggregations."
//
// This script avoids that limit by:
// 1. Using the 33 already verified Stage-5 scene matches.
// 2. Reusing the verified ERA5-Land values from Stage 5.
// 3. Creating one export task per year.
// 4. Avoiding large interactive count/summary calculations.
//
// IMPORTANT:
// Run ONE yearly export task at a time.
// ==========================================================


// ----------------------------------------------------------
// 1. SETTINGS
// ----------------------------------------------------------

var campusCentre = ee.Geometry.Point([72.90, 19.07]);
var studyArea = campusCentre.buffer(5000);

var sampleSpacingMetres = 150;
var sampleScaleMetres = 30;
var spatialBlockSizeMetres = 1000;

var analysisCRS = 'EPSG:32643';
var analysisProjection = ee.Projection(analysisCRS);

var cloudScoreThreshold = 0.60;
var sentinelCloudLimit = 40;

Map.centerObject(studyArea, 12);
Map.addLayer(studyArea, {color: 'red'}, 'Study Area');


// ----------------------------------------------------------
// 2. CREATE THE FIXED 150 m SAMPLE-POINT GRID
// ----------------------------------------------------------

var gridCells = studyArea.coveringGrid(
  analysisProjection,
  sampleSpacingMetres
);

var samplePoints = gridCells.map(function(cell) {
  cell = ee.Feature(cell);

  var centre = cell.geometry().centroid(1);
  var lonLat = centre.coordinates();

  var centreUTM = centre.transform(
    analysisProjection,
    1
  );

  var xy = centreUTM.coordinates();

  var x = ee.Number(xy.get(0));
  var y = ee.Number(xy.get(1));

  var gridColumn = x
    .divide(sampleSpacingMetres)
    .floor();

  var gridRow = y
    .divide(sampleSpacingMetres)
    .floor();

  var blockColumn = x
    .divide(spatialBlockSizeMetres)
    .floor();

  var blockRow = y
    .divide(spatialBlockSizeMetres)
    .floor();

  var cellId = ee.String('C_')
    .cat(gridColumn.format('%.0f'))
    .cat('_R_')
    .cat(gridRow.format('%.0f'));

  var blockId = ee.String('BX_')
    .cat(blockColumn.format('%.0f'))
    .cat('_BY_')
    .cat(blockRow.format('%.0f'));

  return ee.Feature(centre, {
    cell_id: cellId,
    utm_x_m: x,
    utm_y_m: y,
    longitude: lonLat.get(0),
    latitude: lonLat.get(1),
    spatial_block_id: blockId,
    sample_spacing_m: sampleSpacingMetres
  });
})
.filterBounds(studyArea);

Map.addLayer(
  samplePoints,
  {color: 'white'},
  '150 m Sample Points',
  false
);


// ----------------------------------------------------------
// 3. VERIFIED STAGE-5 SCENE RECORDS
// ----------------------------------------------------------
//
// These 33 records come from your accepted refined Stage-5
// inventory. The dates, overlap values and ERA5-Land weather
// values have already been quality checked.
//

var acceptedRecords = [
  {
    "analysis_year": 2021,
    "landsat_scene_id": "1_LC08_148047_20210314",
    "landsat_date": "2021-03-14",
    "sentinel_date": "2021-03-13",
    "time_difference_days": 1.2318484722222225,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.01,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 93.6023622047244,
    "era5_overpass_air_temp_c": 32.17836688006368,
    "era5_overpass_dewpoint_c": 15.76640018812632,
    "era5_overpass_rh_pct": 37.382078513169816,
    "era5_overpass_wind_m_s": 1.783451930309207,
    "era5_overpass_solar_w_m2": 767.0056411089453,
    "era5_24h_air_temp_mean_c": 29.460809162578645,
    "era5_24h_air_temp_max_c": 35.86527217396521,
    "era5_24h_rh_mean_pct": 47.01854646945892,
    "era5_24h_wind_mean_m_s": 3.4558664858861983,
    "era5_48h_precip_mm": 0.0017300247918683,
    "era5_6h_solar_mean_w_m2": 195.74318324263592,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20210314",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2021,
    "landsat_scene_id": "1_LC08_148047_20210330",
    "landsat_date": "2021-03-30",
    "sentinel_date": "2021-03-28",
    "time_difference_days": 2.2317948263888887,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.19,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 82.82917760279965,
    "era5_overpass_air_temp_c": 30.400831815187946,
    "era5_overpass_dewpoint_c": 22.12464356896475,
    "era5_overpass_rh_pct": 61.57980835578607,
    "era5_overpass_wind_m_s": 2.9478881396484264,
    "era5_overpass_solar_w_m2": 851.3477431232402,
    "era5_24h_air_temp_mean_c": 27.78831216986883,
    "era5_24h_air_temp_max_c": 33.99733244243423,
    "era5_24h_rh_mean_pct": 76.70829558584221,
    "era5_24h_wind_mean_m_s": 2.734198687255504,
    "era5_48h_precip_mm": 0.0050893834273474,
    "era5_6h_solar_mean_w_m2": 249.7485342213559,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20210330",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2021,
    "landsat_scene_id": "1_LC08_148047_20210415",
    "landsat_date": "2021-04-15",
    "sentinel_date": "2021-04-17",
    "time_difference_days": 1.7682702662037038,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.43,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 32.7472960057547,
    "era5_overpass_dewpoint_c": 22.20564108805817,
    "era5_overpass_rh_pct": 54.16306126565375,
    "era5_overpass_wind_m_s": 2.6128685909903484,
    "era5_overpass_solar_w_m2": 862.5523435131039,
    "era5_24h_air_temp_mean_c": 29.7619898961534,
    "era5_24h_air_temp_max_c": 34.66883828681814,
    "era5_24h_rh_mean_pct": 71.1777903483891,
    "era5_24h_wind_mean_m_s": 2.265142874081238,
    "era5_48h_precip_mm": 0.4600537275902946,
    "era5_6h_solar_mean_w_m2": 271.278313840156,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20210415",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2022,
    "landsat_scene_id": "1_LC08_148047_20220301",
    "landsat_date": "2022-03-01",
    "sentinel_date": "2022-03-03",
    "time_difference_days": 1.768041423611111,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.01,
    "sentinel_valid_coverage_percent": 99.97423845469612,
    "overlap_coverage_percent": 94.0080927384077,
    "era5_overpass_air_temp_c": 29.89196271096989,
    "era5_overpass_dewpoint_c": 15.170862708733122,
    "era5_overpass_rh_pct": 41.12793254882588,
    "era5_overpass_wind_m_s": 1.5962747581289412,
    "era5_overpass_solar_w_m2": 775.6905728828244,
    "era5_24h_air_temp_mean_c": 25.74165986118728,
    "era5_24h_air_temp_max_c": 32.306223069575815,
    "era5_24h_rh_mean_pct": 57.164956303524136,
    "era5_24h_wind_mean_m_s": 3.029394929556512,
    "era5_48h_precip_mm": 0.0017225740975845,
    "era5_6h_solar_mean_w_m2": 203.7382374918779,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20220301",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2022,
    "landsat_scene_id": "1_LC08_148047_20220317",
    "landsat_date": "2022-03-17",
    "sentinel_date": "2022-03-18",
    "time_difference_days": 0.7681159259259259,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.0,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.03762029746282,
    "era5_overpass_air_temp_c": 34.59536653336496,
    "era5_overpass_dewpoint_c": 15.029828606618567,
    "era5_overpass_rh_pct": 31.22926500877424,
    "era5_overpass_wind_m_s": 1.8612148724053617,
    "era5_overpass_solar_w_m2": 829.0568995018411,
    "era5_24h_air_temp_mean_c": 30.96975591038638,
    "era5_24h_air_temp_max_c": 37.01415958516085,
    "era5_24h_rh_mean_pct": 43.60843995773352,
    "era5_24h_wind_mean_m_s": 3.7378121784497007,
    "era5_48h_precip_mm": 0.0004351138045421976,
    "era5_6h_solar_mean_w_m2": 234.0765063894304,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20220317",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2022,
    "landsat_scene_id": "2_LC09_148047_20220325",
    "landsat_date": "2022-03-25",
    "sentinel_date": "2022-03-23",
    "time_difference_days": 2.231915914351852,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 8.64,
    "sentinel_valid_coverage_percent": 99.71127626583971,
    "overlap_coverage_percent": 87.16426071741033,
    "era5_overpass_air_temp_c": 30.571040543524635,
    "era5_overpass_dewpoint_c": 22.794556996603944,
    "era5_overpass_rh_pct": 63.50758858725829,
    "era5_overpass_wind_m_s": 1.950826167766586,
    "era5_overpass_solar_w_m2": 722.9768870478665,
    "era5_24h_air_temp_mean_c": 27.91498995626649,
    "era5_24h_air_temp_max_c": 33.811730064704435,
    "era5_24h_rh_mean_pct": 68.13170669263985,
    "era5_24h_wind_mean_m_s": 1.998425074965003,
    "era5_48h_precip_mm": 0.0044045919234606,
    "era5_6h_solar_mean_w_m2": 214.11122103097247,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20220325",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2022,
    "landsat_scene_id": "1_LC08_148047_20220402",
    "landsat_date": "2022-04-02",
    "sentinel_date": "2022-04-02",
    "time_difference_days": 0.231759074074074,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 2.9,
    "sentinel_valid_coverage_percent": 97.89192788711584,
    "overlap_coverage_percent": 92.04833770778652,
    "era5_overpass_air_temp_c": 30.026090262786717,
    "era5_overpass_dewpoint_c": 21.43497354905277,
    "era5_overpass_rh_pct": 60.25018873961154,
    "era5_overpass_wind_m_s": 2.463881862196474,
    "era5_overpass_solar_w_m2": 840.4122606671,
    "era5_24h_air_temp_mean_c": 27.283748873586102,
    "era5_24h_air_temp_max_c": 32.72514000608213,
    "era5_24h_rh_mean_pct": 74.08189978121676,
    "era5_24h_wind_mean_m_s": 2.0901271212279307,
    "era5_48h_precip_mm": 0.0119917300238,
    "era5_6h_solar_mean_w_m2": 232.66301440329212,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20220402",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2022,
    "landsat_scene_id": "1_LC08_148047_20220418",
    "landsat_date": "2022-04-18",
    "sentinel_date": "2022-04-17",
    "time_difference_days": 1.2318268171296296,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.6,
    "sentinel_valid_coverage_percent": 99.78904696864385,
    "overlap_coverage_percent": 61.170166229221344,
    "era5_overpass_air_temp_c": 30.854343638875584,
    "era5_overpass_dewpoint_c": 22.08542556613976,
    "era5_overpass_rh_pct": 59.76679679779039,
    "era5_overpass_wind_m_s": 2.4113215622602677,
    "era5_overpass_solar_w_m2": 853.5958641975308,
    "era5_24h_air_temp_mean_c": 28.02460030375403,
    "era5_24h_air_temp_max_c": 32.509800479286625,
    "era5_24h_rh_mean_pct": 73.17112789234459,
    "era5_24h_wind_mean_m_s": 2.4514717020901045,
    "era5_48h_precip_mm": 0.0065574605607561,
    "era5_6h_solar_mean_w_m2": 265.837973792506,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20220418",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2022,
    "landsat_scene_id": "2_LC09_148047_20220426",
    "landsat_date": "2022-04-26",
    "sentinel_date": "2022-04-27",
    "time_difference_days": 0.7682250115740741,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 3.02,
    "sentinel_valid_coverage_percent": 99.90084235392474,
    "overlap_coverage_percent": 93.6482939632546,
    "era5_overpass_air_temp_c": 33.391234899450254,
    "era5_overpass_dewpoint_c": 23.06616156803007,
    "era5_overpass_rh_pct": 54.93634971904181,
    "era5_overpass_wind_m_s": 2.0555786233824414,
    "era5_overpass_solar_w_m2": 874.8930295646526,
    "era5_24h_air_temp_mean_c": 31.001934569806867,
    "era5_24h_air_temp_max_c": 36.82156484503497,
    "era5_24h_rh_mean_pct": 61.40455852103114,
    "era5_24h_wind_mean_m_s": 2.7488458549102925,
    "era5_48h_precip_mm": 0.00044513505329829393,
    "era5_6h_solar_mean_w_m2": 287.80849523500115,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20220426",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2023,
    "landsat_scene_id": "1_LC08_148047_20230304",
    "landsat_date": "2023-03-04",
    "sentinel_date": "2023-03-03",
    "time_difference_days": 1.2319709722222223,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.0,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 93.86154855643044,
    "era5_overpass_air_temp_c": 31.137917942099197,
    "era5_overpass_dewpoint_c": 20.23910530789324,
    "era5_overpass_rh_pct": 52.74691433856135,
    "era5_overpass_wind_m_s": 1.6104293813949242,
    "era5_overpass_solar_w_m2": 773.3853037686808,
    "era5_24h_air_temp_mean_c": 27.77269879986205,
    "era5_24h_air_temp_max_c": 33.81264648437503,
    "era5_24h_rh_mean_pct": 67.55753285054124,
    "era5_24h_wind_mean_m_s": 1.503616138290004,
    "era5_48h_precip_mm": 0.000852346317969932,
    "era5_6h_solar_mean_w_m2": 204.043730236084,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20230304",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2023,
    "landsat_scene_id": "2_LC09_148047_20230312",
    "landsat_date": "2023-03-12",
    "sentinel_date": "2023-03-13",
    "time_difference_days": 0.7679537962962963,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 3.29,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 34.236939987569315,
    "era5_overpass_dewpoint_c": 13.962874705889092,
    "era5_overpass_rh_pct": 29.72717950459129,
    "era5_overpass_wind_m_s": 3.1801672740358016,
    "era5_overpass_solar_w_m2": 742.0435114793157,
    "era5_24h_air_temp_mean_c": 29.2189801511709,
    "era5_24h_air_temp_max_c": 35.789100388197895,
    "era5_24h_rh_mean_pct": 46.603145862540686,
    "era5_24h_wind_mean_m_s": 2.825002959518449,
    "era5_48h_precip_mm": 0.001744197447806,
    "era5_6h_solar_mean_w_m2": 202.36124810483005,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20230312",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2023,
    "landsat_scene_id": "2_LC09_148047_20230328",
    "landsat_date": "2023-03-28",
    "sentinel_date": "2023-04-02",
    "time_difference_days": 4.768068865740741,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 1.91,
    "sentinel_valid_coverage_percent": 98.86843627420004,
    "overlap_coverage_percent": 70.02952755905511,
    "era5_overpass_air_temp_c": 29.0255210474918,
    "era5_overpass_dewpoint_c": 19.212622950741675,
    "era5_overpass_rh_pct": 55.87194190999617,
    "era5_overpass_wind_m_s": 1.320103090104677,
    "era5_overpass_solar_w_m2": 839.9265323803337,
    "era5_24h_air_temp_mean_c": 25.680039528145915,
    "era5_24h_air_temp_max_c": 30.624163764819787,
    "era5_24h_rh_mean_pct": 73.8147448111367,
    "era5_24h_wind_mean_m_s": 2.426024959547445,
    "era5_48h_precip_mm": 0.0065851541661585,
    "era5_6h_solar_mean_w_m2": 242.6010028156812,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20230328",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2023,
    "landsat_scene_id": "1_LC08_148047_20230405",
    "landsat_date": "2023-04-05",
    "sentinel_date": "2023-04-02",
    "time_difference_days": 3.2317363194444444,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 2.71,
    "sentinel_valid_coverage_percent": 98.86843627420004,
    "overlap_coverage_percent": 92.98884514435696,
    "era5_overpass_air_temp_c": 30.81545466670286,
    "era5_overpass_dewpoint_c": 20.09033618949313,
    "era5_overpass_rh_pct": 53.13903899964667,
    "era5_overpass_wind_m_s": 2.4879758869575386,
    "era5_overpass_solar_w_m2": 833.9734454191033,
    "era5_24h_air_temp_mean_c": 27.424475201017465,
    "era5_24h_air_temp_max_c": 32.560191514756966,
    "era5_24h_rh_mean_pct": 73.53351634113469,
    "era5_24h_wind_mean_m_s": 2.3971086546519977,
    "era5_48h_precip_mm": 0.0021397282179541,
    "era5_6h_solar_mean_w_m2": 254.7186265432099,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20230405",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2023,
    "landsat_scene_id": "1_LC08_148047_20230421",
    "landsat_date": "2023-04-21",
    "sentinel_date": "2023-04-17",
    "time_difference_days": 4.231606238425926,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.13,
    "sentinel_valid_coverage_percent": 99.75161981791936,
    "overlap_coverage_percent": 93.80139982502187,
    "era5_overpass_air_temp_c": 32.01410800866916,
    "era5_overpass_dewpoint_c": 21.132159935428877,
    "era5_overpass_rh_pct": 52.84595310832268,
    "era5_overpass_wind_m_s": 2.810746307081724,
    "era5_overpass_solar_w_m2": 880.4876196664502,
    "era5_24h_air_temp_mean_c": 29.84375819974013,
    "era5_24h_air_temp_max_c": 35.36573957476702,
    "era5_24h_rh_mean_pct": 61.25564078608469,
    "era5_24h_wind_mean_m_s": 2.579075617490576,
    "era5_48h_precip_mm": 0.0048679970402924,
    "era5_6h_solar_mean_w_m2": 285.4149431448993,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20230421",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2023,
    "landsat_scene_id": "1_LC08_148047_20230523",
    "landsat_date": "2023-05-23",
    "sentinel_date": "2023-05-22",
    "time_difference_days": 1.231457199074074,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 4.08,
    "sentinel_valid_coverage_percent": 81.6101451881808,
    "overlap_coverage_percent": 67.01771653543307,
    "era5_overpass_air_temp_c": 32.948744323611514,
    "era5_overpass_dewpoint_c": 22.74857444242662,
    "era5_overpass_rh_pct": 55.26560337832886,
    "era5_overpass_wind_m_s": 3.6037297328162494,
    "era5_overpass_solar_w_m2": 838.573509313407,
    "era5_24h_air_temp_mean_c": 29.77073601170592,
    "era5_24h_air_temp_max_c": 33.50996921829316,
    "era5_24h_rh_mean_pct": 71.06919816288539,
    "era5_24h_wind_mean_m_s": 3.1444193776368983,
    "era5_48h_precip_mm": 0.0208009404695977,
    "era5_6h_solar_mean_w_m2": 273.69565843621405,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20230523",
    "dataset_split": "train"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "1_LC08_148047_20240306",
    "landsat_date": "2024-03-06",
    "sentinel_date": "2024-03-07",
    "time_difference_days": 0.7681407291666666,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.0,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 29.10061121414514,
    "era5_overpass_dewpoint_c": 9.947726297657416,
    "era5_overpass_rh_pct": 30.54786580754575,
    "era5_overpass_wind_m_s": 3.5130673698325245,
    "era5_overpass_solar_w_m2": 810.8969834307992,
    "era5_24h_air_temp_mean_c": 25.077931976318386,
    "era5_24h_air_temp_max_c": 31.23909983495525,
    "era5_24h_rh_mean_pct": 47.6122416603105,
    "era5_24h_wind_mean_m_s": 3.244350987040762,
    "era5_48h_precip_mm": 0.0043449382474136,
    "era5_6h_solar_mean_w_m2": 218.4765226337449,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20240306",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "2_LC09_148047_20240314",
    "landsat_date": "2024-03-14",
    "sentinel_date": "2024-03-12",
    "time_difference_days": 2.2320536921296297,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 0.26,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 28.886840933340583,
    "era5_overpass_dewpoint_c": 19.000296871192763,
    "era5_overpass_rh_pct": 55.82005530147736,
    "era5_overpass_wind_m_s": 2.2849369043363987,
    "era5_overpass_solar_w_m2": 819.6911278969027,
    "era5_24h_air_temp_mean_c": 25.934800318667783,
    "era5_24h_air_temp_max_c": 31.94068503575021,
    "era5_24h_rh_mean_pct": 69.46251596601172,
    "era5_24h_wind_mean_m_s": 2.6743599796893074,
    "era5_48h_precip_mm": 0.0025886192656399,
    "era5_6h_solar_mean_w_m2": 221.0126310374702,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20240314",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "1_LC08_148047_20240322",
    "landsat_date": "2024-03-22",
    "sentinel_date": "2024-03-22",
    "time_difference_days": 0.2317574074074074,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 1.2,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 31.01624932540093,
    "era5_overpass_dewpoint_c": 20.05210602223062,
    "era5_overpass_rh_pct": 52.38387978439417,
    "era5_overpass_wind_m_s": 2.547198979024501,
    "era5_overpass_solar_w_m2": 831.1678876976392,
    "era5_24h_air_temp_mean_c": 28.210945997182414,
    "era5_24h_air_temp_max_c": 36.34344701934282,
    "era5_24h_rh_mean_pct": 57.65171453465595,
    "era5_24h_wind_mean_m_s": 2.121812926207019,
    "era5_48h_precip_mm": 0.0008523463748133508,
    "era5_6h_solar_mean_w_m2": 242.5654090859866,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20240322",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "2_LC09_148047_20240330",
    "landsat_date": "2024-03-30",
    "sentinel_date": "2024-03-27",
    "time_difference_days": 3.2319518402777776,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 19.8,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 77.05708661417323,
    "era5_overpass_air_temp_c": 31.918184865613217,
    "era5_overpass_dewpoint_c": 20.676400072718717,
    "era5_overpass_rh_pct": 51.653214386152335,
    "era5_overpass_wind_m_s": 2.779789046409904,
    "era5_overpass_solar_w_m2": 763.9536944985922,
    "era5_24h_air_temp_mean_c": 28.542226428502275,
    "era5_24h_air_temp_max_c": 33.49796126516244,
    "era5_24h_rh_mean_pct": 70.80556662570574,
    "era5_24h_wind_mean_m_s": 2.128396515175196,
    "era5_48h_precip_mm": 0.0,
    "era5_6h_solar_mean_w_m2": 206.9822241173922,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20240330",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "1_LC08_148047_20240407",
    "landsat_date": "2024-04-07",
    "sentinel_date": "2024-04-06",
    "time_difference_days": 1.2316700694444445,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.1,
    "sentinel_valid_coverage_percent": 87.79194392732327,
    "overlap_coverage_percent": 82.56780402449694,
    "era5_overpass_air_temp_c": 33.76425664057744,
    "era5_overpass_dewpoint_c": 16.695983821281473,
    "era5_overpass_rh_pct": 36.44046921187696,
    "era5_overpass_wind_m_s": 3.3564418140385017,
    "era5_overpass_solar_w_m2": 848.9510017327268,
    "era5_24h_air_temp_mean_c": 30.39013487981312,
    "era5_24h_air_temp_max_c": 36.39469361779288,
    "era5_24h_rh_mean_pct": 51.74485812640564,
    "era5_24h_wind_mean_m_s": 3.8763192408061258,
    "era5_48h_precip_mm": 0.0017225740975845,
    "era5_6h_solar_mean_w_m2": 255.33946502057617,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20240407",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "2_LC09_148047_20240415",
    "landsat_date": "2024-04-15",
    "sentinel_date": "2024-04-16",
    "time_difference_days": 0.7681335069444445,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 0.04,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 34.67608442696913,
    "era5_overpass_dewpoint_c": 22.39827220537511,
    "era5_overpass_rh_pct": 49.332586791508376,
    "era5_overpass_wind_m_s": 1.9157253888042165,
    "era5_overpass_solar_w_m2": 849.6808062594761,
    "era5_24h_air_temp_mean_c": 28.741650569834,
    "era5_24h_air_temp_max_c": 33.40053175541395,
    "era5_24h_rh_mean_pct": 73.93073741430278,
    "era5_24h_wind_mean_m_s": 3.019861634776073,
    "era5_48h_precip_mm": 0.0025808810910632,
    "era5_6h_solar_mean_w_m2": 270.30261235650863,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20240415",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "1_LC08_148047_20240423",
    "landsat_date": "2024-04-23",
    "sentinel_date": "2024-04-26",
    "time_difference_days": 2.768429212962963,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 2.13,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 78.84514435695537,
    "era5_overpass_air_temp_c": 33.343164181476936,
    "era5_overpass_dewpoint_c": 20.093595829716463,
    "era5_overpass_rh_pct": 46.216055561187474,
    "era5_overpass_wind_m_s": 3.143325204075342,
    "era5_overpass_solar_w_m2": 874.3529034004765,
    "era5_24h_air_temp_mean_c": 29.83633949473125,
    "era5_24h_air_temp_max_c": 35.033209603292924,
    "era5_24h_rh_mean_pct": 62.92527556922243,
    "era5_24h_wind_mean_m_s": 3.134466079841257,
    "era5_48h_precip_mm": 0.0519592445215765,
    "era5_6h_solar_mean_w_m2": 283.5445532813516,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20240423",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "2_LC09_148047_20240501",
    "landsat_date": "2024-05-01",
    "sentinel_date": "2024-05-01",
    "time_difference_days": 0.231671574074074,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 1.29,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 33.64015658194561,
    "era5_overpass_dewpoint_c": 20.136320201137632,
    "era5_overpass_rh_pct": 45.3421399569168,
    "era5_overpass_wind_m_s": 2.9627729787383505,
    "era5_overpass_solar_w_m2": 884.033255902101,
    "era5_24h_air_temp_mean_c": 31.54417861655909,
    "era5_24h_air_temp_max_c": 38.00567114757518,
    "era5_24h_rh_mean_pct": 56.22495681929206,
    "era5_24h_wind_mean_m_s": 3.3750117553486847,
    "era5_48h_precip_mm": 0.0017126048419413,
    "era5_6h_solar_mean_w_m2": 296.00017570933505,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20240501",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "1_LC08_148047_20240509",
    "landsat_date": "2024-05-09",
    "sentinel_date": "2024-05-11",
    "time_difference_days": 1.768557303240741,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 5.32,
    "sentinel_valid_coverage_percent": 99.99465326418222,
    "overlap_coverage_percent": 61.335301837270336,
    "era5_overpass_air_temp_c": 32.37414220025435,
    "era5_overpass_dewpoint_c": 23.07210455405552,
    "era5_overpass_rh_pct": 58.171563822538495,
    "era5_overpass_wind_m_s": 2.8612542834718,
    "era5_overpass_solar_w_m2": 830.4145771063461,
    "era5_24h_air_temp_mean_c": 29.689140023869168,
    "era5_24h_air_temp_max_c": 33.74964035658811,
    "era5_24h_rh_mean_pct": 74.09340719436184,
    "era5_24h_wind_mean_m_s": 2.675516377610818,
    "era5_48h_precip_mm": 0.0791850449882316,
    "era5_6h_solar_mean_w_m2": 276.3281616850769,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20240509",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2024,
    "landsat_scene_id": "2_LC09_148047_20240517",
    "landsat_date": "2024-05-17",
    "sentinel_date": "2024-05-16",
    "time_difference_days": 1.231574664351852,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 4.07,
    "sentinel_valid_coverage_percent": 99.4580354148338,
    "overlap_coverage_percent": 93.51268591426071,
    "era5_overpass_air_temp_c": 33.968316709879105,
    "era5_overpass_dewpoint_c": 24.41390223214968,
    "era5_overpass_rh_pct": 57.96417635432999,
    "era5_overpass_wind_m_s": 3.0738191227848715,
    "era5_overpass_solar_w_m2": 813.3570879358891,
    "era5_24h_air_temp_mean_c": 31.956855221426768,
    "era5_24h_air_temp_max_c": 36.41861127886858,
    "era5_24h_rh_mean_pct": 73.03253273371323,
    "era5_24h_wind_mean_m_s": 2.5418437556515423,
    "era5_48h_precip_mm": 0.126669032929843,
    "era5_6h_solar_mean_w_m2": 268.176041802036,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20240517",
    "dataset_split": "validation"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "2_LC09_148047_20250301",
    "landsat_date": "2025-03-01",
    "sentinel_date": "2025-03-02",
    "time_difference_days": 0.7680163425925925,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 0.01,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.03762029746282,
    "era5_overpass_air_temp_c": 31.650834878843447,
    "era5_overpass_dewpoint_c": 16.010788463570243,
    "era5_overpass_rh_pct": 39.11503384237181,
    "era5_overpass_wind_m_s": 2.3914850538990238,
    "era5_overpass_solar_w_m2": 762.3701846437081,
    "era5_24h_air_temp_mean_c": 28.402505693937623,
    "era5_24h_air_temp_max_c": 33.756863117775744,
    "era5_24h_rh_mean_pct": 53.4653927624151,
    "era5_24h_wind_mean_m_s": 3.0690203667320723,
    "era5_48h_precip_mm": 0.0025719772906995,
    "era5_6h_solar_mean_w_m2": 199.81665096382932,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20250301",
    "dataset_split": "test"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "1_LC08_148047_20250309",
    "landsat_date": "2025-03-09",
    "sentinel_date": "2025-03-07",
    "time_difference_days": 2.2318419791666666,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 1.49,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 32.21015382287101,
    "era5_overpass_dewpoint_c": 14.8262631540875,
    "era5_overpass_rh_pct": 35.44561692055208,
    "era5_overpass_wind_m_s": 1.7597691875280077,
    "era5_overpass_solar_w_m2": 809.3154445527399,
    "era5_24h_air_temp_mean_c": 27.55173058314632,
    "era5_24h_air_temp_max_c": 34.67120063290962,
    "era5_24h_rh_mean_pct": 61.1538666504449,
    "era5_24h_wind_mean_m_s": 2.123499531881284,
    "era5_48h_precip_mm": 0.0034646730568965,
    "era5_6h_solar_mean_w_m2": 220.2139928525017,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20250309",
    "dataset_split": "test"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "2_LC09_148047_20250317",
    "landsat_date": "2025-03-17",
    "sentinel_date": "2025-03-17",
    "time_difference_days": 0.2319144907407407,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 0.4,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 32.24655091283849,
    "era5_overpass_dewpoint_c": 16.3749277453209,
    "era5_overpass_rh_pct": 38.84857426143553,
    "era5_overpass_wind_m_s": 3.027077138625325,
    "era5_overpass_solar_w_m2": 817.2683993935455,
    "era5_24h_air_temp_mean_c": 29.109511869553263,
    "era5_24h_air_temp_max_c": 34.618513461999754,
    "era5_24h_rh_mean_pct": 55.99582061762472,
    "era5_24h_wind_mean_m_s": 3.6052435106402463,
    "era5_48h_precip_mm": 0.0034387032883387,
    "era5_6h_solar_mean_w_m2": 229.7323289609053,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20250317",
    "dataset_split": "test"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "1_LC08_148047_20250325",
    "landsat_date": "2025-03-25",
    "sentinel_date": "2025-03-27",
    "time_difference_days": 1.7682790046296295,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 0.25,
    "sentinel_valid_coverage_percent": 89.99577121803503,
    "overlap_coverage_percent": 84.61286089238845,
    "era5_overpass_air_temp_c": 32.51358599746439,
    "era5_overpass_dewpoint_c": 19.27734326814353,
    "era5_overpass_rh_pct": 45.88951338715648,
    "era5_overpass_wind_m_s": 2.898840515886651,
    "era5_overpass_solar_w_m2": 841.9358333333332,
    "era5_24h_air_temp_mean_c": 28.635053085862573,
    "era5_24h_air_temp_max_c": 33.99062214455412,
    "era5_24h_rh_mean_pct": 66.55230189905342,
    "era5_24h_wind_mean_m_s": 2.373499055027097,
    "era5_48h_precip_mm": 0.0026300762812901,
    "era5_6h_solar_mean_w_m2": 246.14166233484943,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20250325",
    "dataset_split": "test"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "2_LC09_148047_20250402",
    "landsat_date": "2025-04-02",
    "sentinel_date": "2025-04-03",
    "time_difference_days": 0.7681941666666666,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 15.46,
    "sentinel_valid_coverage_percent": 95.34153490203322,
    "overlap_coverage_percent": 89.0080927384077,
    "era5_overpass_air_temp_c": 34.253127123737926,
    "era5_overpass_dewpoint_c": 19.978072668004945,
    "era5_overpass_rh_pct": 43.43003159748629,
    "era5_overpass_wind_m_s": 1.4847803830802664,
    "era5_overpass_solar_w_m2": 810.881237275287,
    "era5_24h_air_temp_mean_c": 30.327326770507355,
    "era5_24h_air_temp_max_c": 36.09194657175167,
    "era5_24h_rh_mean_pct": 56.60191816202919,
    "era5_24h_wind_mean_m_s": 2.0559786402313343,
    "era5_48h_precip_mm": 0.0502710975545288,
    "era5_6h_solar_mean_w_m2": 234.3660897227637,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20250402",
    "dataset_split": "test"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "2_LC09_148047_20250418",
    "landsat_date": "2025-04-18",
    "sentinel_date": "2025-04-16",
    "time_difference_days": 2.231831712962963,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 1.35,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 90.22419072615922,
    "era5_overpass_air_temp_c": 32.11620206777118,
    "era5_overpass_dewpoint_c": 22.658009751823705,
    "era5_overpass_rh_pct": 57.57722743836538,
    "era5_overpass_wind_m_s": 3.343501219862229,
    "era5_overpass_solar_w_m2": 866.8058095083389,
    "era5_24h_air_temp_mean_c": 29.19166165773866,
    "era5_24h_air_temp_max_c": 33.3837829589844,
    "era5_24h_rh_mean_pct": 72.28046839213627,
    "era5_24h_wind_mean_m_s": 2.455852040261174,
    "era5_48h_precip_mm": 0.0051922249499565,
    "era5_6h_solar_mean_w_m2": 279.07930203595413,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20250418",
    "dataset_split": "test"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "1_LC08_148047_20250426",
    "landsat_date": "2025-04-26",
    "sentinel_date": "2025-04-26",
    "time_difference_days": 0.2315320949074074,
    "landsat_satellite": "LANDSAT_8",
    "landsat_cloud_cover": 7.82,
    "sentinel_valid_coverage_percent": 100.0,
    "overlap_coverage_percent": 94.0398075240595,
    "era5_overpass_air_temp_c": 32.30852140608822,
    "era5_overpass_dewpoint_c": 22.5717336732742,
    "era5_overpass_rh_pct": 56.73303722508079,
    "era5_overpass_wind_m_s": 2.396515172397256,
    "era5_overpass_solar_w_m2": 817.071218865064,
    "era5_24h_air_temp_mean_c": 29.368204174078954,
    "era5_24h_air_temp_max_c": 32.780942914639326,
    "era5_24h_rh_mean_pct": 69.6543003626363,
    "era5_24h_wind_mean_m_s": 2.5232496345490536,
    "era5_48h_precip_mm": 0.0029026195024979,
    "era5_6h_solar_mean_w_m2": 267.48084416287634,
    "landsat_asset_id": "LANDSAT/LC08/C02/T1_L2/LC08_148047_20250426",
    "dataset_split": "test"
  },
  {
    "analysis_year": 2025,
    "landsat_scene_id": "2_LC09_148047_20250504",
    "landsat_date": "2025-05-04",
    "sentinel_date": "2025-05-01",
    "time_difference_days": 3.231740162037037,
    "landsat_satellite": "LANDSAT_9",
    "landsat_cloud_cover": 12.44,
    "sentinel_valid_coverage_percent": 99.28207919973948,
    "overlap_coverage_percent": 75.12685914260717,
    "era5_overpass_air_temp_c": 32.00768515901029,
    "era5_overpass_dewpoint_c": 22.33948669433596,
    "era5_overpass_rh_pct": 56.80215607706915,
    "era5_overpass_wind_m_s": 3.78446243140484,
    "era5_overpass_solar_w_m2": 826.9527003465454,
    "era5_24h_air_temp_mean_c": 29.572078066820318,
    "era5_24h_air_temp_max_c": 33.55561173645379,
    "era5_24h_rh_mean_pct": 70.14334751947165,
    "era5_24h_wind_mean_m_s": 3.4130362466288324,
    "era5_48h_precip_mm": 0.013124280403392,
    "era5_6h_solar_mean_w_m2": 266.5155257743123,
    "landsat_asset_id": "LANDSAT/LC09/C02/T1_L2/LC09_148047_20250504",
    "dataset_split": "test"
  }
];


// ----------------------------------------------------------
// 4. LANDSAT PROCESSING
// ----------------------------------------------------------

function prepareLandsat(image) {
  var qaPixel = image.select('QA_PIXEL');

  var clearMask = qaPixel
    .bitwiseAnd(parseInt('111111', 2))
    .eq(0);

  var saturationMask = image
    .select('QA_RADSAT')
    .eq(0);

  var lstCelsius = image
    .select('ST_B10')
    .multiply(0.00341802)
    .add(149.0)
    .subtract(273.15)
    .rename('LST_C');

  return image
    .addBands(lstCelsius)
    .updateMask(clearMask)
    .updateMask(saturationMask);
}


// ----------------------------------------------------------
// 5. SENTINEL-2 PROCESSING
// ----------------------------------------------------------

function prepareSentinel(image) {
  var cloudMask = image
    .select('cs_cdf')
    .gte(cloudScoreThreshold);

  var scl = image.select('SCL');

  var sclMask = scl.neq(0)
    .and(scl.neq(1))
    .and(scl.neq(3))
    .and(scl.neq(8))
    .and(scl.neq(9))
    .and(scl.neq(10))
    .and(scl.neq(11));

  var clearImage = image
    .updateMask(cloudMask)
    .updateMask(sclMask);

  var reflectance = clearImage
    .select([
      'B2',
      'B3',
      'B4',
      'B8',
      'B11',
      'B12'
    ])
    .multiply(0.0001);

  var ndvi = reflectance
    .normalizedDifference(['B8', 'B4'])
    .rename('NDVI');

  var ndbi = reflectance
    .normalizedDifference(['B11', 'B8'])
    .rename('NDBI');

  var ndwi = reflectance
    .normalizedDifference(['B3', 'B8'])
    .rename('NDWI');

  return reflectance
    .addBands(ndvi)
    .addBands(ndbi)
    .addBands(ndwi);
}


// ----------------------------------------------------------
// 6. BUILD ONE VERIFIED MULTI-SOURCE IMAGE
// ----------------------------------------------------------

function buildIntegratedImage(record) {
  var landsatImage = prepareLandsat(
    ee.Image(record.landsat_asset_id)
  );

  var sentinelDate = ee.Date(record.sentinel_date);

  var sentinelRaw = ee.ImageCollection(
      'COPERNICUS/S2_SR_HARMONIZED'
    )
    .filterBounds(studyArea)
    .filterDate(
      sentinelDate,
      sentinelDate.advance(1, 'day')
    )
    .filter(
      ee.Filter.lt(
        'CLOUDY_PIXEL_PERCENTAGE',
        sentinelCloudLimit
      )
    );

  var cloudScore = ee.ImageCollection(
    'GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED'
  );

  var sentinelMosaic = sentinelRaw
    .linkCollection(cloudScore, ['cs_cdf'])
    .map(prepareSentinel)
    .mosaic()
    .clip(studyArea);

  var stackedImage = landsatImage
    .select('LST_C')
    .addBands(
      sentinelMosaic.select([
        'NDVI',
        'NDBI',
        'NDWI'
      ])
    )
    .clip(studyArea);

  var commonMask = stackedImage
    .mask()
    .reduce(ee.Reducer.min());

  return stackedImage.updateMask(commonMask);
}


// ----------------------------------------------------------
// 7. SAMPLE ONE VERIFIED SCENE
// ----------------------------------------------------------

function sampleRecord(record) {
  var image = buildIntegratedImage(record);

  var acquisitionTime = ee.Date(record.landsat_date);
  var month = ee.Number(acquisitionTime.get('month'));

  var dayOfYear = ee.Number(
    acquisitionTime.getRelative('day', 'year')
  ).add(1);

  var samples = image
    .select([
      'LST_C',
      'NDVI',
      'NDBI',
      'NDWI'
    ])
    .sampleRegions({
      collection: samplePoints,

      properties: [
        'cell_id',
        'utm_x_m',
        'utm_y_m',
        'longitude',
        'latitude',
        'spatial_block_id',
        'sample_spacing_m'
      ],

      scale: sampleScaleMetres,
      projection: analysisProjection,
      tileScale: 8,
      geometries: false
    });

  return samples.map(function(feature) {
    return ee.Feature(feature).set({
      analysis_year: record.analysis_year,
      dataset_split: record.dataset_split,

      landsat_scene_id:
        record.landsat_scene_id,

      landsat_date:
        record.landsat_date,

      sentinel_date:
        record.sentinel_date,

      time_difference_days:
        record.time_difference_days,

      landsat_satellite:
        record.landsat_satellite,

      landsat_cloud_cover:
        record.landsat_cloud_cover,

      sentinel_valid_coverage_percent:
        record.sentinel_valid_coverage_percent,

      overlap_coverage_percent:
        record.overlap_coverage_percent,

      month: month,
      day_of_year: dayOfYear,

      era5_overpass_air_temp_c:
        record.era5_overpass_air_temp_c,

      era5_overpass_dewpoint_c:
        record.era5_overpass_dewpoint_c,

      era5_overpass_rh_pct:
        record.era5_overpass_rh_pct,

      era5_overpass_wind_m_s:
        record.era5_overpass_wind_m_s,

      era5_overpass_solar_w_m2:
        record.era5_overpass_solar_w_m2,

      era5_24h_air_temp_mean_c:
        record.era5_24h_air_temp_mean_c,

      era5_24h_air_temp_max_c:
        record.era5_24h_air_temp_max_c,

      era5_24h_rh_mean_pct:
        record.era5_24h_rh_mean_pct,

      era5_24h_wind_mean_m_s:
        record.era5_24h_wind_mean_m_s,

      era5_48h_precip_mm:
        record.era5_48h_precip_mm,

      era5_6h_solar_mean_w_m2:
        record.era5_6h_solar_mean_w_m2
    });
  });
}


// ----------------------------------------------------------
// 8. CREATE ONE EXPORT TASK PER YEAR
// ----------------------------------------------------------
//
// This is the key fix. Each yearly task contains only 3–10
// scenes, instead of asking Earth Engine to process all 33
// scenes and many reductions in one interactive request.
//

var exportYears = [2021, 2022, 2023, 2024, 2025];

exportYears.forEach(function(year) {
  var yearRecords = acceptedRecords.filter(function(record) {
    return record.analysis_year === year;
  });

  var yearlyCollections = yearRecords.map(function(record) {
    return sampleRecord(record);
  });

  var yearlySamples = ee.FeatureCollection(
    yearlyCollections
  ).flatten();

  Export.table.toDrive({
    collection: yearlySamples,

    description:
      'GeoTwin_Stage6_Pixel_Samples_' + year,

    folder:
      'GeoTwin_Heat_Stage6_Batched',

    fileNamePrefix:
      'geotwin_stage6_pixel_samples_' + year,

    fileFormat:
      'CSV',

    selectors: [
      'cell_id',
      'utm_x_m',
      'utm_y_m',
      'longitude',
      'latitude',
      'spatial_block_id',
      'sample_spacing_m',

      'analysis_year',
      'dataset_split',

      'landsat_scene_id',
      'landsat_date',
      'sentinel_date',
      'time_difference_days',

      'landsat_satellite',
      'landsat_cloud_cover',
      'sentinel_valid_coverage_percent',
      'overlap_coverage_percent',

      'month',
      'day_of_year',

      'LST_C',
      'NDVI',
      'NDBI',
      'NDWI',

      'era5_overpass_air_temp_c',
      'era5_overpass_dewpoint_c',
      'era5_overpass_rh_pct',
      'era5_overpass_wind_m_s',
      'era5_overpass_solar_w_m2',

      'era5_24h_air_temp_mean_c',
      'era5_24h_air_temp_max_c',
      'era5_24h_rh_mean_pct',
      'era5_24h_wind_mean_m_s',

      'era5_48h_precip_mm',
      'era5_6h_solar_mean_w_m2'
    ]
  });

  print(
    'Created export task for ' + year +
    ' using ' + yearRecords.length +
    ' accepted scenes.'
  );
});


// ----------------------------------------------------------
// 9. FINAL INSTRUCTIONS
// ----------------------------------------------------------

print(
  'Five yearly export tasks have been created.'
);

print(
  'Open Tasks and run ONE task at a time, starting with 2021.'
);

print(
  'Do not print yearlySamples.size() in this script.'
);
