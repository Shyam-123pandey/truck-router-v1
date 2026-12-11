import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { RISK, clock } from '../risk'

export default function MapView({ plan, selected, onSelect, hour, layer }) {
  const el = useRef(null)
  const refs = useRef({})

  useEffect(() => {
    const map = L.map(el.current, { preferCanvas: true }).setView([40.5, -96], 5)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map)
    map.createPane('heat').style.zIndex = 350 // under routes and markers
    refs.current = {
      map,
      renderer: L.canvas({ pane: 'heat' }),
      heat: L.layerGroup().addTo(map),
      routes: L.layerGroup().addTo(map),
    }
    return () => map.remove()
  }, [])

  // Create the heat circles once per plan
  useEffect(() => {
    if (!plan) return
    const { map, heat, renderer } = refs.current
    heat.clearLayers()
    refs.current.cells = plan.heatmap.map((cell) => ({
      cell,
      circle: L.circle([cell.lat, cell.lon], {
        radius: 28000, stroke: false, interactive: false, renderer,
      }).addTo(heat),
    }))
    map.fitBounds(L.latLngBounds(plan.routes.flatMap((r) => r.points)), { padding: [30, 30] })
  }, [plan])

  // The slider only restyles circles, so it stays smooth
  useEffect(() => {
    refs.current.cells?.forEach(({ cell, circle }) => {
      const level = layer === 'all'
        ? Math.max(cell.wind[hour], cell.precip[hour])
        : cell[layer][hour]
      circle.setStyle({ fillColor: RISK[level].color, fillOpacity: 0.18 + level * 0.1 })
    })
  }, [plan, hour, layer])

  useEffect(() => {
    if (!plan) return
    const group = refs.current.routes
    group.clearLayers()
    const ordered = [...plan.routes].sort((a) => (a.id === selected ? 1 : -1))
    ordered.forEach((r) => {
      const active = r.id === selected
      L.polyline(r.points, {
        color: active ? '#003660' : '#737780', weight: active ? 6 : 4,
      }).bindTooltip(`Route ${r.id}`, { sticky: true })
        .on('click', () => onSelect(r.id)).addTo(group)
    })
    plan.routes.find((r) => r.id === selected).checkpoints.forEach((c) => {
      L.circleMarker([c.lat, c.lon], {
        radius: 6, color: '#fff', weight: 2, fillColor: RISK[c.risk].color, fillOpacity: 1,
      }).bindTooltip(
        `Mile ${Math.round(c.mile)}, ETA ${clock(c.eta)}<br>${RISK[c.risk].label}, wind ${c.wind_mph} mph` +
        `<br>Rain ${c.rain_in_hr}, snow ${c.snow_in_hr} in/hr`,
      ).addTo(group)
    })
  }, [plan, selected, onSelect])

  return <div ref={el} className="map" />
}
