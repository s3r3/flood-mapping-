import { useEffect, useRef } from "react";
import L from "leaflet";
import { assetUrl } from "../api";
import type { AreaBounds, FloodClass, MapLayer, Patch } from "../types";

interface Props {
  layers: MapLayer[];
  activeLayers: Record<string, boolean>;
  layerOpacity: Record<string, number>;
  patches: Patch[];
  selected: Patch | null;
  center: [number, number];
  drawMode: boolean;
  areaBounds: AreaBounds | null;
  onAreaSelected: (bounds: AreaBounds | null) => void;
  onSelect: (patch: Patch) => void;
}

const COLORS: Record<FloodClass, string> = {
  flooded: "#d64545",
  partially_flooded: "#d98a2b",
  non_flooded: "#2f8f5b",
};

type BaseMapId = "osm" | "satellite" | "dark";

const BASE_MAPS: Record<BaseMapId, { label: string; url: string; attribution: string; maxZoom: number }> = {
  osm: {
    label: "Jalan (OSM)",
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19,
  },
  satellite: {
    label: "Satelit",
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution: "&copy; Esri, Maxar, Earthstar Geographics",
    maxZoom: 19,
  },
  dark: {
    label: "Gelap",
    url: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    attribution: "&copy; OpenStreetMap contributors &copy; CARTO",
    maxZoom: 20,
  },
};

