"""Ekspor peta web qgis2web dari layer ringan hasil prepare_qgis2web_data.py.

Dijalankan dengan Python QGIS (flatpak org.qgis.qgis), bukan Python venv:
  flatpak run --env=LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libstdc++.so.6 \
    --env=QT_QPA_PLATFORM=offscreen --command=/app/bin/python org.qgis.qgis \
    scripts/export_qgis2web.py
"""
import os
import shutil
import sys
import traceback
from collections import OrderedDict
from pathlib import Path

ROOT = Path("/home/xyconix11x/Flood-Mapping")
DATA = ROOT / "reports/presentasi/qgis2web_data"
DEST = ROOT / "reports/presentasi/qgis2web"
PROJECT = ROOT / "reports/presentasi/peta_banjir_qgis2web.qgs"
PLUGINS = Path("/home/xyconix11x/.var/app/org.qgis.qgis/config/QGIS/QGIS3/profiles/default/python/plugins")
sys.path.append(str(PLUGINS))
sys.path.append("/usr/share/qgis/python/plugins")
sys.path.append("/app/share/qgis/python/plugins")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.append("/app/share/qgis/python")

from qgis.core import (QgsApplication, QgsProject, QgsRasterLayer,
                       QgsVectorLayer, QgsCoordinateReferenceSystem,
                       QgsRectangle, QgsCategorizedSymbolRenderer,
                       QgsRendererCategory, QgsMarkerSymbol, QgsFillSymbol,
                       QgsMessageLog)
from qgis.gui import QgsMapCanvas
import qgis.utils
from qgis.core import QgsRasterRenderer
if not hasattr(QgsRasterRenderer, "dump"):
    # qgis2web 5.0 memanggil renderer.dump() (API QGIS 4); QGIS 3.28 tidak punya.
    QgsRasterRenderer.dump = lambda self: self.type()

app = QgsApplication([], True)
app.initQgis()


class DummyIface:
    """Minimal iface untuk qgis2web: cukup mapCanvas()."""
    def __init__(self, canvas):
        self._canvas = canvas

    def mapCanvas(self):
        return self._canvas

    def mainWindow(self):
        return None

project = QgsProject.instance()
project.clear()
project.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
project.setTitle("Pemetaan Banjir Sentinel-1 — Dataset Demak & Validasi Jakarta")
project.setFileName(str(PROJECT))

canvas = QgsMapCanvas()
canvas.setDestinationCrs(project.crs())
canvas.setCanvasColor(Qt.white if False else canvas.canvasColor())

layers = []


def add_raster(name, filename):
    lyr = QgsRasterLayer(str(DATA / filename), name, "gdal")
    if not lyr.isValid():
        raise RuntimeError("raster invalid: " + filename)
    project.addMapLayer(lyr, False)
    layers.append(lyr)
    print("raster", name)


def style_points(lyr, colors, marker_size="2.2"):
    cats = []
    for value, color in colors.items():
        sym = QgsMarkerSymbol.createSimple({
            "name": "circle", "color": color,
            "outline_color": "#333333", "size": marker_size})
        while sym.symbolLayerCount() > 1:
            sym.deleteSymbolLayer(sym.symbolLayerCount() - 1)
        cats.append(QgsRendererCategory(value, sym, value))
    renderer = QgsCategorizedSymbolRenderer("flood_status", cats)


def add_points(name, filename, colors):
    lyr = QgsVectorLayer(str(DATA / filename), name, "ogr")
    if not lyr.isValid():
        raise RuntimeError("vector invalid: " + filename)
    style_points(lyr, colors)
    project.addMapLayer(lyr, False)
    layers.append(lyr)
    print("points", name, lyr.featureCount())


add_raster("VV Demak 15 Mar 2024", "demak_vv_2024_03_15.tif")
add_points("Titik patch Demak (100)", "demak_patch_points.geojson",
           {"flooded": "#d62728", "partially_flooded": "#ff7f0e",
            "non_flooded": "#2ca02c"})
add_raster("VV Jakarta 27 Nov 2025", "jakarta_vv_2025_11_27.tif")
add_raster("VV Jakarta 09 Des 2025", "jakarta_vv_2025_12_09.tif")
add_raster("Masker genangan Jakarta", "jakarta_flood_mask.tif")
add_points("Titik patch Jakarta", "jakarta_patch_points.geojson",
           {"flooded": "#d62728", "partially_flooded": "#ff7f0e",
            "non_flooded": "#2ca02c"})

root = project.layerTreeRoot()
for lyr in layers:
    root.addLayer(lyr).setItemVisibilityChecked(True)

extent = QgsRectangle()
for lyr in layers[:2]:
    extent.combineExtentWith(lyr.extent())
canvas.setLayers(layers)
canvas.setExtent(extent)
canvas.refresh()

project.write()

from qgis2web.leafletWriter import LeafletWriter
from qgis2web.configparams import getDefaultParams
from qgis2web.feedbackDialog import Feedback

params = getDefaultParams()
params["Appearance"]["Title"] = "upper right"
params["Appearance"]["Abstract"] = "lower left"
params["Appearance"]["Layers list"] = "Collapsed"
params["Appearance"]["Template"] = "full-screen"
params["Scale/Zoom"]["Extent"] = "Canvas extent"
params["Scale/Zoom"]["Match project CRS"] = False

writer = LeafletWriter()
writer.layers = list(reversed(layers))
writer.groups = {}
writer.popup = [OrderedDict() for _ in layers][::-1]
writer.visible = [True] * len(layers)
writer.interactive = [False] * len(layers)
writer.json = [True] * len(layers)
writer.cluster = [False] * len(layers)
writer.pbfVectorTile = [(False, None, None)] * len(layers)
writer.getFeatureInfo = [False] * len(layers)
writer.baseMap = [False] * len(layers)
writer.collapsedGroup = False
writer.params = params

DEST.mkdir(parents=True, exist_ok=True)
result = writer.write(DummyIface(canvas), str(DEST), Feedback())
print("EXPORTED", result.index_file)

target = DEST / "peta-interaktif"
if target.exists():
    shutil.rmtree(target)
shutil.move(result.folder, str(target))
from qgis.PyQt.QtGui import QImage
for png in (target / "data").glob("*.png"):
    img = QImage(str(png))
    if not img.isNull():
        img.save(str(png), "PNG")
print("READY", target / "index.html")
