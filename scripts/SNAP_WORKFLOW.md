# SNAP Sigma0 Workflow — Sentinel-1 Flood Mapping

SNAP = ESA's Sentinel Application Platform. Di sini dipakai untuk mengubah
backscatter mentah (DN) menjadi **sigma0 terkalibrasi + terrain-flattened**,
yang TIDAK bisa dihasilkan pipeline .venv kita (yang hanya DN²→dB relatif).

Setelah langkah ini, perbandingan pre/flood jadi akurat secara radiometri &
geometri, sehingga "banjir = drop signifikan" bisa dipercaya.

---

## 0. Lokasi alat (setelah `esa-snap-bin` terpasang)

SNAP 12 terinstal via AUR ke direktori seperti:
```
/opt/snap/        (binary gpt, snapdesktop)
```
`gpt` = graph-processing tool headless. Cek:
```bash
gpt -h
```
Kalau tidak di PATH, cari:
```bash
find /opt -name gpt 2>/dev/null
```

## 1. Panggil gpt dengan graph XML

Graph memproses satu produk .zip Sentinel-1 GRD → netCDF/TIFF sigma0.
Simpan XML berikut sebagai `scripts/snap_calib.xml`:

```xml
<graph id="s1_sigma0">
  <version>1.0</version>
  <node id="Read">
    <operator>Read</operator>
    <sources/>
    <parameters class="com.bc.ceres.binding.dom.XppDomElement">
      <file>INPUT_ZIP</file>
    </parameters>
  </node>
  <node id="ApplyOrbitFile">
    <operator>Apply-Orbit-File</operator>
    <sources><sourceProduct refid="Read"/></sources>
    <parameters class="com.bc.ceres.binding.dom.XppDomElement">
      <orbitType>Sentinel Precise (Auto Download)</orbitType>
      <polyDegree>3</polyDegree>
    </parameters>
  </node>
  <node id="Calibration">
    <operator>Calibration</operator>
    <sources><sourceProduct refid="ApplyOrbitFile"/></sources>
    <parameters class="com.bc.ceres.binding.dom.XppDomElement">
      <sourceBands>Amplitude_VV,Amplitude_VH</sourceBands>
      <outputImageInComplex>false</outputImageInComplex>
      <outputImageScaleInDb>true</outputImageScaleInDb>
    </parameters>
  </node>
  <node id="TerrainCorrected">
    <operator>Terrain-Correction</operator>
    <sources><sourceProduct refid="Calibration"/></sources>
    <parameters class="com.bc.ceres.binding.dom.XppDomElement">
      <demName>SRTM 1Sec Grid</demName>
      <imgResamplingMethod>BILINEAR_INTERPOLATION</imgResamplingMethod>
      <pixelSpacingInMeter>10.0</pixelSpacingInMeter>
      <mapProjection>EPSG:4326</mapProjection>
    </parameters>
  </node>
  <node id="Write">
    <operator>Write</operator>
    <sources><sourceProduct refid="TerrainCorrected"/></sources>
    <parameters class="com.bc.ceres.binding.dom.XppDomElement">
      <file>OUTPUT_TIF</file>
      <formatName>GeoTIFF</formatName>
    </parameters>
  </node>
</graph>
```

## 2. Jalankan (headless, tanpa GUI)

```bash
gpt scripts/snap_calib.xml \
    -PINPUT_ZIP=/home/xyconix11x/Flood-Mapping/data/raw/sentinel1/8741290d-9244-4b9b-bb06-95d26e29197b.zip \
    -POUTPUT_TIF=/home/xyconix11x/Flood-Mapping/data/processed/sigma0_8741290d.tif
```

Ulangi untuk scene flood-nya:
```bash
gpt scripts/snap_calib.xml \
    -PINPUT_ZIP=/home/xyconix11x/Flood-Mapping/data/raw/sentinel1/483b5b72-e3f7-4e6e-af47-4bc4283f1872.zip \
    -POUTPUT_TIF=/home/xyconix11x/Flood-Mapping/data/processed/sigma0_483b5b72.tif
```

Terrain-correction butuh DEM SRTM (otomatis diunduh SNAP saat pertama jalan;
butuh koneksi). Waktu proses per scene: 5-15 menit di 8-core.

## 3. Verifikasi hasil

Sigma0 dB yang benar punya rentang khas:
- air tenang: −25 s/d −18 dB
- sawah/tanah: −18 s/d −10 dB
- bangunan: 0 s/d +10 dB

Bandingkan dengan output relatif kita (yang airnya malah 10-15 dB "relatif").
Kalau sigma0 sudah di rentang fisik benar, maka perbandingan pre/flood final
bisa dipakai untuk isolasi air banjir (drop > 6 dB pada sigma0).

## 4. Referensi resmi

- SNAP help: https://step.esa.int/main/doc/tutorials/
- Calibration: https://step.esa.int/main/toolboxes/snap/