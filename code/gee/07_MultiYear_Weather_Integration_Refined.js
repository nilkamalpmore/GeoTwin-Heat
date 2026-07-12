// ==========================================================
// GeoTwin-Heat — Stage 5
// Complete multi-year workflow: March-May, 2021-2025
// Study area: 5 km around Somaiya Vidyavihar, Mumbai
//
// Outputs created in the Tasks tab:
// 1) One combined scene-level inventory CSV (2021-2025)
// 2) One yearly quality-summary CSV
// ==========================================================


// ----------------------------------------------------------
// 1. STUDY SETTINGS
// ----------------------------------------------------------

var campusCentre = ee.Geometry.Point([72.90, 19.07]);
var studyArea = campusCentre.buffer(5000);

var years = ee.List.sequence(2021, 2025);

// Catalogue filters. Pixel-level masks are applied later.
var landsatCloudLimit = 50;
var sentinelCloudLimit = 40;
var cloudScoreThreshold = 0.60;
var minimumSentinelCoverage = 80;
var maximumMatchDays = 7;
var minimumFinalOverlapCoverage = 60;

Map.centerObject(studyArea, 12);
Map.addLayer(studyArea, {color: 'red'}, 'Study Area');

print('Years to process:', years);
print('Study area:', studyArea);


// ----------------------------------------------------------
// 2. PIXEL COUNTS USED FOR COVERAGE CALCULATION
// ----------------------------------------------------------

var totalPixelCount20 = ee.Number(
  ee.Image.constant(1)
    .rename('constant')
    .clip(studyArea)
    .reduceRegion({
      reducer: ee.Reducer.count(),
      geometry: studyArea,
      scale: 20,
      bestEffort: true,
      maxPixels: 1e9
    })
    .get('constant')
);

var totalPixelCount30 = ee.Number(
  ee.Image.constant(1)
    .rename('constant')
    .clip(studyArea)
    .reduceRegion({
      reducer: ee.Reducer.count(),
      geometry: studyArea,
      scale: 30,
      bestEffort: true,
      maxPixels: 1e9
    })
    .get('constant')
);


// ----------------------------------------------------------
// 3. LANDSAT PROCESSING FUNCTION
// ----------------------------------------------------------

function prepareLandsat(image) {
  var qaPixel = image.select('QA_PIXEL');

  // Remove fill, dilated cloud, cirrus, cloud,
  // cloud shadow and snow (bits 0-5 must all be zero).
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
    .updateMask(saturationMask)
    .copyProperties(image, [
      'system:time_start',
      'system:index',
      'CLOUD_COVER',
      'SPACECRAFT_ID'
    ]);
}


// ----------------------------------------------------------
// 4. SENTINEL-2 PROCESSING FUNCTION
// ----------------------------------------------------------

function prepareSentinel(image) {
  var qualityBand = 'cs_cdf';

  var cloudMask = image
    .select(qualityBand)
    .gte(cloudScoreThreshold);

  var scl = image.select('SCL');

  // Remove no-data, defective, cloud-shadow, cloud,
  // cirrus and snow/ice classes.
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
    .select(['B2', 'B3', 'B4', 'B8', 'B11', 'B12'])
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
    .addBands(ndwi)
    .copyProperties(image, [
      'system:time_start',
      'system:index',
      'CLOUDY_PIXEL_PERCENTAGE',
      'SPACECRAFT_NAME'
    ]);
}


// ----------------------------------------------------------
// 5. ERA5-LAND PROCESSING FUNCTION
// ----------------------------------------------------------

