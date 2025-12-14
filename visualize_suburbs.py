import geopandas as gpd
import matplotlib.pyplot as plt
import requests
import json
import folium
from folium import plugins
import webbrowser
import os

# Fetch the GeoJSON data
url = "https://raw.githubusercontent.com/tonywr71/GeoJson-Data/master/suburb-2-vic.geojson"
print("Fetching GeoJSON data...")
response = requests.get(url)
geojson_data = response.json()

# Convert to GeoDataFrame
print("Converting to GeoDataFrame...")
gdf = gpd.GeoDataFrame.from_features(geojson_data['features'])

# Set the coordinate reference system (typical for Australian data)
gdf.crs = "EPSG:4326"

# Print basic info
print(f"\nTotal suburbs: {len(gdf)}")
print(f"\nColumns: {gdf.columns.tolist()}")
print(f"\nFirst few suburb names:")
if 'vic_loca_2' in gdf.columns:
    print(gdf['vic_loca_2'].head(10))

# Calculate the center of Victoria for the map
center_lat = gdf.geometry.centroid.y.mean()
center_lon = gdf.geometry.centroid.x.mean()

print(f"\nCreating interactive map...")

# Create a folium map centered on Victoria
m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=7,
    tiles='OpenStreetMap',
    control_scale=True
)

# Add fullscreen option
plugins.Fullscreen().add_to(m)

# Style function for suburbs
def style_function(feature):
    return {
        'fillColor': '#3388ff',
        'color': '#000000',
        'weight': 0.5,
        'fillOpacity': 0.3
    }

def highlight_function(feature):
    return {
        'fillColor': '#ffff00',
        'color': '#000000',
        'weight': 2,
        'fillOpacity': 0.6
    }

# Add GeoJSON layer with suburb boundaries
folium.GeoJson(
    geojson_data,
    style_function=style_function,
    highlight_function=highlight_function,
    tooltip=folium.GeoJsonTooltip(
        fields=['vic_loca_2'],
        aliases=['Suburb:'],
        style="background-color: white; color: #333333; font-family: arial; font-size: 12px; padding: 10px;"
    ),
    # Make the layer clickable and follow suburb shape
    smooth_factor=1.0,
    popup=folium.GeoJsonPopup(
        fields=['vic_loca_2'],
        aliases=['Suburb:'],
        localize=True,
        style="background-color: white;"
    )
).add_to(m)

# Add custom CSS to remove blue outlines and improve label visibility
m.get_root().html.add_child(folium.Element('''
    <style>
        /* Remove ALL blue focus outlines from everything */
        * {
            outline: none !important;
        }
        
        .leaflet-marker-icon,
        .leaflet-marker-icon div,
        .suburb-label,
        .leaflet-popup,
        .leaflet-popup-content-wrapper,
        .leaflet-popup-content,
        .leaflet-container a,
        .leaflet-interactive,
        path,
        svg,
        canvas,
        .leaflet-control,
        .leaflet-control a,
        button {
            outline: none !important;
            border: none !important;
            box-shadow: none !important;
        }
        
        /* Remove focus outline from SVG paths (the suburb polygons) */
        .leaflet-interactive:focus {
            outline: none !important;
            outline-width: 0 !important;
            outline-offset: 0 !important;
        }
        
        /* Remove focus styles from all focusable elements */
        *:focus,
        *:active,
        *:focus-visible {
            outline: none !important;
            outline-width: 0 !important;
            box-shadow: none !important;
        }
        
        /* Hide labels at low zoom levels */
        .leaflet-zoom-animated {
            transition: opacity 0.3s;
        }
        
        /* Only show labels at higher zoom levels */
        .leaflet-container.leaflet-touch .leaflet-marker-pane .leaflet-marker-icon {
            opacity: 0;
        }
        
        /* Show labels when zoomed in (zoom level > 9) */
        .leaflet-container[data-zoom="9"] .suburb-label,
        .leaflet-container[data-zoom="10"] .suburb-label,
        .leaflet-container[data-zoom="11"] .suburb-label,
        .leaflet-container[data-zoom="12"] .suburb-label,
        .leaflet-container[data-zoom="13"] .suburb-label,
        .leaflet-container[data-zoom="14"] .suburb-label,
        .leaflet-container[data-zoom="15"] .suburb-label,
        .leaflet-container[data-zoom="16"] .suburb-label,
        .leaflet-container[data-zoom="17"] .suburb-label,
        .leaflet-container[data-zoom="18"] .suburb-label {
            opacity: 1 !important;
        }
    </style>
    <script>
        // Update zoom level on container for CSS targeting
        document.addEventListener('DOMContentLoaded', function() {
            setTimeout(function() {
                var map = document.querySelector('.folium-map');
                if (map && map._leaflet_id) {
                    var leafletMap = window[map._leaflet_id];
                    if (leafletMap) {
                        leafletMap.on('zoomend', function() {
                            var zoom = leafletMap.getZoom();
                            var container = leafletMap.getContainer();
                            container.setAttribute('data-zoom', zoom);
                        });
                        // Set initial zoom level
                        var zoom = leafletMap.getZoom();
                        leafletMap.getContainer().setAttribute('data-zoom', zoom);
                        
                        // Remove outline from all interactive elements when clicked
                        leafletMap.on('click', function(e) {
                            if (e.originalEvent && e.originalEvent.target) {
                                e.originalEvent.target.blur();
                            }
                        });
                    }
                }
            }, 100);
        });
    </script>
'''))


