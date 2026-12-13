// Google Earth Engine — cloud-free Sentinel-2 composite for every flood patch.
//
// Why GEE: the per-patch cloud-free median composite needs tens of Sentinel-2
// scenes per footprint. Doing that locally over S3 takes ~20-80 s per scene
// (hours for 100 patches); GEE does the compositing server-side in minutes.
// This is the method used by STURM-Flood / global S2 cloud-free composites.
//
// HOW TO RUN
//   1. https://code.earthengine.google.com  (free account, project required)
//   2. paste this file, adjust ASSET below, press Run
//   3. Tasks panel -> 100 export tasks -> Run (or use earthengine CLI batch)
//
// INPUT: a CSV/FeatureCollection with columns image_id, longitude, latitude
//   Upload data/metadata/split_manifest.csv (train rows) as a table asset,
//   e.g. users/<you>/flood_patches
// OUTPUT: drive folder "flood_optical", one 256x256 PNG per image_id.

var ASSET   = 'users/CHANGE_ME/flood_patches';  // table asset with lon/lat
var SCALE   = 10;                               // metres (S2 native)
var HALF_M  = 1280;                             // 256 px * 10 m / 2
var START   = '2024-06-01';
var END     = '2025-12-31';
var DRIVE   = 'flood_optical';

var table = ee.FeatureCollection(ASSET);

// Cloud-masked median composite over the window (SCL + s2cloudless style).
function composite(geom) {
  var col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(geom)
    .filterDate(START, END)
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 70))
    .map(function (img) {
      var scl = img.select('SCL');
      // 3 shadow, 8/9 cloud, 10 cirrus, 11 snow, 1 saturated
      var mask = scl.neq(3).and(scl.neq(8)).and(scl.neq(9))
                    .and(scl.neq(10)).and(scl.neq(11)).and(scl.neq(1));
      return img.select(['B4', 'B3', 'B2'])
                .updateMask(mask)
                .divide(10000)
                .copyProperties(img, ['system:time_start']);
    });
  return col.median().clip(geom);
}

// 256x256 export per patch
var patches = table.map(function (f) {
  var lon = ee.Number(f.get('longitude'));
  var lat = ee.Number(f.get('latitude'));
  var geom = ee.Geometry.Point([lon, lat]).buffer(HALF_M).bounds();
  var img = composite(geom);
  return f.set('geom', geom).set('img', img);
});

// Batch export (GEE caps concurrent tasks; run in chunks of ~20 by changing slice)
var list = patches.toList(patches.size());
for (var i = 0; i < 100; i++) {
  (function (i) {
    var f = ee.Feature(list.get(i));
    var id = ee.String(f.get('image_id')).getInfo();
    var img = ee.Image(f.get('img'));
    Export.image.toDrive({
      image: img,
      description: 's2_' + id,
      folder: DRIVE,
      fileNamePrefix: id,
      region: ee.Geometry(f.get('geom')).bounds(1).getInfo()['coordinates'],
      scale: SCALE,
      dimensions: '256x256',
      maxPixels: 1e9
    });
  })(i);
}
print('queued', patches.size());