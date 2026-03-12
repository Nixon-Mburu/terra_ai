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

def analyze_infrastructure_proximity(lat: float, lon: float, buffer_km: float = 2.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          way["highway"](around:{buffer_km * 1000},{lat},{lon});
          node["highway"="street_lamp"](around:{buffer_km * 1000},{lat},{lon});
          node["highway"="traffic_signals"](around:{buffer_km * 1000},{lat},{lon});
          way["man_made"="bridge"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'road_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 20,
                'assessment': 'No road infrastructure found nearby. Severe accessibility constraints.'
            }
        
        distances = []
        road_types = {'motorway': 0, 'primary': 0, 'secondary': 0, 'tertiary': 0}
        
        for elem in elements:
            if 'lat' in elem and 'lon' in elem:
                elem_lat, elem_lon = elem['lat'], elem['lon']
            elif 'center' in elem:
                elem_lat, elem_lon = elem['center']['lat'], elem['center']['lon']
            else:
                continue
            
            dist = _haversine_distance(lat, lon, elem_lat, elem_lon)
            distances.append(dist)
            
            highway = elem.get('tags', {}).get('highway', '')
            if highway in road_types:
                road_types[highway] += 1
        
        if not distances:
            nearest_km = None
            suitability_score = 20
        else:
            nearest_km = min(distances)
            
            if nearest_km < 0.5:
                suitability_score = 100
            elif nearest_km < 2.0:
                suitability_score = 95 - (nearest_km - 0.5) * 10
            elif nearest_km < 5.0:
                suitability_score = 80 - (nearest_km - 2.0) * 10
            else:
                suitability_score = max(20, 50 - (nearest_km - 5.0) * 5)
            
            if nearest_km < 0.5:
                assessment = f'Excellent road access ({len(elements)} roads found, nearest {nearest_km:.2f} km).'
            elif nearest_km < 2.0:
                assessment = f'Very good road access ({len(elements)} roads found, nearest {nearest_km:.2f} km).'
            elif nearest_km < 5.0:
                assessment = f'Moderate road access ({len(elements)} roads found, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Poor road access ({len(elements)} roads found, nearest {nearest_km:.2f} km).'
        
        return {
            'road_count': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'road_types': road_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': f'Unable to assess road infrastructure proximity. Proceed with manual verification.'
        }
