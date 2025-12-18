from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import osm
import os

app = Flask(__name__)
CORS(app)

OUTPUT_DIR = os.path.join(os.getcwd(), 'output')
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

@app.route('/api/generate', methods=['POST'])
def generate_map():
    data = request.json
    place = data.get('place')
    radius = data.get('radius', 700)
    lat = data.get('lat')
    lon = data.get('lon')
    country_name = data.get('country')
    show_marker = data.get('show_marker', False)
    
    if not place and not (lat and lon):
        return jsonify({"error": "Missing place or coordinates"}), 400
    
    # If lat/lon provided, use them, but we still need a 'place' name for the file/title
    if not place:
        place = f"{lat},{lon}"

    try:
        result = osm.main(
            place=place,
            radius=radius,
            base_dir=OUTPUT_DIR,
            latitude=lat,
            longitude=lon,
            country_name=country_name,
            show_marker=show_marker
        )
        
        if result['success']:
            # Return the URL to access the image
            filename = os.path.basename(result['png_path'])
            svg_filename = os.path.basename(result['svg_path'])
            return jsonify({
                "success": True,
                "image_url": f"/api/images/{svg_filename}", # Use SVG for preview
                "svg_url": f"/api/images/{svg_filename}",
                "png_url": f"/api/images/{filename}",      # Keep PNG for download
                "details": result
            })
        else:
            return jsonify(result), 500
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/images/<filename>')
def get_image(filename):
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        return jsonify({"error": "File not found"}), 404
    return send_file(file_path)

if __name__ == '__main__':
    app.run(debug=True, port=5001)
