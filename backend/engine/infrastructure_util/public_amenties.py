import requests
from typing import Dict, List
import math

def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    return R * c

def analyze_public_amenities(lat: float, lon: float, buffer_km: float = 3.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["leisure"="park"](around:{buffer_km * 1000},{lat},{lon});
          way["leisure"="park"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="library"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="library"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="community_centre"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="community_centre"](around:{buffer_km * 1000},{lat},{lon});
          node["leisure"="sports_centre"](around:{buffer_km * 1000},{lat},{lon});
          way["leisure"="sports_centre"](around:{buffer_km * 1000},{lat},{lon});
          node["leisure"="playground"](around:{buffer_km * 1000},{lat},{lon});
          way["leisure"="playground"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="marketplace"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="marketplace"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="place_of_worship"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="place_of_worship"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'amenity_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 40,
                'assessment': 'No public amenities found nearby. Limited community services.'
            }
        
        distances = []
        amenity_types = {}
        
        for elem in elements:
            if 'lat' in elem and 'lon' in elem:
                elem_lat, elem_lon = elem['lat'], elem['lon']
            elif 'center' in elem:
                elem_lat, elem_lon = elem['center']['lat'], elem['center']['lon']
            else:
                continue
            
            dist = _haversine_distance(lat, lon, elem_lat, elem_lon)
            distances.append(dist)
            
            tags = elem.get('tags', {})
            amenity = tags.get('amenity', tags.get('leisure', 'unknown'))
            amenity_types[amenity] = amenity_types.get(amenity, 0) + 1
        
        if not distances:
            nearest_km = None
            suitability_score = 40
        else:
            nearest_km = min(distances)
            
            if nearest_km < 2.0:
                suitability_score = 100
            elif nearest_km < 5.0:
                suitability_score = 90 - (nearest_km - 2.0) * 10
            else:
                suitability_score = max(40, 60 - (nearest_km - 5.0) * 5)
            
            diversity_bonus = len(amenity_types) * 3
            suitability_score = min(100, suitability_score + diversity_bonus)
            
            if nearest_km < 2.0:
                assessment = f'Excellent access to public amenities ({len(elements)} found, {len(amenity_types)} types, nearest {nearest_km:.2f} km).'
            elif nearest_km < 5.0:
                assessment = f'Good access to public amenities ({len(elements)} found, {len(amenity_types)} types, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Limited access to public amenities ({len(elements)} found, nearest {nearest_km:.2f} km).'
        
        return {
            'amenity_count': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'amenity_types': amenity_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess public amenities. Proceed with manual verification.'
        }
