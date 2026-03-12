import requests
import math
from typing import Dict

def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

def analyze_security_safety(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["amenity"="police"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="police"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="fire_station"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="fire_station"](around:{buffer_km * 1000},{lat},{lon});
          node["emergency"="assembly_point"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="hospital"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="hospital"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'safety_facilities': 0,
                'nearest_distance_km': None,
                'suitability_score': 35,
                'assessment': 'No safety facilities found nearby. Poor emergency response capability.'
            }
        
        distances = []
        facility_types = {'police': 0, 'fire_station': 0, 'hospital': 0, 'assembly_point': 0}
        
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
            facility = tags.get('amenity', tags.get('emergency', 'unknown'))
            if facility in facility_types:
                facility_types[facility] += 1
        
        if not distances:
            nearest_km = None
            suitability_score = 35
        else:
            nearest_km = min(distances)
            
            if nearest_km < 3.0:
                suitability_score = 100
            elif nearest_km < 7.0:
                suitability_score = 90 - (nearest_km - 3.0) * 10
            elif nearest_km < 15.0:
                suitability_score = 50 - (nearest_km - 7.0) * 2
            else:
                suitability_score = max(35, 34)
            
            diversity_score = len([v for v in facility_types.values() if v > 0]) * 5
            suitability_score = min(100, suitability_score + diversity_score)
            
            if nearest_km < 3.0:
                assessment = f'Excellent safety coverage ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
            elif nearest_km < 7.0:
                assessment = f'Good safety coverage ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
            elif nearest_km < 15.0:
                assessment = f'Moderate safety coverage ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Poor safety coverage ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
        
        return {
            'safety_facilities': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'facility_types': facility_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess security and safety. Proceed with manual verification.'
        }
