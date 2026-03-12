import { useState } from 'react'
import '../styles/LocationCard.css'

export default function LocationCard({ location, weather, time, stats, description, globeRef, onClose }) {
	const [error, setError] = useState(null)

	const getWeatherDescription = (code) => {
		const codes = {
			0: '☀️ Clear',
			1: '🌤 Mainly clear',
			2: '⛅ Partly cloudy',
			3: '☁️ Overcast',
			45: '🌫 Foggy',
			48: '🌫 Depositing rime fog',
			51: '🌧 Light drizzle',
			53: '🌧 Moderate drizzle',
			55: '🌧 Dense drizzle',
			61: '🌧 Slight rain',
			63: '🌧 Moderate rain',
			65: '⛈ Heavy rain',
			71: '🌨 Slight snow',
			73: '🌨 Moderate snow',
			75: '🌨 Heavy snow',
			80: '🌧 Slight rain showers',
			81: '🌧 Moderate rain showers',
			82: '⛈ Violent rain showers',
			85: '🌨 Slight snow showers',
			86: '🌨 Heavy snow showers',
			95: '⛈ Thunderstorm',
			96: '⛈ Thunderstorm with slight hail',
			99: '⛈ Thunderstorm with heavy hail',
		}
		return codes[code] || '❓ Unknown'
	}

	return (
		<div className="location-card-inline">
			<div className="location-card" role="region" aria-label="Location details">
				<button className="card-close" onClick={onClose} title="Close">✕</button>

				<div className="card-header">
					<h2>{location.name || `${location.lat.toFixed(3)}, ${location.lon.toFixed(3)}`}</h2>
					<p className="card-coords">{location.lat.toFixed(4)}°N, {location.lon.toFixed(4)}°E</p>
				</div>

				<div className="card-content">
					{weather && (
						<div className="card-section">
							<h3>🌍 Weather</h3>
							<p className="weather-desc">{getWeatherDescription(weather.weatherCode)}</p>
							<div className="weather-stats">
								<span>🌡 {weather.temperatureC}°C</span>
								<span>💨 {weather.windSpeed} km/h</span>
							</div>
						</div>
					)}

					{time && (
						<div className="card-section">
							<h3>🕐 Local Time</h3>
							<p className="time-text">
								{new Date(time.dateTime).toLocaleString('en-US', { 
									weekday: 'short',
									year: 'numeric',
									month: 'short',
									day: 'numeric',
									hour: '2-digit',
									minute: '2-digit',
									second: '2-digit',
									timeZone: time.timeZone,
								})}
							</p>
							<p className="timezone">{time.timeZone}</p>
						</div>
					)}


					{stats && (
						<div className="card-section">
							<h3>🗺️ Terrain & Population</h3>
							<div className="weather-stats">
								<span>⛰️ Elevation: {stats.elevation_m != null ? `${Math.round(stats.elevation_m)} m` : '—'}</span>
								<span>👥 Density: {stats.population_density_km2 != null ? `${Math.round(stats.population_density_km2)} /km²` : '—'}</span>
							</div>
						</div>
					)}

					{description && (
						<div className="card-section">
							<h3>📖 About</h3>
							<p style={{ color: '#e6ecff', fontSize: '13px', lineHeight: 1.5 }}>{description}</p>
						</div>
					)}

					{error && <div className="card-error">{error}</div>}
				</div>

			</div>
		</div>
	)
}
