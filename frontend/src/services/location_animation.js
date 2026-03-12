// Location animation helpers for Globe.gl
// Usage: import { animateLocation } from '../services/location_animation'
// Call after user selects a location; pass the Globe.gl instance and coordinates.

/**
 * Add or update a red marker on the globe.
 * Keeps any existing markers unless replace=true.
 */
export function addMarker(globe, { lat, lon }, { replace = true, color = '#ff2d2d' } = {}) {
	if (!globe || lat == null || lon == null) return
	const current = Array.isArray(globe.pointsData()) ? globe.pointsData() : []
	const next = replace ? [] : current.slice()
	next.push({ lat, lng: lon, size: 0.6, color })
	globe
		.pointsData(next)
		.pointAltitude('size')
		.pointColor('color')
		.pointRadius(0.15)
}

export function pulseAt(globe, { lat, lon }, {
	color = (t) => `rgba(255,45,45,${1 - t})`,
	maxRadius = 5,
	speed = 2.0,
	repeatPeriod = 2000,
} = {}) {
	if (!globe || lat == null || lon == null) return
	globe
		.ringsData([{ lat, lng: lon }])
		.ringColor(() => color)
		.ringMaxRadius(() => maxRadius)
		.ringPropagationSpeed(() => speed)
		.ringRepeatPeriod(() => repeatPeriod)
}

/**
 * Smoothly move/zoom camera to a location.
 */
export function focusOn(globe, { lat, lon }, { altitude = 0.9, duration = 1600 } = {}) {
	if (!globe || lat == null || lon == null) return
	try {
		globe.pointOfView({ lat, lng: lon, altitude }, duration)
	} catch (_) {
		// Ignore if globe not ready yet
	}
}

/**
 * Clear transient effects like rings.
 */
export function clearEffects(globe) {
	if (!globe) return
	globe.ringsData([])
}

/**
 * Fetch lightweight weather info from Open‑Meteo (no API key required).
 */
export async function fetchWeather({ lat, lon }) {
	try {
		const url = `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current=temperature_2m,weather_code,wind_speed_10m`
		const res = await fetch(url)
		if (!res.ok) throw new Error('weather http')
		const data = await res.json()
		const cur = data.current || {}
		return {
			temperatureC: cur.temperature_2m,
			weatherCode: cur.weather_code,
			windSpeed: cur.wind_speed_10m,
			source: 'open-meteo',
		}
	} catch (e) {
		return null
	}
}

/**
 * Fetch local time via timeapi.io (no key). Falls back to client time.
 */
export async function fetchLocalTime({ lat, lon }) {
	try {
		const res = await fetch(`https://timeapi.io/api/Time/current/coordinate?latitude=${lat}&longitude=${lon}`)
		if (!res.ok) throw new Error('time http')
		const t = await res.json()
		return {
			dateTime: t.dateTime || t.time || null,
			timeZone: t.timeZone || null,
			source: 'timeapi.io',
		}
	} catch {
		const now = new Date().toISOString()
		return { dateTime: now, timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone, source: 'fallback' }
	}
}

/**
 * High-level orchestrator: add marker, pulse, zoom, and fetch aux data.
 * Returns { weather, time } so caller can display details.
 */
export async function animateLocation(globe, location, options = {}) {
	if (!globe || !location) return { weather: null, time: null }
	addMarker(globe, location, options.marker)
	pulseAt(globe, location, options.pulse)
	focusOn(globe, location, options.view)
	const [weather, time] = await Promise.all([
		options.fetchWeather === false ? null : fetchWeather(location),
		options.fetchTime === false ? null : fetchLocalTime(location),
	])
	return { weather, time }
}

/**
 * Surreal "fly into" effect: progressive zoom to ultra-close altitude.
 */
export async function flyInto(globe, { lat, lon }, { duration = 2500 } = {}) {
	if (!globe) return
	
	const start = performance.now()
	const animate = (now) => {
		const progress = Math.min((now - start) / duration, 1)
		const eased = 1 - Math.pow(1 - progress, 3)
		const altitude = 0.9 * (1 - eased) + 0.02 * eased
		globe.pointOfView({ lat, lng: lon, altitude }, 0)
		if (progress < 1) requestAnimationFrame(animate)
	}
	requestAnimationFrame(animate)
}

/**
 * Utility to drive the animation from a React effect in GlobeViewer:
 *
 * useEffect(() => {
 *   if (globeRef.current && selectedLocation) {
 *     animateLocation(globeRef.current, { lat: selectedLocation.lat, lon: selectedLocation.lon })
 *   }
 * }, [selectedLocation])
 */

// The file is meant to integrate javascript libraries to animate locations beside the globe interface.
//The Implementation will start once a user picks the location from the search suggestions.
//Animations include a pop-up marker and a zoom-in effect to the selected location.
//We give data to the frontend about the location such  as latitude and longitude to the animation functions.
//We can also give local time, weather, or any other relevant data to enhance the animation experience.
