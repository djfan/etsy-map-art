import os
import sys
import warnings
import requests
import time
import random
import math
import svgwrite
import osmium
import unicodedata
import re
import hashlib
from shapely.geometry import Point, LineString, Polygon, MultiPolygon
from pyproj import Transformer
from PIL import Image
from svg_to_png import convert_svg_to_raster

# Suppress warnings
from requests.packages.urllib3.exceptions import InsecureRequestWarning
warnings.simplefilter('ignore', InsecureRequestWarning)
warnings.filterwarnings("ignore", category=UserWarning, module="requests")

class OSMHandler(osmium.SimpleHandler):
    def __init__(self):
        super(OSMHandler, self).__init__()
        self.nodes = {}
        self.ways = {} # Store ways by ID for relations
        self.way_list = [] # List of all ways
        self.relations = []
        self.transformer = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)

    def node(self, n):
        try:
            x, y = self.transformer.transform(n.location.lon, n.location.lat)
            self.nodes[n.id] = (x, y)
        except Exception:
            pass

    def way(self, w):
        way_nodes = []
        for n in w.nodes:
            if n.ref in self.nodes:
                way_nodes.append(self.nodes[n.ref])
        if way_nodes:
            self.ways[w.id] = way_nodes
            self.way_list.append({
                'nodes': way_nodes,
                'tags': {tag.k: tag.v for tag in w.tags}
            })

    def relation(self, r):
        if "type" in r.tags and r.tags["type"] == "multipolygon":
            outer_ways = []
            inner_ways = []
            for member in r.members:
                if member.type == 'w' and member.ref in self.ways:
                    if member.role == 'outer':
                        outer_ways.append(self.ways[member.ref])
                    elif member.role == 'inner':
                        inner_ways.append(self.ways[member.ref])
            if outer_ways:
                self.relations.append({
                    'outer': outer_ways,
                    'inner': inner_ways,
                    'tags': {tag.k: tag.v for tag in r.tags}
                })