function prepareERA5(image) {
  var airTemperatureC = image
    .select('temperature_2m')
    .subtract(273.15)
    .rename('air_temp_c');

  var dewpointC = image
    .select('dewpoint_temperature_2m')
    .subtract(273.15)
    .rename('dewpoint_c');

  var relativeHumidity = airTemperatureC
    .expression(
      '100 * exp((a * td) / (b + td)) / exp((a * t) / (b + t))',
      {
        a: 17.625,
        b: 243.04,
        td: dewpointC,
        t: airTemperatureC
      }
    )
    .clamp(0, 100)
    .rename('relative_humidity_pct');

  var windSpeed = image
    .select('u_component_of_wind_10m')
    .pow(2)
    .add(image.select('v_component_of_wind_10m').pow(2))
    .sqrt()
    .rename('wind_speed_m_s');

  var precipitationMm = image
    .select('total_precipitation_hourly')
    .multiply(1000)
    .max(0)
    .rename('precipitation_mm');

  var solarRadiation = image
    .select('surface_solar_radiation_downwards_hourly')
    .divide(3600)
    .max(0)
    .rename('solar_radiation_w_m2');

  return ee.Image.cat([
      airTemperatureC,
      dewpointC,
      relativeHumidity,
      windSpeed,
      precipitationMm,
      solarRadiation
    ])
    .copyProperties(image, ['system:time_start']);
}


// ----------------------------------------------------------
// 6. HELPER: ERA5 REGIONAL MEAN
// ----------------------------------------------------------

function regionalMean(image) {
  return image.reduceRegion({
    reducer: ee.Reducer.mean(),
    geometry: studyArea,
    scale: 11132,
    bestEffort: true,
    maxPixels: 1e8
  });
}


// ----------------------------------------------------------
// 7. COMPLETE PROCESSING FOR ONE YEAR
// ----------------------------------------------------------

