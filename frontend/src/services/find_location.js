// Google Places API integration for location search
// Prefer Vite-exposed key; also tolerate non-prefixed or window override
const API_KEY =
  import.meta.env.VITE_GOOGLE_PLACES_API_KEY ||
  import.meta.env.GOOGLE_PLACES_API_KEY ||
  (typeof window !== 'undefined' ? window.__GOOGLE_MAPS_API_KEY__ : undefined)

/**
 * Initialize Google Places Autocomplete Service
 */
let autocompleteService = null
let scriptPromise = null
let webComponentPromise = null

export const initializeGooglePlaces = () => {
  if (!API_KEY) {
    console.warn('Google Places API key not configured')
    return false
  }

  // Check if Google Maps library is loaded
  if (window.google?.maps?.places) {
    try {
      // Prefer new API if available, else fall back to legacy
      const Places = window.google.maps.places
      if (typeof Places.AutocompleteSuggestion === 'function') {
        // New customers after Mar 1, 2025
        autocompleteService = new Places.AutocompleteSuggestion()
      } else if (typeof Places.AutocompleteService === 'function') {
        autocompleteService = new Places.AutocompleteService()
      }
      console.log('Google Places Autocomplete initialized')
      return true
    } catch (error) {
      console.error('Error initializing Google Places:', error)
      return false
    }
  }
  return false
}

/**
 * Get autocomplete predictions for a search query
 * Focuses on Kenya locations with multiple fallbacks
 */
export const getLocationPredictions = async (input) => {
  if (!input || input.length < 2) {
    return []
  }

  try {
    // Try multiple sources in parallel
    const [googleResults, nominatimResults, localResults] = await Promise.allSettled([
      getGooglePredictions(input),
      getNominatimPredictions(input),
      Promise.resolve(searchKenyaLocations(input))
    ])

    let results = []
    
    // Collect results from all sources
    if (googleResults.status === 'fulfilled') {
      results.push(...(googleResults.value || []))
    }
    
    if (nominatimResults.status === 'fulfilled') {
      results.push(...(nominatimResults.value || []))
    }
    
    if (localResults.status === 'fulfilled') {
      results.push(...(localResults.value || []))
    }

    // Deduplicate by name and remove duplicates
    const seen = new Set()
    const deduped = results.filter(item => {
      const key = `${item.name}|${Math.round(item.lat || 0)}|${Math.round(item.lon || 0)}`
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })

    // Sort by relevance (exact match first, then partial match)
    return deduped.sort((a, b) => {
      const aMatch = a.name.toLowerCase().startsWith(input.toLowerCase()) ? 0 : 1
      const bMatch = b.name.toLowerCase().startsWith(input.toLowerCase()) ? 0 : 1
      return aMatch - bMatch
    }).slice(0, 15) // Return top 15
  } catch (error) {
    console.error('Error getting predictions:', error)
    return searchKenyaLocations(input).slice(0, 15)
  }
}

/**
 * Get predictions from Google Places
 */
const getGooglePredictions = async (input) => {
  if (!autocompleteService) {
    return []
  }

  try {
    const request = {
      input,
      componentRestrictions: { country: 'ke' },
      language: 'en',
    }

    return new Promise((resolve) => {
      const Places = window.google.maps.places
      if (typeof autocompleteService.getPlacePredictions === 'function') {
        // Legacy API
        autocompleteService.getPlacePredictions(request, (predictions, status) => {
          if (status === Places.PlacesServiceStatus.OK && predictions) {
            resolve(
              predictions.map((p) => ({
                place_id: p.place_id,
                name: p.main_text,
                description: p.secondary_text || p.description,
                full_text: p.description,
                source: 'google'
              }))
            )
          } else {
            resolve([])
          }
        })
      } else if (typeof autocompleteService.getSuggestions === 'function') {
        // New API shape
        autocompleteService.getSuggestions(request, (result) => {
          const items = Array.isArray(result?.suggestions) ? result.suggestions : []
          resolve(
            items.map((p) => ({
              place_id: p.placeId || p.place_id,
              name: p.mainText || p.main_text || p.text || p.description,
              description: p.secondaryText || p.secondary_text || '',
              full_text: p.description || `${p.mainText || ''} ${p.secondaryText || ''}`.trim(),
              source: 'google'
            }))
          )
        })
      } else {
        resolve([])
      }
    })
  } catch (error) {
    console.error('Error getting Google predictions:', error)
    return []
  }
}

