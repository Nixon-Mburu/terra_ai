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

def analyze_telecommunications(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["man_made"="mast"]["tower:type"="communication"](around:{buffer_km * 1000},{lat},{lon});
          node["man_made"="tower"]["tower:type"="communication"](around:{buffer_km * 1000},{lat},{lon});
          node["man_made"="communications_tower"](around:{buffer_km * 1000},{lat},{lon});
          node["telecom"="data_center"](around:{buffer_km * 1000},{lat},{lon});
          way["telecom"="data_center"](around:{buffer_km * 1000},{lat},{lon});
          node["man_made"="antenna"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'tower_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 35,
                'assessment': 'No telecom infrastructure found nearby. Poor connectivity likely.'
            }
        
        distances = []
        tower_types = {}
        
        for elem in elements:
            if 'lat' in elem and 'lon' in elem:
                elem_lat, elem_lon = elem['lat'], elem['lon']
            elif 'center' in elem:
                elem_lat, elem_lon = elem['center']['lat'], elem['center']['lon']
            else:
                continue
            
            dist = _haversine_distance(lat, lon, elem_lat, elem_lon)
            distances.append(dist)
            
            tower_type = elem.get('tags', {}).get('tower:type', 'cellular')
            tower_types[tower_type] = tower_types.get(tower_type, 0) + 1
        
        if not distances:
            nearest_km = None
            suitability_score = 35
        else:
            nearest_km = min(distances)
            
            if nearest_km < 2.0:
                suitability_score = 100
            elif nearest_km < 5.0:
                suitability_score = 90 - (nearest_km - 2.0) * 10
            elif nearest_km < 10.0:
                suitability_score = 60 - (nearest_km - 5.0) * 5
            else:
                suitability_score = max(35, 35)
            
            if nearest_km < 2.0:
                assessment = f'Excellent telecom coverage ({len(elements)} towers, nearest {nearest_km:.2f} km).'
            elif nearest_km < 5.0:
                assessment = f'Good telecom coverage ({len(elements)} towers, nearest {nearest_km:.2f} km).'
            elif nearest_km < 10.0:
                assessment = f'Moderate telecom coverage ({len(elements)} towers, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Limited telecom coverage ({len(elements)} towers, nearest {nearest_km:.2f} km).'
        
        return {
            'tower_count': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'tower_types': tower_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess telecommunications coverage. Proceed with manual verification.'
        }