function processYear(yearValue) {
  var year = ee.Number(yearValue).toInt();
  var startDate = ee.Date.fromYMD(year, 3, 1);
  var endDate = ee.Date.fromYMD(year, 6, 1);

  // ---------------- LANDSAT ----------------

  var landsat8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
    .filterBounds(studyArea)
    .filterDate(startDate, endDate)
    .filter(ee.Filter.lt('CLOUD_COVER', landsatCloudLimit))
    .filter(ee.Filter.eq('PROCESSING_LEVEL', 'L2SP'))
    .map(prepareLandsat);

  var landsat9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')
    .filterBounds(studyArea)
    .filterDate(startDate, endDate)
    .filter(ee.Filter.lt('CLOUD_COVER', landsatCloudLimit))
    .filter(ee.Filter.eq('PROCESSING_LEVEL', 'L2SP'))
    .map(prepareLandsat);

  var landsatCollection = landsat8
    .merge(landsat9)
    .sort('system:time_start');

  // ---------------- SENTINEL-2 ----------------

  var sentinelRaw = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(studyArea)
    .filterDate(startDate, endDate)
    .filter(
      ee.Filter.lt(
        'CLOUDY_PIXEL_PERCENTAGE',
        sentinelCloudLimit
      )
    );

  var cloudScore = ee.ImageCollection(
    'GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED'
  );

  var sentinelLinked = sentinelRaw.linkCollection(
    cloudScore,
    ['cs_cdf']
  );

  var sentinelPrepared = sentinelLinked
    .map(prepareSentinel)
    .sort('system:time_start');

  var sentinelDateList = ee.List(
    sentinelPrepared.aggregate_array('system:time_start')
  )
  .map(function(timeValue) {
    return ee.Date(timeValue).format('YYYY-MM-dd');
  })
  .distinct()
  .sort();

  var dailySentinelCollection = ee.ImageCollection.fromImages(
    sentinelDateList.map(function(dateString) {
      dateString = ee.String(dateString);

      var currentDate = ee.Date.parse(
        'YYYY-MM-dd',
        dateString
      );

      var sameDateImages = sentinelPrepared.filterDate(
        currentDate,
        currentDate.advance(1, 'day')
      );

      return sameDateImages
        .mosaic()
        .clip(studyArea)
        .set({
          'system:time_start': currentDate.millis(),
          'sentinel_date': dateString,
          'source_granule_count': sameDateImages.size()
        });
    })
  )
  .sort('system:time_start');

  var dailySentinelWithCoverage = dailySentinelCollection.map(
    function(image) {
      var validValue = image
        .select('NDVI')
        .reduceRegion({
          reducer: ee.Reducer.count(),
          geometry: studyArea,
          scale: 20,
          bestEffort: true,
          maxPixels: 1e9
        })
        .get('NDVI');

      var validPixelCount = ee.Number(
        ee.Algorithms.If(validValue, validValue, 0)
      );

      var validCoveragePercent = validPixelCount
        .divide(totalPixelCount20)
        .multiply(100);

      return image.set({
        'valid_pixel_count': validPixelCount,
        'valid_coverage_percent': validCoveragePercent
      });
    }
  );

  var validDailySentinel = dailySentinelWithCoverage.filter(
    ee.Filter.gte(
      'valid_coverage_percent',
      minimumSentinelCoverage
    )
  );

  // ---------------- TEMPORAL JOIN ----------------

  var maximumDifferenceMs = maximumMatchDays
    * 24 * 60 * 60 * 1000;

  var timeDifferenceFilter = ee.Filter.maxDifference({
    difference: maximumDifferenceMs,
    leftField: 'system:time_start',
    rightField: 'system:time_start'
  });

  var nearestImageJoin = ee.Join.saveBest({
    matchKey: 'sentinel_match',
    measureKey: 'time_difference_ms'
  });

  var matchedLandsatCollection = ee.ImageCollection(
    nearestImageJoin.apply(
      landsatCollection,
      validDailySentinel,
      timeDifferenceFilter
    )
  );

  // ---------------- INTEGRATED SATELLITE IMAGES ----------------

  var integratedCollection = matchedLandsatCollection.map(
    function(landsatImage) {
      landsatImage = ee.Image(landsatImage);

      var sentinelImage = ee.Image(
        landsatImage.get('sentinel_match')
      );

      var landsatTime = ee.Date(
        landsatImage.get('system:time_start')
      );

      var sentinelTime = ee.Date(
        sentinelImage.get('system:time_start')
      );

      var timeDifferenceDays = landsatTime
        .difference(sentinelTime, 'day')
        .abs();

      var stackedImage = landsatImage
        .select('LST_C')
        .addBands(
          sentinelImage.select(['NDVI', 'NDBI', 'NDWI'])
        )
        .clip(studyArea);

      var commonMask = stackedImage
        .mask()
        .reduce(ee.Reducer.min());

      stackedImage = stackedImage.updateMask(commonMask);

      return stackedImage.set({
        'system:time_start': landsatTime.millis(),
        'analysis_year': year,
        'landsat_date': landsatTime.format('YYYY-MM-dd'),
        'sentinel_date': sentinelTime.format('YYYY-MM-dd'),
        'time_difference_days': timeDifferenceDays,
        'landsat_scene_id': landsatImage.get('system:index'),
        'landsat_satellite': landsatImage.get('SPACECRAFT_ID'),
        'landsat_cloud_cover': landsatImage.get('CLOUD_COVER'),
        'sentinel_valid_coverage_percent': sentinelImage.get(
          'valid_coverage_percent'
        ),
        'year_landsat_scene_count': landsatCollection.size(),
        'year_sentinel_granule_count': sentinelLinked.size(),
        'year_sentinel_daily_mosaic_count': dailySentinelCollection.size(),
        'year_valid_sentinel_mosaic_count': validDailySentinel.size(),
        'year_matched_scene_count': matchedLandsatCollection.size()
      });
    }
  );

  // ---------------- ERA5-LAND ----------------

  var era5Raw = ee.ImageCollection('ECMWF/ERA5_LAND/HOURLY')
    .filterBounds(studyArea)
    .filterDate(
      startDate.advance(-2, 'day'),
      endDate.advance(1, 'day')
    );

  var era5Prepared = era5Raw
    .map(prepareERA5)
    .sort('system:time_start');

  var weatherIntegratedCollection = integratedCollection.map(
    function(image) {
      image = ee.Image(image);

      var acquisitionTime = ee.Date(
        image.get('system:time_start')
      );

      var overpassWeather = era5Prepared
        .filterDate(
          acquisitionTime.advance(-1, 'hour'),
          acquisitionTime.advance(2, 'hour')
        )
        .mean();

      var overpassStatistics = regionalMean(
        overpassWeather.select([
          'air_temp_c',
          'dewpoint_c',
          'relative_humidity_pct',
          'wind_speed_m_s',
          'solar_radiation_w_m2'
        ])
      );

      var previous24Hours = era5Prepared.filterDate(
        acquisitionTime.advance(-24, 'hour'),
        acquisitionTime
      );

      var previous24Mean = previous24Hours
        .select([
          'air_temp_c',
          'relative_humidity_pct',
          'wind_speed_m_s'
        ])
        .mean();

      var previous24MeanStatistics = regionalMean(
        previous24Mean
      );

      var previous24MaxStatistics = regionalMean(
        previous24Hours
          .select('air_temp_c')
          .max()
      );

      var previous48PrecipitationStatistics = regionalMean(
        era5Prepared
          .filterDate(
            acquisitionTime.advance(-48, 'hour'),
            acquisitionTime
          )
          .select('precipitation_mm')
          .sum()
      );

      var previous6SolarStatistics = regionalMean(
        era5Prepared
          .filterDate(
            acquisitionTime.advance(-6, 'hour'),
            acquisitionTime
          )
          .select('solar_radiation_w_m2')
          .mean()
      );

      return image.set({
        'era5_overpass_air_temp_c': overpassStatistics.get(
          'air_temp_c'
        ),
        'era5_overpass_dewpoint_c': overpassStatistics.get(
          'dewpoint_c'
        ),
        'era5_overpass_rh_pct': overpassStatistics.get(
          'relative_humidity_pct'
        ),
        'era5_overpass_wind_m_s': overpassStatistics.get(
          'wind_speed_m_s'
        ),
        'era5_overpass_solar_w_m2': overpassStatistics.get(
          'solar_radiation_w_m2'
        ),
        'era5_24h_air_temp_mean_c': previous24MeanStatistics.get(
          'air_temp_c'
        ),
        'era5_24h_air_temp_max_c': previous24MaxStatistics.get(
          'air_temp_c'
        ),
        'era5_24h_rh_mean_pct': previous24MeanStatistics.get(
          'relative_humidity_pct'
        ),
        'era5_24h_wind_mean_m_s': previous24MeanStatistics.get(
          'wind_speed_m_s'
        ),
        'era5_48h_precip_mm': previous48PrecipitationStatistics.get(
          'precipitation_mm'
        ),
        'era5_6h_solar_mean_w_m2': previous6SolarStatistics.get(
          'solar_radiation_w_m2'
        )
      });
    }
  );

  // ---------------- SCENE-LEVEL INVENTORY ----------------

  var imageList = weatherIntegratedCollection.toList(
    weatherIntegratedCollection.size()
  );

  return ee.FeatureCollection(
    imageList.map(function(item) {
      var image = ee.Image(item);

      var satelliteStatistics = image
        .select(['LST_C', 'NDVI', 'NDBI', 'NDWI'])
        .reduceRegion({
          reducer: ee.Reducer.mean(),
          geometry: studyArea,
          scale: 30,
          bestEffort: true,
          maxPixels: 1e9
        });

      var validValue = image
        .select('LST_C')
        .reduceRegion({
          reducer: ee.Reducer.count(),
          geometry: studyArea,
          scale: 30,
          bestEffort: true,
          maxPixels: 1e9
        })
        .get('LST_C');

      var commonValidPixelCount = ee.Number(
        ee.Algorithms.If(validValue, validValue, 0)
      );

      var overlapCoveragePercent = commonValidPixelCount
        .divide(totalPixelCount30)
        .multiply(100);

      return ee.Feature(null, {
        'analysis_year': image.get('analysis_year'),
        'landsat_scene_id': image.get('landsat_scene_id'),
        'landsat_date': image.get('landsat_date'),
        'sentinel_date': image.get('sentinel_date'),
        'time_difference_days': image.get('time_difference_days'),
        'landsat_satellite': image.get('landsat_satellite'),
        'landsat_cloud_cover': image.get('landsat_cloud_cover'),
        'sentinel_valid_coverage_percent': image.get(
          'sentinel_valid_coverage_percent'
        ),
        'common_valid_pixel_count': commonValidPixelCount,
        'overlap_coverage_percent': overlapCoveragePercent,
        'lst_mean_c': satelliteStatistics.get('LST_C'),
        'ndvi_mean': satelliteStatistics.get('NDVI'),
        'ndbi_mean': satelliteStatistics.get('NDBI'),
        'ndwi_mean': satelliteStatistics.get('NDWI'),
        'era5_overpass_air_temp_c': image.get(
          'era5_overpass_air_temp_c'
        ),
        'era5_overpass_dewpoint_c': image.get(
          'era5_overpass_dewpoint_c'
        ),
        'era5_overpass_rh_pct': image.get(
          'era5_overpass_rh_pct'
        ),
        'era5_overpass_wind_m_s': image.get(
          'era5_overpass_wind_m_s'
        ),
        'era5_overpass_solar_w_m2': image.get(
          'era5_overpass_solar_w_m2'
        ),
        'era5_24h_air_temp_mean_c': image.get(
          'era5_24h_air_temp_mean_c'
        ),
        'era5_24h_air_temp_max_c': image.get(
          'era5_24h_air_temp_max_c'
        ),
        'era5_24h_rh_mean_pct': image.get(
          'era5_24h_rh_mean_pct'
        ),
        'era5_24h_wind_mean_m_s': image.get(
          'era5_24h_wind_mean_m_s'
        ),
        'era5_48h_precip_mm': image.get(
          'era5_48h_precip_mm'
        ),
        'era5_6h_solar_mean_w_m2': image.get(
          'era5_6h_solar_mean_w_m2'
        ),
        'year_landsat_scene_count': image.get(
          'year_landsat_scene_count'
        ),
        'year_sentinel_granule_count': image.get(
          'year_sentinel_granule_count'
        ),
        'year_sentinel_daily_mosaic_count': image.get(
          'year_sentinel_daily_mosaic_count'
        ),
        'year_valid_sentinel_mosaic_count': image.get(
          'year_valid_sentinel_mosaic_count'
        ),
        'year_matched_scene_count': image.get(
          'year_matched_scene_count'
        )
      });
    })
  );
}


