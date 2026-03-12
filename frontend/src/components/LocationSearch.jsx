import { useState, useEffect } from 'react'
import '../styles/location-search.css'
import {
  loadGoogleMapsScript,
  loadPlacesWebComponent,
  getLocationPredictions,
  getPlaceDetails,
  searchKenyaLocations,
} from '../services/find_location'

export default function LocationSearch({ value, onChange, onLocationChange }) {
  const [searchTerm, setSearchTerm] = useState(value || '')
  const [suggestions, setSuggestions] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [showDropdown, setShowDropdown] = useState(false)
  const [useGooglePlaces, setUseGooglePlaces] = useState(false)
  const [useWebComponent, setUseWebComponent] = useState(false)

  // Initialize Google Places + web component on mount
  useEffect(() => {
    loadGoogleMapsScript()
      .then((success) => {
        setUseGooglePlaces(success)
        return success ? loadPlacesWebComponent() : false
      })
      .then((wc) => {
        setUseWebComponent(!!wc)
        if (!wc) {
          console.log('Using fallback location search')
        }
      })
  }, [])

  // Attach web component selection handler
  useEffect(() => {
    if (!useWebComponent) return
    const acEl = document.getElementById('gmpx-loc-ac')
    if (!acEl) return

    const onSelect = async (e) => {
      const place = e.detail?.place
      if (!place) return

      // Ensure we have id/displayName/location
      try {
        if (typeof place.fetchFields === 'function') {
          await place.fetchFields({ fields: ['id', 'displayName', 'location'] })
        }
      } catch {}

      const name = place.displayName?.text || place.displayName || place.formattedAddress || searchTerm
      setSearchTerm(name || '')
      onChange?.(name || '')

      let lat = null, lon = null
      if (place.location && typeof place.location.lat === 'function') {
        lat = place.location.lat()
        lon = place.location.lng()
      }
      if (!lat && place.geometry?.location) {
        lat = place.geometry.location.lat()
        lon = place.geometry.location.lng()
      }

      if ((!lat || !lon) && place.id) {
        const details = await getPlaceDetails(place.id)
        if (details) {
          lat = details.lat; lon = details.lon
        }
      }

      if (lat != null && lon != null && onLocationChange) {
        onLocationChange({ lat, lon })
      }
    }

    acEl.addEventListener('gmpx-place-select', onSelect)
    return () => acEl.removeEventListener('gmpx-place-select', onSelect)
  }, [useWebComponent, onChange, onLocationChange, searchTerm])

  // Handle search input with improved multi-source searching
  useEffect(() => {
    if (typeof searchTerm !== 'string' || searchTerm.trim() === '') {
      setSuggestions([])
      setShowDropdown(false)
      return
    }

    setIsLoading(true)

    const fetchSuggestions = async () => {
      let results = []

      try {
        // Get predictions from all available sources
        results = await getLocationPredictions(searchTerm)
      } catch (error) {
        console.error('Error fetching predictions:', error)
        // Fallback to local Kenya locations
        results = searchKenyaLocations(searchTerm).slice(0, 15)
      }

      setSuggestions(results || [])
      setShowDropdown(true)
      setIsLoading(false)
    }

    const timer = setTimeout(fetchSuggestions, 300)
    return () => clearTimeout(timer)
  }, [searchTerm, useGooglePlaces])

  const handleInputChange = (e) => {
    setSearchTerm(e.target.value ?? '')
  }

  const handleSelectLocation = async (suggestion) => {
    setSearchTerm(suggestion.name)
    onChange(suggestion.name)
    setShowDropdown(false)

    // Get detailed coordinates
    let coordinates = null

    if (useGooglePlaces && suggestion.place_id) {
      try {
        const details = await getPlaceDetails(suggestion.place_id)
        if (details) {
          coordinates = { lat: details.lat, lon: details.lon }
        }
      } catch (error) {
        console.error('Error fetching place details:', error)
      }
    }

    // Fallback to suggestion coordinates if available
    if (!coordinates && suggestion.lat && suggestion.lon) {
      coordinates = { lat: suggestion.lat, lon: suggestion.lon }
    }

    if (coordinates && onLocationChange) {
      onLocationChange(coordinates)
    }

    setSuggestions([])
  }

  const handleClear = () => {
    setSearchTerm('')
    onChange('')
    setSuggestions([])
    setShowDropdown(false)
  }

  return (
    <div className="location-search-container">
      <div className="location-search-input-wrapper">
        <svg
          className="location-search-icon"
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
          <circle cx="12" cy="10" r="3"></circle>
        </svg>

        {useWebComponent && (
          <gmpx-place-autocomplete
            id="gmpx-loc-ac"
            for="gmpx-loc-input"
            country="KE"
            language="en"
            fields="id,displayName,location"
          ></gmpx-place-autocomplete>
        )}

        <input
          id="gmpx-loc-input"
          type="text"
          className="location-search-input"
          placeholder="Search location in Kenya..."
          value={searchTerm}
          onChange={handleInputChange}
          onFocus={() => !useWebComponent && searchTerm && setShowDropdown(true)}
          autoComplete="off"
        />
        {searchTerm && (
          <button
            type="button"
            className="location-search-clear"
            onClick={handleClear}
            title="Clear search"
          >
            ✕
          </button>
        )}
        {isLoading && !useWebComponent && (
          <div className="location-search-spinner" />
        )}
      </div>

      {!useWebComponent && showDropdown && suggestions.length > 0 && (
        <div className="location-search-dropdown">
          {suggestions.map((suggestion, index) => (
            <button
              key={index}
              type="button"
              className={`location-search-suggestion ${
                value === suggestion.name ? 'active' : ''
              }`}
              onClick={() => handleSelectLocation(suggestion)}
              title={suggestion.description || suggestion.full_text}
            >
              <span className="suggestion-icon">📍</span>
              <div className="suggestion-content">
                <span className="suggestion-text">{suggestion.name}</span>
                {suggestion.description && (
                  <span className="suggestion-description">{suggestion.description}</span>
                )}
                {suggestion.source && (
                  <span className="suggestion-source" style={{ fontSize: '0.7em', color: '#999', marginTop: '2px' }}>
                    {suggestion.source === 'nominatim' ? '🗺️ OpenStreetMap' : suggestion.source === 'google' ? '🔵 Google Places' : '📋 Local'}
                  </span>
                )}
              </div>
            </button>
          ))}
        </div>
      )}

      {!useWebComponent && showDropdown && searchTerm && suggestions.length === 0 && !isLoading && (
        <div className="location-search-empty">
          No locations found for "{searchTerm}"
        </div>
      )}
    </div>
  )
}
