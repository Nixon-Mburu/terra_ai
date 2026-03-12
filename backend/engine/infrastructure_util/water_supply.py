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

def analyze_water_supply(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["man_made"="water_tower"](around:{buffer_km * 1000},{lat},{lon});
          way["man_made"="water_tower"](around:{buffer_km * 1000},{lat},{lon});
          node["man_made"="water_works"](around:{buffer_km * 1000},{lat},{lon});
          way["man_made"="water_works"](around:{buffer_km * 1000},{lat},{lon});
          node["man_made"="reservoir_covered"](around:{buffer_km * 1000},{lat},{lon});
          way["man_made"="reservoir_covered"](around:{buffer_km * 1000},{lat},{lon});
          node["man_made"="water_well"](around:{buffer_km * 1000},{lat},{lon});
          way["natural"="water"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="water_point"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'infrastructure_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 30,
                'assessment': 'No water infrastructure found. May need wells or expensive connections.'
            }
        
        distances = []
        infra_types = {}
        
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
            infra_type = tags.get('man_made', tags.get('amenity', 'unknown'))
            infra_types[infra_type] = infra_types.get(infra_type, 0) + 1
        
        if not distances:
            nearest_km = None
            suitability_score = 30
        else:
            nearest_km = min(distances)
            
            if nearest_km < 1.0:
                suitability_score = 100
            elif nearest_km < 3.0:
                suitability_score = 90 - (nearest_km - 1.0) * 10
            elif nearest_km < 7.0:
                suitability_score = 70 - (nearest_km - 3.0) * 8
            else:
                suitability_score = max(30, 38 - (nearest_km - 7.0) * 2)
            
            if nearest_km < 1.0:
                assessment = f'Excellent water supply access ({len(elements)} infrastructure elements, nearest {nearest_km:.2f} km).'
            elif nearest_km < 3.0:
                assessment = f'Good water supply access ({len(elements)} infrastructure elements, nearest {nearest_km:.2f} km).'
            elif nearest_km < 7.0:
                assessment = f'Moderate water supply access ({len(elements)} infrastructure elements, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Limited water supply access ({len(elements)} infrastructure elements, nearest {nearest_km:.2f} km).'
        
        return {
            'infrastructure_count': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'infrastructure_types': infra_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess water supply infrastructure. Proceed with manual verification.'
        }
