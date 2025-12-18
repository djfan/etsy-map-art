# Etsy Map Art Generator

A hybrid web application for generating beautiful, minimalist map art from OpenStreetMap data. Perfect for creating custom digital prints or physical posters.

## Features

- **Dynamic Search**: Find any location worldwide using Nominatim geocoding.
- **Custom Radius**: Adjust the map zoom level dynamically.
- **Premium Aesthetics**: Renders roads, water bodies, and parks with a minimalist design.
- **Target Marker**: Optional red marker for specific searched addresses.
- **High Quality**: Generates vector SVG files and high-resolution PNGs.
- **Fast Preview**: Instant SVG preview in the browser.

## Tech Stack

- **Frontend**: Next.js, React, Mapbox GL JS, Tailwind CSS.
- **Backend**: Python, Flask, Flask-CORS.
- **Data**: OpenStreetMap (via Overpass API).
- **Processing**: Osmium, Shapely, PyProj.
- **Rendering**: Svgwrite, Svglib.

## Setup Instructions

### Backend (Python)

1. Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the Flask server:
   ```bash
   python3 app.py
   ```
   The backend runs on `http://127.0.0.1:5001`.

### Frontend (Next.js)

1. Navigate to the web-app directory:
   ```bash
   cd web-app
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Create a `.env.local` file and add your Mapbox token:
   ```
   NEXT_PUBLIC_MAPBOX_TOKEN=your_mapbox_token_here
   ```
4. Run the development server:
   ```bash
   npm run dev
   ```
   The frontend runs on `http://localhost:3000`.

## Deployment

### Backend
Can be deployed to platforms like **Railway**, **Render**, or a **VPS**. Ensure `libmagic` and `cairo` (optional) are installed on the host system.

### Frontend
Best deployed on **Vercel** or **Netlify**. Ensure the `NEXT_PUBLIC_MAPBOX_TOKEN` environment variable is set in your deployment settings.

## License
MIT
