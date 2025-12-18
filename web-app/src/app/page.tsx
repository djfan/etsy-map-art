'use client';

import React, { useState, useRef, useCallback } from 'react';
import Map, { NavigationControl, GeolocateControl } from 'react-map-gl/mapbox';
import 'mapbox-gl/dist/mapbox-gl.css';
import { Loader2, Map as MapIcon, Download, AlertCircle } from 'lucide-react';

const MAPBOX_TOKEN = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;

export default function Home() {
  const [viewState, setViewState] = useState({
    longitude: 2.3522,
    latitude: 48.8566,
    zoom: 12
  });
  const [searchCity, setSearchCity] = useState('');
  const [customName, setCustomName] = useState('');
  const [country, setCountry] = useState('');
  const [isSearched, setIsSearched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [searching, setSearching] = useState(false);

  const handleSearch = async () => {
    if (!searchCity) return;
    setSearching(true);
    try {
      const response = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(searchCity)}`);
      const data = await response.json();
      if (data && data.length > 0) {
        const { lat, lon } = data[0];
        const name = data[0].display_name.split(',')[0];
        setCustomName(name);
        if (data[0].address && data[0].address.country) {
          setCountry(data[0].address.country);
        }
        setIsSearched(true);
        setViewState({
          ...viewState,
          latitude: parseFloat(lat),
          longitude: parseFloat(lon),
          zoom: 12
        });
        // Also update the map title to the searched city name (first part)
      }
    } catch (err) {
      console.error("Search error:", err);
    } finally {
      setSearching(false);
    }
  };
  const [result, setResult] = useState<{ svg_url: string; image_url: string; png_url: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Calculate radius based on zoom level
  // meters_per_pixel = 156543.03392 * Math.cos(lat * Math.PI / 180) / Math.pow(2, zoom)
  const calculateRadius = () => {
    const metersPerPixel = 156543.03392 * Math.cos(viewState.latitude * Math.PI / 180) / Math.pow(2, viewState.zoom);
    // The blue box is 400px wide, so the radius is roughly 200px
    const radius = Math.round(200 * metersPerPixel);
    return Math.min(radius, 10000);
  };

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    setResult(null);

    const radius = calculateRadius();

    try {
      const response = await fetch('/api/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          lat: viewState.latitude,
          lon: viewState.longitude,
          radius: radius,
          place: customName || `Map_${viewState.latitude.toFixed(4)}_${viewState.longitude.toFixed(4)}`,
          country: country,
          show_marker: isSearched
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to generate map');
      }

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  };

  if (!MAPBOX_TOKEN) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-100">
        <div className="p-8 bg-white rounded-lg shadow-md max-w-md text-center">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h1 className="text-xl font-bold mb-2">Mapbox Token Missing</h1>
          <p className="text-gray-600 mb-4">
            Please add your Mapbox token to <code className="bg-gray-200 px-1 rounded">.env.local</code> as <code className="bg-gray-200 px-1 rounded">NEXT_PUBLIC_MAPBOX_TOKEN</code>.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen w-screen flex-col md:flex-row">
      {/* Sidebar / Controls */}
      <div className="w-full md:w-80 bg-white p-6 shadow-xl z-10 flex flex-col gap-6 overflow-y-auto">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2 text-gray-800">
            <MapIcon className="w-8 h-8 text-blue-600" />
            Etsy Map Gen
          </h1>
          <p className="text-sm text-gray-500 mt-1">Select a location and generate print-ready art.</p>
        </div>

        <div className="space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Search Location</label>
            <div className="flex gap-2">
              <input
                type="text"
                value={searchCity}
                onChange={(e) => setSearchCity(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                placeholder="e.g. New York, Tokyo..."
                className="flex-1 p-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 outline-none text-gray-800 text-sm"
              />
              <button
                onClick={handleSearch}
                disabled={searching}
                className="px-3 py-2 bg-gray-800 text-white rounded-md hover:bg-gray-700 disabled:bg-gray-400 transition-colors text-sm font-medium"
              >
                {searching ? '...' : 'Go'}
              </button>
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-700">Map Title</label>
            <input
              type="text"
              value={customName}
              onChange={(e) => setCustomName(e.target.value)}
              placeholder="Enter city name..."
              className="w-full p-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none text-gray-800"
            />
          </div>

          <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
            <h3 className="font-semibold text-gray-700 mb-2">Current View</h3>
            <div className="text-sm space-y-1 text-gray-600">
              <p>Lat: {viewState.latitude.toFixed(4)}</p>
              <p>Lon: {viewState.longitude.toFixed(4)}</p>
              <p>Radius: {calculateRadius()}m</p>
            </div>
          </div>

          <button
            onClick={handleGenerate}
            disabled={loading}
            className="w-full py-3 px-4 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg shadow transition-colors flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <MapIcon className="w-5 h-5" />}
            {loading ? 'Generating...' : 'Generate Art'}
          </button>

          {error && (
            <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg border border-red-200">
              {error}
            </div>
          )}
        </div>

        {result && (
          <div className="mt-auto pt-6 border-t border-gray-100">
            <h3 className="font-semibold text-gray-800 mb-3">Result</h3>
            <div className="aspect-[3/4] bg-gray-100 rounded-lg overflow-hidden mb-3 border border-gray-200 relative group">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={result.image_url} alt="Generated Map" className="w-full h-full object-cover" />
              <div className="absolute inset-0 bg-black/0 group-hover:bg-black/10 transition-colors" />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <a
                href={result.png_url}
                download
                className="flex items-center justify-center gap-2 py-2 px-3 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded text-sm font-medium transition-colors"
              >
                <Download className="w-4 h-4" /> PNG
              </a>
              <a
                href={result.svg_url}
                download
                className="flex items-center justify-center gap-2 py-2 px-3 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded text-sm font-medium transition-colors"
              >
                <Download className="w-4 h-4" /> SVG
              </a>
            </div>
          </div>
        )}
      </div>

      {/* Map Area */}
      <div className="flex-1 relative bg-gray-200">
        <Map
          {...viewState}
          onMove={evt => setViewState(evt.viewState)}
          style={{ width: '100%', height: '100%' }}
          mapStyle="mapbox://styles/mapbox/light-v11"
          mapboxAccessToken={MAPBOX_TOKEN}
        >
          <NavigationControl position="top-right" />
          <GeolocateControl position="top-right" />
        </Map>

        {/* Overlay to show the print area approximation (optional) */}
        <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
          <div className="w-[400px] h-[533px] border-2 border-blue-500/50 rounded-lg shadow-2xl shadow-blue-500/20" />
        </div>
      </div>
    </div>
  );
}
