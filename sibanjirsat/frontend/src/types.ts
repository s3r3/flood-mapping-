export type FloodClass = "flooded" | "partially_flooded" | "non_flooded";
export type AreaBounds = [west: number, south: number, east: number, north: number];

export interface PatchImages {
  before: string | null;
  after: string | null;
  change: string | null;
  grayscale: string | null;
  optical: string | null;
}

export interface Patch {
  image_id: string;
  province: string;
  col: number;
  row: number;
  longitude: number;
  latitude: number;
  flood_status: FloodClass;
  new_flood_frac: number | null;
  darkening_db: number | null;
  water_threshold_db: number | null;
  optical_available: boolean;
  images: PatchImages;
}

export interface Summary {
  region: string;
  dataset: string;
  total: number;
  classes: Record<FloodClass, number>;
  class_colors: Record<FloodClass, string>;
  mean_darkening_db: Record<FloodClass, number | null>;
  mean_darkening_db_overall?: number | null;
  mean_new_flood_frac: Record<FloodClass, number | null>;
  metric_rows: number;
  water_threshold_db: number | number[] | null;
  rows: number;
  label_status: string;
}

export interface Region {
  id: string;
  label: string;
  center: [number, number];
  total: number;
  classes: Record<FloodClass, number>;
}

export interface MapLayer {
  id: string;
  name: string;
  url: string;
  bounds: [[number, number], [number, number]] | null;
  opacity: number;
  kind: "raster";
}

export interface PatchPage {
  total: number;
  offset: number;
  limit: number;
  items: Patch[];
}