# Add suburb name labels at centroids with size filtering and zoom-based visibility
print("Adding suburb labels...")
label_count = 0
for idx, row in gdf.iterrows():
    suburb_name = row.get('vic_loca_2', '')
    if suburb_name and isinstance(suburb_name, str):
        try:
            centroid = row.geometry.centroid
            bounds = row.geometry.bounds  # (minx, miny, maxx, maxy)
            
            # Calculate approximate size of suburb
            width = bounds[2] - bounds[0]
            height = bounds[3] - bounds[1]
            area = width * height
            
            # Estimate text width (rough approximation: 6px per character at 8px font)
            text_width_degrees = len(suburb_name) * 0.0001  # Very rough approximation
            
            # Only add label if suburb is large enough to contain the text
            # This prevents labels from overflowing small suburbs
            if width > text_width_degrees and area > 0.00001:
                # Add a marker with the suburb name
                # Using DivIcon to create custom text labels with zoom-based visibility
                folium.Marker(
                    location=[centroid.y, centroid.x],
                    icon=folium.DivIcon(html=f'''
                        <div class="suburb-label" style="
                            font-size: 8px;
                            color: #000000;
                            font-weight: bold;
                            text-align: center;
                            white-space: nowrap;
                            text-shadow: 1px 1px 1px white, -1px -1px 1px white, 1px -1px 1px white, -1px 1px 1px white;
                            pointer-events: none;
                            user-select: none;
                            -webkit-user-select: none;
                            -moz-user-select: none;
                            -ms-user-select: none;
                        ">
                            {suburb_name}
                        </div>
                    ''')
                ).add_to(m)
                label_count += 1
        except Exception as e:
            pass

print(f"Added {label_count} suburb labels (filtered by size)")

# Save the map
output_file = 'victoria_suburbs_interactive.html'
m.save(output_file)
print(f"\n✓ Interactive map saved as: {output_file}")

# Open the map in default browser
file_path = os.path.abspath(output_file)
webbrowser.open('file://' + file_path)
print(f"✓ Opening map in browser...")

# Additional statistics
print(f"\n--- Data Summary ---")
print(f"Geographic bounds:")
print(f"  Longitude: {gdf.geometry.bounds['minx'].min():.2f} to {gdf.geometry.bounds['maxx'].max():.2f}")
print(f"  Latitude: {gdf.geometry.bounds['miny'].min():.2f} to {gdf.geometry.bounds['maxy'].max():.2f}")
print(f"\nGeometry types: {gdf.geometry.type.value_counts().to_dict()}")
print(f"\n--- Usage Instructions ---")
print("• Scroll to zoom in/out")
print("• Click and drag to pan around")
print("• Hover over suburbs to see their names")
print("• Suburb names are small by design - zoom in to read them clearly")
print("• Use the fullscreen button (top-left) for better viewing")