// ----------------------------------------------------------
// 8. PROCESS ALL FIVE YEARS AND COMBINE THE RESULTS
// ----------------------------------------------------------

var combinedInventoryRaw = ee.FeatureCollection(
  years.map(function(year) {
    return processYear(year);
  })
)
.flatten()
.sort('landsat_date');

// Keep only records with adequate common Landsat-Sentinel overlap.
var combinedInventory = combinedInventoryRaw
  .filter(ee.Filter.gte(
    'overlap_coverage_percent',
    minimumFinalOverlapCoverage
  ))
  .sort('landsat_date');

print('Raw multi-year matched record count:', combinedInventoryRaw.size());
print('Refined multi-year record count:', combinedInventory.size());
// ----------------------------------------------------------
// 9. CREATE ONE QUALITY-SUMMARY ROW PER YEAR
// ----------------------------------------------------------

var requiredFields = [
  'lst_mean_c',
  'ndvi_mean',
  'ndbi_mean',
  'ndwi_mean',
  'era5_overpass_air_temp_c',
  'era5_overpass_rh_pct',
  'era5_overpass_wind_m_s',
  'era5_24h_air_temp_mean_c'
];

var yearlySummary = ee.FeatureCollection(
  years.map(function(yearValue) {
    var year = ee.Number(yearValue).toInt();

    var yearRecords = combinedInventory.filter(
      ee.Filter.eq('analysis_year', year)
    );

    var completeRecords = yearRecords.filter(
      ee.Filter.notNull(requiredFields)
    );

    var defaultFeature = ee.Feature(null, {
      'year_landsat_scene_count': 0,
      'year_sentinel_granule_count': 0,
      'year_sentinel_daily_mosaic_count': 0,
      'year_valid_sentinel_mosaic_count': 0,
      'year_matched_scene_count': 0
    });

    var firstFeature = ee.Feature(
      ee.Algorithms.If(
        yearRecords.size().gt(0),
        yearRecords.first(),
        defaultFeature
      )
    );

    return ee.Feature(null, {
      'analysis_year': year,
      'landsat_scene_count': firstFeature.get(
        'year_landsat_scene_count'
      ),
      'sentinel_granule_count': firstFeature.get(
        'year_sentinel_granule_count'
      ),
      'sentinel_daily_mosaic_count': firstFeature.get(
        'year_sentinel_daily_mosaic_count'
      ),
      'valid_sentinel_mosaic_count': firstFeature.get(
        'year_valid_sentinel_mosaic_count'
      ),
      'matched_scene_count': firstFeature.get(
        'year_matched_scene_count'
      ),
      'exported_record_count': yearRecords.size(),
      'complete_non_null_record_count': completeRecords.size(),
      'maximum_match_difference_days': yearRecords.aggregate_max(
        'time_difference_days'
      ),
      'mean_overlap_coverage_percent': yearRecords.aggregate_mean(
        'overlap_coverage_percent'
      ),
      'mean_lst_c': yearRecords.aggregate_mean('lst_mean_c'),
      'mean_ndvi': yearRecords.aggregate_mean('ndvi_mean'),
      'mean_ndbi': yearRecords.aggregate_mean('ndbi_mean'),
      'mean_ndwi': yearRecords.aggregate_mean('ndwi_mean'),
      'mean_air_temperature_c': yearRecords.aggregate_mean(
        'era5_overpass_air_temp_c'
      ),
      'mean_relative_humidity_pct': yearRecords.aggregate_mean(
        'era5_overpass_rh_pct'
      )
    });
  })
)
.sort('analysis_year');

