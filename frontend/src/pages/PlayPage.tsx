import { MapContainer, TileLayer } from 'react-leaflet'

const USF_CENTER: [number, number] = [28.062722, -82.413249] // lat, lng

export default function PlayPage() {
  return (
    <MapContainer center={USF_CENTER} zoom={16} className="h-[500px] w-full">
      <TileLayer
        url={`https://basemaps.cartocdn.com/rastertiles/voyager_labels_under/{z}/{x}/{y}{r}.png?key=${import.meta.env.VITE_CARTO_KEY}`}
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
      />
    </MapContainer>
  )
}
