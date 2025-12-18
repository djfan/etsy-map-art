import os
from PIL import Image

import sys
import ctypes
import ctypes.util

try:
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPM
    SVGLIB_AVAILABLE = True
    print("Successfully imported svglib.")
except Exception as e:
    SVGLIB_AVAILABLE = False
    print(f"Warning: svglib not available. Error: {e}")


def convert_svg_to_raster(svg_file, output_format='png'):
    # Get the base name of the file (without extension)
    base_name = os.path.splitext(svg_file)[0]
    
    if output_format.lower() == 'png':
        if SVGLIB_AVAILABLE:
            try:
                print("Attempting PNG conversion using svglib...")
                output_file = f"{base_name}.png"
                drawing = svg2rlg(svg_file)
                renderPM.drawToFile(drawing, output_file, fmt="PNG")
                print(f"PNG file created using svglib: {output_file}")
                return
            except Exception as e:
                print(f"Error converting to PNG with svglib: {e}")
        
        # Fallback to ImageMagick if svglib fails or is missing
        try:
            print("Attempting PNG conversion using ImageMagick fallback...")
            output_file = f"{base_name}.png"
            import subprocess
            cmd = ["magick", "-background", "white", svg_file, "-flatten", "-colorspace", "sRGB", output_file]
            subprocess.run(cmd, check=True, capture_output=True)
            if os.path.exists(output_file):
                print(f"PNG file created using ImageMagick fallback: {output_file}")
                return
        except:
            pass
        
        print("Falling back to JPEG conversion...")
        output_format = 'jpeg'


    
    if output_format.lower() in ['jpeg', 'jpg']:
        try:
            # Convert SVG to JPEG using Pillow
            output_file = f"{base_name}.jpg"
            with Image.open(svg_file) as img:
                img.convert('RGB').save(output_file, 'JPEG')
            print(f"JPEG file created: {output_file}")
        except Exception as e:
            print(f"Error converting to JPEG: {e}")
            print("Unable to convert SVG to either PNG or JPEG.")

# Usage
# svg_file = "Friedrich-Ebert-Platz_Nuremberg.svg"  # Replace with your SVG file path
# convert_svg_to_raster(svg_file, output_format='png')  # Or 'jpeg' if you prefer

