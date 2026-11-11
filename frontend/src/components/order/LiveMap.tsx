import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import { apiClient } from '@/api/client';
import { Navigation, Clock } from 'lucide-react';


// Fix for missing default Leaflet marker icons in Vite
const customIcon = L.divIcon({
  className: 'bg-transparent',
  html: `<div class="w-6 h-6 bg-primary rounded-full border-4 border-white shadow-lg animate-pulse"></div>`,
  iconSize: [24, 24],
  iconAnchor: [12, 12],
});

interface LiveMapProps {
  orderId: string;
  isRider: boolean;
  initialLat?: number;
  initialLng?: number;
}

function ResizeHandler() {
  const map = useMap();
  useEffect(() => {
    // Recalculate map size after the container mounts and lays out
    const timer = setTimeout(() => map.invalidateSize(), 100);
    return () => clearTimeout(timer);
  }, [map]);
  return null;
}

export function LiveMap({ orderId, isRider, initialLat = 7.6211, initialLng = 5.2214 }: LiveMapProps) {
  const [position, setPosition] = useState<[number, number]>([initialLat, initialLng]);
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date());

  // --- RIDER LOGIC: Get GPS and send to backend ---
  useEffect(() => {
    if (!isRider) return;

    const updateLocation = (lat: number, lng: number) => {
      setPosition([lat, lng]);
      setLastUpdated(new Date());
      // Send to backend (fire and forget)
      apiClient.patch('/riders/location', { lat, lng }).catch(console.error);
    };

    navigator.geolocation.getCurrentPosition(
      (pos) => updateLocation(pos.coords.latitude, pos.coords.longitude),
      (err) => console.error("GPS Error:", err)
    );

    const watchId = navigator.geolocation.watchPosition(
      (pos) => updateLocation(pos.coords.latitude, pos.coords.longitude),
      (err) => console.error("GPS Error:", err),
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    );

    return () => navigator.geolocation.clearWatch(watchId);
  }, [isRider]);

  // --- BUYER LOGIC: Listen to WebSocket ---
  useEffect(() => {
    if (isRider) return;

    const token = localStorage.getItem('access_token');
    if (!token) return;

    // ✅ FIX: Dynamic WebSocket URL
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}/ws/orders/${orderId}?token=${token}`;
    
    const ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        if (payload.event === 'rider_location') {
          setPosition([parseFloat(payload.data.lat), parseFloat(payload.data.lng)]);
          setLastUpdated(new Date());
        }
      } catch (err) {
        console.error("WS parse error", err);
      }
    };

    return () => ws.close();
  }, [orderId, isRider]);

  // Format coordinates for display
  const latFormatted = position[0].toFixed(5);
  const lngFormatted = position[1].toFixed(5);
  
  // Google Maps link
  const googleMapsUrl = `https://www.google.com/maps?q=${latFormatted},${lngFormatted}`;

  return (
    <div className="h-64 md:h-80 w-full rounded-card overflow-hidden border border-gray-200 dark:border-zinc-800 z-0 relative shadow-sm">
      <MapContainer center={position} zoom={15} scrollWheelZoom={false} style={{ height: '400px', width: '100%' }}>
        <ResizeHandler />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Marker position={position} icon={customIcon}>
          
          {/* Custom Styled Popup */}
          <Popup className="custom-popup">
            <div className="p-1 min-w-45">
              <h3 className="font-bold text-gray-900 flex items-center gap-1.5 mb-2 border-b pb-1.5">
                <Navigation className="w-4 h-4 text-primary" />
                {isRider ? 'Your Location' : 'Rider Location'}
              </h3>
              
              <div className="text-xs space-y-1.5 text-gray-600">
                <p><strong>Lat:</strong> {latFormatted}</p>
                <p><strong>Lng:</strong> {lngFormatted}</p>
                <p className="flex items-center gap-1 text-gray-400">
                  <Clock className="w-3 h-3" />
                  {lastUpdated.toLocaleTimeString()}
                </p>
              </div>

              <a 
                href={googleMapsUrl} 
                target="_blank" 
                rel="noreferrer"
                className="mt-3 block text-center w-full bg-gray-100 hover:bg-gray-200 text-gray-800 text-xs font-semibold py-1.5 rounded transition-colors"
              >
                Open in Google Maps
              </a>
            </div>
          </Popup>

        </Marker>
      </MapContainer>
    </div>
  );
}