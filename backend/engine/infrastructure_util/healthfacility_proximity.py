import requests
from typing import Dict, List
import math
import time

def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    return R * c

def _query_overpass_with_retry(query: str, max_retries: int = 2) -> dict:
    """Query Overpass API with retry logic"""
    overpass_url = "http://overpass-api.de/api/interpreter"
    
    for attempt in range(max_retries):
        try:
            response = requests.post(overpass_url, data={'data': query}, timeout=20)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                print(f"  ⚠ Query timeout (attempt {attempt+1}/{max_retries}), retrying in 2s...")
                time.sleep(2)
            else:
                raise Exception("Overpass API timeout after retries")
        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                print(f"  ⚠ Query failed (attempt {attempt+1}/{max_retries}), retrying...")
                time.sleep(1)
            else:
                raise e
    
    return {'elements': []}

def analyze_health_facilities(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        # Optimized: fewer types, shorter timeout
        buffer_m = int(buffer_km * 1000)
        query = f"""
        [out:json][timeout:15];
        (
          node["amenity"="hospital"](around:{buffer_m},{lat},{lon});
          node["amenity"="clinic"](around:{buffer_m},{lat},{lon});
        );
        out center;
        """
        
        data = _query_overpass_with_retry(query)
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'facility_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 30,
                'assessment': 'No health facilities found nearby. Poor emergency response capability.'
            }
        
        distances = []
        facility_types = {'hospital': 0, 'clinic': 0, 'doctors': 0, 'pharmacy': 0}
        
        for elem in elements:
            if 'lat' in elem and 'lon' in elem:
                elem_lat, elem_lon = elem['lat'], elem['lon']
            elif 'center' in elem:
                elem_lat, elem_lon = elem['center']['lat'], elem['center']['lon']
            else:
                continue
            
            dist = _haversine_distance(lat, lon, elem_lat, elem_lon)
            distances.append(dist)
            
            amenity = elem.get('tags', {}).get('amenity', '')
            if amenity in facility_types:
                facility_types[amenity] += 1
        
        if not distances:
            nearest_km = None
            suitability_score = 30
        else:
            nearest_km = min(distances)
            
            if nearest_km < 2.0:
                suitability_score = 100
            elif nearest_km < 5.0:
                suitability_score = 90 - (nearest_km - 2.0) * 10
            elif nearest_km < 10.0:
                suitability_score = 60 - (nearest_km - 5.0) * 5
            else:
                suitability_score = max(30, 35 - (nearest_km - 10.0) * 2)
            
            if nearest_km < 2.0:
                assessment = f'Excellent healthcare access ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
            elif nearest_km < 5.0:
                assessment = f'Good healthcare access ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
            elif nearest_km < 10.0:
                assessment = f'Moderate healthcare access ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Poor healthcare access ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
        
        return {
            'facility_count': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'facility_types': facility_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': f'Unable to assess health facilities proximity. Proceed with manual verification.'
        }