print('Yearly quality summary:', yearlySummary);


// ----------------------------------------------------------
// 10. EXPORT ONE COMBINED MULTI-YEAR CSV
// ----------------------------------------------------------

Export.table.toDrive({
  collection: combinedInventory,
  description: 'GeoTwin_MultiYear_Integrated_Inventory_2021_2025_Refined',
  folder: 'GeoTwin_Heat_MultiYear',
  fileNamePrefix: 'geotwin_multiyear_integrated_inventory_2021_2025_refined',
  fileFormat: 'CSV',
  selectors: [
    'analysis_year',
    'landsat_scene_id',
    'landsat_date',
    'sentinel_date',
    'time_difference_days',
    'landsat_satellite',
    'landsat_cloud_cover',
    'sentinel_valid_coverage_percent',
    'common_valid_pixel_count',
    'overlap_coverage_percent',
    'lst_mean_c',
    'ndvi_mean',
    'ndbi_mean',
    'ndwi_mean',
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


// ----------------------------------------------------------
// 11. EXPORT THE YEARLY QUALITY SUMMARY
// ----------------------------------------------------------

Export.table.toDrive({
  collection: yearlySummary,
  description: 'GeoTwin_MultiYear_Yearly_Summary_2021_2025_Refined',
  folder: 'GeoTwin_Heat_MultiYear',
  fileNamePrefix: 'geotwin_multiyear_yearly_summary_2021_2025_refined',
  fileFormat: 'CSV',
  selectors: [
    'analysis_year',
    'landsat_scene_count',
    'sentinel_granule_count',
    'sentinel_daily_mosaic_count',
    'valid_sentinel_mosaic_count',
    'matched_scene_count',
    'exported_record_count',
    'complete_non_null_record_count',
    'maximum_match_difference_days',
    'mean_overlap_coverage_percent',
    'mean_lst_c',
    'mean_ndvi',
    'mean_ndbi',
    'mean_ndwi',
    'mean_air_temperature_c',
    'mean_relative_humidity_pct'
  ]
});
