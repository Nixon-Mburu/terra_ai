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

def analyze_transport_network(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        # Optimized: critical roads only
        buffer_m = int(buffer_km * 1000)
        query = f"""
        [out:json][timeout:15];
        (
          way["highway"="motorway"](around:{buffer_m},{lat},{lon});
          way["highway"="primary"](around:{buffer_m},{lat},{lon});
          node["railway"="station"](around:{buffer_m},{lat},{lon});
        );
        out center;
        """
        
        data = _query_overpass_with_retry(query)
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'transport_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 25,
                'assessment': 'No transport infrastructure found nearby. Very limited accessibility.'
            }
        
        distances = []
        transport_types = {}
        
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
            trans_type = tags.get('railway', tags.get('public_transport', tags.get('amenity', 'unknown')))
            transport_types[trans_type] = transport_types.get(trans_type, 0) + 1
        
        if not distances:
            nearest_km = None
            suitability_score = 25
        else:
            nearest_km = min(distances)
            
            if nearest_km < 1.0:
                suitability_score = 100
            elif nearest_km < 3.0:
                suitability_score = 95 - (nearest_km - 1.0) * 12
            elif nearest_km < 5.0:
                suitability_score = 71 - (nearest_km - 3.0) * 15
            else:
                suitability_score = max(25, 41 - (nearest_km - 5.0) * 4)
            
            if nearest_km < 1.0:
                assessment = f'Excellent transport access ({len(elements)} options, nearest {nearest_km:.2f} km).'
            elif nearest_km < 3.0:
                assessment = f'Very good transport access ({len(elements)} options, nearest {nearest_km:.2f} km).'
            elif nearest_km < 5.0:
                assessment = f'Good transport access ({len(elements)} options, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Limited transport access ({len(elements)} options, nearest {nearest_km:.2f} km).'
        
        return {
            'transport_count': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'transport_types': transport_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess transport network. Proceed with manual verification.'
        }
