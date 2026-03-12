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

def analyze_cultural_sites(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["historic"](around:{buffer_km * 1000},{lat},{lon});
          way["historic"](around:{buffer_km * 1000},{lat},{lon});
          node["tourism"="museum"](around:{buffer_km * 1000},{lat},{lon});
          way["tourism"="museum"](around:{buffer_km * 1000},{lat},{lon});
          node["heritage"](around:{buffer_km * 1000},{lat},{lon});
          way["heritage"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'cultural_sites_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 90,
                'assessment': 'No cultural/historical sites found nearby. Good for development with minimal heritage constraints.'
            }
        
        distances = []
        for elem in elements:
            if 'lat' in elem and 'lon' in elem:
                elem_lat, elem_lon = elem['lat'], elem['lon']
            elif 'center' in elem:
                elem_lat, elem_lon = elem['center']['lat'], elem['center']['lon']
            else:
                continue
            
            dist = _haversine_distance(lat, lon, elem_lat, elem_lon)
            distances.append(dist)
        
        if not distances:
            nearest_km = None
            suitability_score = 90
        else:
            nearest_km = min(distances)
            if nearest_km < 0.5:
                suitability_score = 30
                assessment = f'Very close to cultural/historical site ({nearest_km:.2f} km). Severe development restrictions likely.'
            elif nearest_km < 1.0:
                suitability_score = 50
                assessment = f'Close to cultural/historical site ({nearest_km:.2f} km). Significant heritage restrictions expected.'
            elif nearest_km < 3.0:
                suitability_score = 70
                assessment = f'Near cultural/historical site ({nearest_km:.2f} km). Some heritage considerations required.'
            else:
                suitability_score = 90
                assessment = f'Adequate distance from cultural sites ({nearest_km:.2f} km). Minimal heritage constraints.'
        
        return {
            'cultural_sites_count': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess cultural/historical site proximity. Proceed with caution.'
        }