/**
 * Get predictions from OpenStreetMap Nominatim API (free, no API key required)
 */
const getNominatimPredictions = async (input) => {
  try {
    const response = await fetch(
      `https://nominatim.openstreetmap.org/search?` +
      `q=${encodeURIComponent(input)}&` +
      `countrycodes=ke&` +
      `format=json&` +
      `limit=10&` +
      `dedupe=1`,
      {
        headers: {
          'User-Agent': 'TerraAI-LocationSearch/1.0'
        }
      }
    )

    if (!response.ok) return []

    const data = await response.json()
    
    return data.map(item => ({
      name: item.name,
      description: item.address || `${item.type}, Kenya`,
      lat: parseFloat(item.lat),
      lon: parseFloat(item.lon),
      place_id: item.osm_id,
      source: 'nominatim'
    }))
  } catch (error) {
    console.error('Error getting Nominatim predictions:', error)
    return []
  }
}

/**
 * Get place details including coordinates
 */
export const getPlaceDetails = async (placeId) => {
  if (!placeId) return null

  try {
    // Use Geocoding API to convert place_id to coordinates
    const response = await fetch(
      `https://maps.googleapis.com/maps/api/geocode/json?place_id=${placeId}&key=${API_KEY}`
    )

    if (!response.ok) {
      throw new Error('Geocoding request failed')
    }

    const data = await response.json()

    if (data.results && data.results.length > 0) {
      const result = data.results[0]
      const location = result.geometry.location

      return {
        name: result.formatted_address,
        lat: location.lat,
        lon: location.lng,
        placeId,
      }
    }

    return null
  } catch (error) {
    console.error('Error getting place details:', error)
    return null
  }
}

/**
 * Search locations by name (fallback if Google Places fails)
 * Uses local Kenya locations database
 */
export const searchKenyaLocations = (query) => {
  if (!query || query.length < 2) {
    return []
  }

  const kenyaLocationsData = [
    // Nairobi areas
    { name: 'Nairobi CBD', lat: -1.2833, lon: 36.8167 },
    { name: 'Nairobi', lat: -1.2833, lon: 36.8167 },
    { name: 'Westlands', lat: -1.2667, lon: 36.7833 },
    { name: 'Karen', lat: -1.3167, lon: 36.7333 },
    { name: 'Runda', lat: -1.2667, lon: 36.7667 },
    { name: 'Muthaiga', lat: -1.2500, lon: 36.7833 },
    { name: 'Lavington', lat: -1.3000, lon: 36.7667 },
    { name: 'Kilimani', lat: -1.2833, lon: 36.7667 },
    { name: 'Parklands', lat: -1.2500, lon: 36.8000 },
    { name: 'Upperhill', lat: -1.2917, lon: 36.8167 },
    { name: 'South C', lat: -1.3250, lon: 36.8000 },
    { name: 'Kileleshwa', lat: -1.2667, lon: 36.7500 },
    { name: 'Gigiri', lat: -1.2250, lon: 36.7500 },
    { name: 'Thika', lat: -1.0333, lon: 37.0833 },
    { name: 'Ruiru', lat: -1.0667, lon: 36.9167 },
    { name: 'Kiambu', lat: -1.1667, lon: 36.8333 },

    // Coastal cities
    { name: 'Mombasa', lat: -4.0435, lon: 39.6682 },
    { name: 'Mombasa CBD', lat: -4.0435, lon: 39.6682 },
    { name: 'Diani', lat: -4.3, lon: 39.5667 },
    { name: 'Malindi', lat: -3.2167, lon: 40.1167 },
    { name: 'Lamu', lat: -2.2667, lon: 40.9 },
    { name: 'Kilifi', lat: -3.6333, lon: 39.85 },

    // Western cities
    { name: 'Kisumu', lat: -0.1019, lon: 34.7680 },
    { name: 'Nakuru', lat: -0.3031, lon: 36.0800 },
    { name: 'Kericho', lat: -0.3667, lon: 35.2833 },
    { name: 'Kisii', lat: -0.6833, lon: 34.7667 },
    { name: 'Eldoret', lat: 0.5167, lon: 35.2667 },
    { name: 'Kitale', lat: 1.0167, lon: 35.0 },
    { name: 'Kakamega', lat: 0.2833, lon: 34.75 },

    // Central cities
    { name: 'Nyeri', lat: -0.4167, lon: 36.95 },
    { name: 'Muranga', lat: -0.7333, lon: 37.0667 },
    { name: 'Nyahururu', lat: 0.5333, lon: 36.95 },
    { name: 'Nanyuki', lat: 0.0167, lon: 37.0667 },

    // Eastern cities
    { name: 'Machakos', lat: -2.7167, lon: 37.2667 },
    { name: 'Makueni', lat: -2.7333, lon: 37.7667 },
    { name: 'Kajiado', lat: -2.0, lon: 36.7667 },
    { name: 'Meru', lat: 0.05, lon: 37.6667 },
    { name: 'Embu', lat: -0.5333, lon: 37.45 },

    // Popular landmarks
    { name: 'Jomo Kenyatta International Airport', lat: -1.3192, lon: 36.9155 },
    { name: 'Wilson Airport', lat: -1.3167, lon: 36.8167 },
    { name: 'Masai Mara', lat: -1.5, lon: 34.75 },
    { name: 'Mount Kenya', lat: -0.0500, lon: 37.3 },
    { name: 'Lake Naivasha', lat: -0.7167, lon: 36.4167 },
  ]

  const lowerQuery = query.toLowerCase()
  return kenyaLocationsData.filter(
    (location) =>
      location.name.toLowerCase().includes(lowerQuery) ||
      location.name.toLowerCase().startsWith(lowerQuery)
  )
}