export default function MapView({ layers, activeLayers, layerOpacity, patches, selected, center,
  drawMode, areaBounds, onAreaSelected, onSelect }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const baseRef = useRef<L.TileLayer | null>(null);
  const overlayRef = useRef<Record<string, L.ImageOverlay>>({});
  const markersRef = useRef<L.LayerGroup | null>(null);
  const areaRectRef = useRef<L.Rectangle | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      zoomControl: true,
      attributionControl: true,
      minZoom: 3,
      maxZoom: 19,
    }).setView(center, 9);

    const base = BASE_MAPS.osm;
    baseRef.current = L.tileLayer(base.url, {
      attribution: base.attribution,
      maxZoom: base.maxZoom,
    }).addTo(map);

    L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);
    markersRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
      baseRef.current = null;
    };
  }, []);
  useEffect(() => {
    mapRef.current?.setView(center, 9);
  }, [center]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const ids = new Set(layers.map((layer) => layer.id));
    for (const id of Object.keys(overlayRef.current)) {
      if (!ids.has(id)) {
        overlayRef.current[id].remove();
        delete overlayRef.current[id];
      }
    }
    for (const layer of layers) {
      const existing = overlayRef.current[layer.id];
      const opacity = layerOpacity[layer.id] ?? layer.opacity;
      if (activeLayers[layer.id] && layer.bounds && !existing) {
        overlayRef.current[layer.id] = L.imageOverlay(assetUrl(layer.url) ?? layer.url, layer.bounds, {
          opacity,
          interactive: false,
        }).addTo(map);
      } else if (!activeLayers[layer.id] && existing) {
        existing.remove();
        delete overlayRef.current[layer.id];
      } else if (existing) {
        existing.setOpacity(opacity);
      }
    }
  }, [layers, activeLayers, layerOpacity]);

  useEffect(() => {
    const group = markersRef.current;
    if (!group) return;
    group.clearLayers();
    for (const patch of patches) {
      const marker = L.marker([patch.latitude, patch.longitude], {
        icon: L.divIcon({
          className: "patch-marker",
          html: `<span style="background:${COLORS[patch.flood_status]}"></span>`,
          iconSize: [14, 14],
          iconAnchor: [7, 7],
        }),
        title: `${patch.image_id} — ${patch.flood_status}`,
      });
      marker.on("click", () => onSelect(patch));
      marker.bindTooltip(
        `${patch.image_id}<br/>${patch.flood_status.replace("_", " ")} · ${patch.darkening_db === null ? "ΔVV tidak tersedia" : `ΔVV ${patch.darkening_db.toFixed(2)} dB`}`,
        { direction: "top", offset: [0, -8] },
      );
      group.addLayer(marker);
    }
  }, [patches, onSelect]);
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const container = map.getContainer();
    if (!drawMode) {
      map.dragging.enable();
      container.style.cursor = "";
      return;
    }
    map.dragging.disable();
    container.style.cursor = "crosshair";
    let start: L.LatLng | null = null;
    const down = (event: L.LeafletMouseEvent) => {
      if (event.originalEvent.button !== 0) return;
      start = event.latlng;
      areaRectRef.current?.remove();
      areaRectRef.current = L.rectangle(L.latLngBounds(start, start), {
        color: "#0f5f8a", weight: 2, fillOpacity: 0.08, dashArray: "5 5",
      }).addTo(map);
    };
    const move = (event: L.LeafletMouseEvent) => {
      if (start && areaRectRef.current) areaRectRef.current.setBounds(L.latLngBounds(start, event.latlng));
    };
    const up = (event: L.LeafletMouseEvent) => {
      if (!start) return;
      const bounds = L.latLngBounds(start, event.latlng);
      start = null;
      map.dragging.enable();
      container.style.cursor = "";
      if (bounds.getNorth() - bounds.getSouth() < 0.001 || bounds.getEast() - bounds.getWest() < 0.001) {
        onAreaSelected(null);
        return;
      }
      onAreaSelected([bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()]);
    };
    map.on("mousedown", down);
    map.on("mousemove", move);
    map.on("mouseup", up);
    return () => {
      map.off("mousedown", down);
      map.off("mousemove", move);
      map.off("mouseup", up);
      map.dragging.enable();
      container.style.cursor = "";
    };
  }, [drawMode, onAreaSelected]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (!areaBounds) {
      areaRectRef.current?.remove();
      areaRectRef.current = null;
      return;
    }
    const leafletBounds: L.LatLngBoundsExpression = [
      [areaBounds[1], areaBounds[0]], [areaBounds[3], areaBounds[2]],
    ];
    if (areaRectRef.current) areaRectRef.current.setBounds(leafletBounds);
    else areaRectRef.current = L.rectangle(leafletBounds, {
      color: "#0f5f8a", weight: 2, fillOpacity: 0.08, dashArray: "5 5",
    }).addTo(map);
  }, [areaBounds]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !selected) return;
    map.flyTo([selected.latitude, selected.longitude], Math.max(map.getZoom(), 13), {
      duration: 0.6,
    });
  }, [selected]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || layers.length === 0) return;
    const bounds = layers[0].bounds;
    if (bounds) map.fitBounds(bounds as L.LatLngBoundsExpression, { padding: [18, 18] });
  }, [layers]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const container = L.DomUtil.create("div", "basemap-control leaflet-bar");
    container.setAttribute("role", "group");
    container.setAttribute("aria-label", "Pilih basemap");
    (Object.keys(BASE_MAPS) as BaseMapId[]).forEach((id) => {
      const button = L.DomUtil.create("button", "basemap-btn", container);
      button.type = "button";
      button.textContent = BASE_MAPS[id].label;
      button.title = `Basemap ${BASE_MAPS[id].label}`;
      if (id === "osm") button.classList.add("active");
      L.DomEvent.disableClickPropagation(container);
      button.addEventListener("click", () => {
        if (baseRef.current) baseRef.current.remove();
        const spec = BASE_MAPS[id];
        baseRef.current = L.tileLayer(spec.url, {
          attribution: spec.attribution,
          maxZoom: spec.maxZoom,
        }).addTo(map);
        baseRef.current.bringToBack();
        container.querySelectorAll("button").forEach((node) => node.classList.remove("active"));
        button.classList.add("active");
      });
    });
    const control = new L.Control({ position: "topright" });
    control.onAdd = () => container;
    control.addTo(map);
    return () => {
      control.remove();
    };
  }, []);

  return <div ref={containerRef} className="map-canvas" aria-label="Peta interaktif sebaran patch banjir" />;
}
