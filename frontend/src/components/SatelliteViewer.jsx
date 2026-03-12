import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

export default function SatelliteViewer({ lat, lon, assessment, bufferKm }) {
  const mapRef = useRef(null)
  const containerRef = useRef(null)
  const circleLayerRef = useRef(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!lat || !lon || !containerRef.current || mapRef.current) return

    let cancelled = false

    const map = L.map(containerRef.current, {
      center: [lat, lon],
      zoom: 12,
      minZoom: 3,
      maxZoom: 22,
      zoomControl: true,
      attributionControl: false,
      dragging: true,
      scrollWheelZoom: true,
      doubleClickZoom: true,
      touchZoom: true,
      boxZoom: true,
      zoomSnap: 0.5,
      zoomDelta: 0.5,
      worldCopyJump: true,
      maxBounds: [[-90, -180], [90, 180]],
      maxBoundsViscosity: 0.5
    })

    mapRef.current = map

    const satelliteTile = L.tileLayer('', {
      maxZoom: 22,
      minZoom: 3,
      tileSize: 256,
      updateWhenZooming: false,
      keepBuffer: 8,
      bounds: [[-90, -180], [90, 180]],
      noWrap: false
    })
    
    const labelsTile = L.tileLayer('https://{s}.basemaps.cartocdn.com/light_only_labels/{z}/{x}/{y}.png', {
      maxZoom: 22,
      minZoom: 3,
      attribution: '©OpenStreetMap, ©CartoDB'
    })

    const loadImagery = async () => {
      try {
        const res = await fetch(`/api/satellite-imagery?lat=${lat}&lon=${lon}&zoom=10&resolution=high`)
        const data = await res.json()

        if (cancelled || !mapRef.current || mapRef.current !== map) return

        // Use fallback tile if backend unavailable or no URL provided
        const tileUrl = data?.success && data?.tile_url
          ? data.tile_url
          : 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'

        satelliteTile.setUrl(tileUrl)
        satelliteTile.addTo(map)
        labelsTile.addTo(map)
        setLoading(false)

        // Display optimal location marker
        const score = assessment?.overall_suitability_score || 0
        let color = '#10b981'
        if (score < 85) color = '#3b82f6'
        if (score < 70) color = '#f59e0b'
        if (score < 55) color = '#ef4444'
        if (score < 40) color = '#991b1b'

        const iconHtml = `
          <div style="
            width: 48px;
            height: 48px;
            background: ${color};
            border: 5px solid white;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            color: white;
            font-size: 24px;
            box-shadow: 0 4px 16px rgba(0,0,0,0.5);
            transform: translate(-50%, -50%);
            animation: pulse 2s ease-in-out infinite;
          ">★</div>
          <style>@keyframes pulse { 0%, 100% { transform: translate(-50%, -50%) scale(1); } 50% { transform: translate(-50%, -50%) scale(1.1); } }</style>
        `

        const icon = L.divIcon({
          html: iconHtml,
          className: '',
          iconSize: [48, 48],
          iconAnchor: [24, 24]
        })

        const marker = L.marker([lat, lon], { icon }).addTo(map)

        marker.bindPopup(`
          <div style="font-family: system-ui; padding: 12px;">
            <strong style="font-size: 16px; color: ${color};">
              🏆 OPTIMAL SITE
            </strong><br/>
            <span style="font-size: 11px; color: #666;">
              ${lat.toFixed(5)}°, ${lon.toFixed(5)}°
            </span><br/>
            <span style="font-size: 14px; color: ${color}; font-weight: 600; margin-top: 4px; display: block;">
              Score: ${score.toFixed(1)}/100
            </span><br/>
            <span style="font-size: 12px; color: #888;">
              ${assessment?.suitability_level || 'Excellent'}
            </span>
          </div>
        `, { closeButton: false })

        marker.openPopup()

        if (assessment && bufferKm) {
          const circle = L.circle([lat, lon], {
            radius: bufferKm * 1000,
            color: color,
            fillColor: color,
            fillOpacity: 0.15,
            weight: 2,
            opacity: 0.6
          }).addTo(map)

          circleLayerRef.current = circle

          circle.bindPopup(`
            <div style="font-family: system-ui; padding: 8px;">
              <strong style="font-size: 14px;">Assessment Area</strong><br/>
              <span style="font-size: 12px; color: #666;">Radius: ${bufferKm.toFixed(1)} km</span><br/>
              <span style="font-size: 13px; color: ${color}; font-weight: 600;">
                Score: ${score}/100 - ${assessment.suitability_level}
              </span>
            </div>
          `)

          map.fitBounds(circle.getBounds(), { padding: [50, 50] })
        }
      } catch (err) {
        // Fallback to open-source satellite tiles if backend fails
        console.warn('Backend unavailable, using fallback satellite tiles:', err)
        if (cancelled || !mapRef.current || mapRef.current !== map) return
        const fallbackUrl = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
        satelliteTile.setUrl(fallbackUrl)
        satelliteTile.addTo(map)
        labelsTile.addTo(map)
        setLoading(false)
      }
    }

    loadImagery()

    return () => {
      cancelled = true
      if (circleLayerRef.current) {
        circleLayerRef.current.remove()
        circleLayerRef.current = null
      }
      if (mapRef.current) {
        mapRef.current.remove()
        mapRef.current = null
      }
    }
  }, [lat, lon, assessment, bufferKm])

  return (
    <>
      <div className="satellite-viewer-active" ref={containerRef} style={{ width: '100vw', height: '100vh', position: 'fixed', top: 0, left: 0, margin: 0, padding: 0, zIndex: 0 }} />
      {loading && <div style={{ position: 'fixed', top: '50%', left: '50%', transform: 'translate(-50%,-50%)', color: '#fff', background: 'rgba(0,0,0,0.8)', padding: '20px', borderRadius: '8px', zIndex: 9999 }}>Loading...</div>}
      <style>{`
        * { margin: 0 !important; padding: 0 !important; box-sizing: border-box !important; }
        body, html, #root, .app-container { 
          width: 100vw !important; 
          height: 100vh !important; 
          margin: 0 !important; 
          padding: 0 !important; 
          overflow: hidden !important; 
          background: #000 !important;
          position: fixed !important;
          top: 0 !important;
          left: 0 !important;
          right: 0 !important;
          bottom: 0 !important;
        }
        .satellite-viewer-active {
          width: 100vw !important; 
          height: 100vh !important; 
          position: fixed !important;
          top: 0 !important;
          left: 0 !important;
          right: 0 !important;
          bottom: 0 !important;
          margin: 0 !important;
          padding: 0 !important;
        }
        .leaflet-container { 
          width: 100vw !important; 
          height: 100vh !important; 
          margin: 0 !important; 
          padding: 0 !important; 
          background: #000 !important; 
          cursor: grab !important;
          image-rendering: -webkit-optimize-contrast !important;
          image-rendering: crisp-edges !important;
          position: fixed !important;
          top: 0 !important;
          left: 0 !important;
          right: 0 !important;
          bottom: 0 !important;
        }
        .leaflet-container.leaflet-drag-target { cursor: grabbing !important; }
        .leaflet-tile-container img { 
          image-rendering: -webkit-optimize-contrast !important;
          image-rendering: crisp-edges !important;
          filter: contrast(1.1) saturate(1.1) sharpen(1) !important;
        }
        .leaflet-tile { 
          image-rendering: -webkit-optimize-contrast !important;
          image-rendering: crisp-edges !important;
        }
        .leaflet-control-zoom { margin: 10px !important; }
      `}</style>
    </>
  )
}