def get_country_from_coords(lat, lon):
    """Get country name from coordinates using Nominatim reverse geocoding"""
    base_url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        'lat': lat,
        'lon': lon,
        'format': 'json',
        'addressdetails': 1
    }
    headers = {'User-Agent': 'Mozilla/5.0 (compatible; LocationFinder/1.0;)'}
    try:
        response = requests.get(base_url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        if data and 'address' in data:
            return data['address'].get('country', 'Unknown')
    except Exception:
        pass
    return "Unknown"

def get_location_details(place_name):
    base_url = "https://nominatim.openstreetmap.org/search"
    params = {'q': place_name, 'format': 'json', 'limit': 1, 'addressdetails': 1}
    headers = {'User-Agent': 'Mozilla/5.0 (compatible; LocationFinder/1.0;)'}
    try:
        response = requests.get(base_url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        if data:
            result = data[0]
            lat, lon = float(result['lat']), float(result['lon'])
            country = result['address'].get('country', 'Unknown')
            return lat, lon, country
    except Exception:
        pass
    return None, None, None

def download_osm_data(lat, lon, output_file, radius_meters=1000, max_retries=3):
    overpass_urls = [
        "https://overpass-api.de/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
        "https://z.overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.nchc.org.tw/api/interpreter"
    ]
    query = f"""
    [out:xml][timeout:180];
    (
      node(around:{radius_meters},{lat},{lon});
      way(around:{radius_meters},{lat},{lon});
      relation(around:{radius_meters},{lat},{lon});
    );
    out body;
    >;
    out skel qt;
    """
    headers = {'User-Agent': 'Mozilla/5.0 (compatible; OSMDataDownloader/1.0;)'}
    for attempt in range(max_retries):
        url = overpass_urls[attempt % len(overpass_urls)]
        try:
            print(f"Downloading from {url} (Attempt {attempt + 1}/{max_retries})...")
            response = requests.post(url, data=query, headers=headers, timeout=180)
            response.raise_for_status()
            with open(output_file, 'wb') as f:
                f.write(response.content)
            return True
        except Exception as e:
            print(f"Error from {url}: {e}")
        time.sleep(5)
    return False

def safe_filename(place_name):
    normalized = unicodedata.normalize('NFKD', place_name)
    ascii_name = re.sub(r'[^\w\s-]', '', normalized).strip().replace(' ', '_')
    return ascii_name[:50] or "map_art"

def contains_chinese(text):
    if text is None: return False
    return any('\u4e00' <= char <= '\u9fff' for char in text)

def osm_to_svg(osm_file, svg_file, center_lat, center_lon, radius=500, place_name="", country_name="", show_marker=False):
    handler = OSMHandler()
    osmium.apply(osm_file, handler)
    print(f"DEBUG: Loaded {len(handler.nodes)} nodes, {len(handler.way_list)} ways, {len(handler.relations)} relations.")

    center_x, center_y = handler.transformer.transform(center_lon, center_lat)
    _, radius_y = handler.transformer.transform(center_lon, center_lat + radius / 111000)
    radius_wm = abs(radius_y - center_y)

    minx, miny = center_x - radius_wm, center_y - radius_wm
    maxx, maxy = center_x + radius_wm, center_y + radius_wm

    padding = 50
    map_size = 800
    scale = map_size / (2 * radius_wm)
    title_area = 250
    
    dwg = svgwrite.Drawing(svg_file, size=(map_size + 2*padding, map_size + title_area + 2*padding))
    dwg.add(dwg.rect(insert=(0, 0), size=('100%', '100%'), fill='white'))

    def transform(x, y):
        return ((x - minx) * scale + padding, map_size - (y - miny) * scale + padding)

    def is_in(x, y):
        return math.sqrt((x - center_x)**2 + (y - center_y)**2) <= radius_wm

    # 1. Draw Water & Parks (Polygons)
    for rel in handler.relations:
        try:
            outer = [Polygon(w) for w in rel['outer'] if len(w) >= 3]
            inner = [Polygon(w) for w in rel['inner'] if len(w) >= 3]
            if not outer: continue
            poly = MultiPolygon(outer, holes=inner)
            if poly.intersects(Point(center_x, center_y).buffer(radius_wm)):
                color = "#e0f2f1" if "water" in rel['tags'].get('natural', '') or "waterway" in rel['tags'] else "#f1f8e9"
                for p in poly.geoms:
                    pts = [transform(x, y) for x, y in p.exterior.coords]
                    dwg.add(dwg.polygon(points=pts, fill=color, stroke='none'))
        except Exception: pass

    # 2. Draw Roads (Ways)
    for way in handler.way_list:
        nodes = way['nodes']
        if len(nodes) < 2: continue
        if not any(is_in(x, y) for x, y in nodes): continue
        
        # Determine road style
        tags = way['tags']
        highway = tags.get('highway', '')
        if not highway: continue
        
        width = 2.0 if highway in ['motorway', 'trunk', 'primary'] else 1.0
        color = "#333333"
        
        pts = []
        for x, y in nodes:
            if is_in(x, y):
                pts.append(transform(x, y))
            else:
                if len(pts) >= 2:
                    dwg.add(dwg.polyline(points=pts, stroke=color, fill='none', stroke_width=width))
                pts = []
        if len(pts) >= 2:
            dwg.add(dwg.polyline(points=pts, stroke=color, fill='none', stroke_width=width))

    # 2b. Draw Marker (Red Dot)
    if show_marker:
        marker_pos = transform(center_x, center_y)
        # Add a subtle glow/shadow
        dwg.add(dwg.circle(center=marker_pos, r=8, fill='red', fill_opacity=0.3))
        dwg.add(dwg.circle(center=marker_pos, r=4, fill='red', stroke='white', stroke_width=1.5))

    # 3. Draw Title
    cx = (map_size + 2*padding) / 2
    ty = map_size + padding + 100
    dwg.add(dwg.text((place_name or "MAP").upper(), insert=(cx, ty), font_size="40px", font_family="serif", font_weight="bold", text_anchor="middle", fill="#1a1a1a"))
    dwg.add(dwg.text(f"{center_lat:.4f}°N / {center_lon:.4f}°E", insert=(cx, ty + 50), font_size="18px", font_family="sans-serif", text_anchor="middle", fill="#666666"))
    dwg.add(dwg.text((country_name or "").upper(), insert=(cx, ty + 85), font_size="18px", font_family="sans-serif", text_anchor="middle", fill="#666666"))

    dwg.save()

def main(place, radius=700, base_dir='output', latitude=None, longitude=None, country_name=None, show_marker=False):
    if not os.path.exists(base_dir): os.makedirs(base_dir)
    if latitude is not None and longitude is not None:
        lat, lon = latitude, longitude
        country = country_name or get_country_from_coords(lat, lon)
    else:
        lat, lon, country = get_location_details(place)
        country = country_name or country or "Unknown"

    if lat and lon:
        safe_name = safe_filename(place)
        osm_file = os.path.join(base_dir, f"{safe_name}_{radius}.osm")
        if download_osm_data(lat, lon, osm_file, radius_meters=radius):
            svg_file = os.path.join(base_dir, f"{safe_name}_{radius}.svg")
            osm_to_svg(osm_file, svg_file, lat, lon, radius=radius, place_name=place, country_name=country, show_marker=show_marker)
            convert_svg_to_raster(svg_file, output_format='png')
            return {"success": True, "svg_path": os.path.abspath(svg_file), "png_path": os.path.abspath(svg_file.replace('.svg', '.png')), "lat": lat, "lon": lon, "country": country}
    return {"success": False, "error": "Failed"}

if __name__ == "__main__":
    main("New York", radius=500)