/**
 * Load Google Maps library script
 */
export const loadGoogleMapsScript = () => {
  if (window.google?.maps?.places) {
    return Promise.resolve(true)
  }

  if (!API_KEY) {
    console.warn('Google Places API key not available')
    return Promise.resolve(false)
  }

  if (scriptPromise) {
    return scriptPromise
  }

  scriptPromise = new Promise((resolve) => {
    // Prevent duplicate script tags
    const existing = document.querySelector('script[src^="https://maps.googleapis.com/maps/api/js"]')
    if (existing) {
      existing.addEventListener('load', () => resolve(true))
      existing.addEventListener('error', () => resolve(false))
      return
    }

    const script = document.createElement('script')
    script.src = `https://maps.googleapis.com/maps/api/js?key=${API_KEY}&libraries=places&language=en`
    script.async = true
    script.defer = true
    script.setAttribute('loading', 'async') // satisfy best-practice warning

    script.onload = () => {
      console.log('Google Maps script loaded')
      initializeGooglePlaces()
      resolve(true)
    }

    script.onerror = () => {
      console.error('Error loading Google Maps script')
      resolve(false)
    }

    document.head.appendChild(script)
  })

  return scriptPromise
}

/**
 * Load Google Maps Web Components (extended component library) once.
 * Exposes <gmpx-place-autocomplete> used for modern autocomplete UI.
 */
export const loadPlacesWebComponent = () => {
  if (typeof window === 'undefined') return Promise.resolve(false)
  if (window.customElements?.get?.('gmpx-place-autocomplete')) {
    return Promise.resolve(true)
  }
  if (webComponentPromise) return webComponentPromise

  // Ensure base Maps script is loaded first
  webComponentPromise = loadGoogleMapsScript().then((ok) => {
    if (!ok) return false
    return new Promise((resolve) => {
      // Avoid duplicate tags
      const existing = document.querySelector('script[src^="https://unpkg.com/@googlemaps/extended-component-library"]')
      if (existing) {
        existing.addEventListener('load', () => resolve(true))
        existing.addEventListener('error', () => resolve(false))
        return
      }

      const script = document.createElement('script')
      script.src = 'https://unpkg.com/@googlemaps/extended-component-library@0.6/dist/index.min.js'
      script.async = true
      script.defer = true
      script.setAttribute('loading', 'async')

      script.onload = () => {
        resolve(!!window.customElements.get('gmpx-place-autocomplete'))
      }

      script.onerror = () => resolve(false)

      document.head.appendChild(script)
    })
  })

  return webComponentPromise
}
                                                                                                                                                                                                                                                                                                                                                                