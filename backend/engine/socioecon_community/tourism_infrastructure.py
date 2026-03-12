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

def analyze_tourism_infrastructure(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["tourism"="hotel"](around:{buffer_km * 1000},{lat},{lon});
          way["tourism"="hotel"](around:{buffer_km * 1000},{lat},{lon});
          node["tourism"="attraction"](around:{buffer_km * 1000},{lat},{lon});
          way["tourism"="attraction"](around:{buffer_km * 1000},{lat},{lon});
          node["tourism"="museum"](around:{buffer_km * 1000},{lat},{lon});
          way["tourism"="museum"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="restaurant"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="restaurant"](around:{buffer_km * 1000},{lat},{lon});
          node["historic"](around:{buffer_km * 1000},{lat},{lon});
          way["historic"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'tourism_facilities': 0,
                'nearest_distance_km': None,
                'suitability_score': 60,
                'assessment': 'No tourism infrastructure found. Neutral for non-tourism projects.'
            }
        
        distances = []
        facility_types = {}
        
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
            facility = tags.get('tourism', tags.get('amenity', tags.get('historic', 'unknown')))
            facility_types[facility] = facility_types.get(facility, 0) + 1
        
        if not distances:
            nearest_km = None
            suitability_score = 60
        else:
            nearest_km = min(distances)
            
            if nearest_km < 2.0:
                base_score = 95
            elif nearest_km < 5.0:
                base_score = 80
            elif nearest_km < 10.0:
                base_score = 65
            else:
                base_score = 50
            
            diversity_bonus = len(facility_types) * 3
            suitability_score = min(100, base_score + diversity_bonus)
            
            if nearest_km < 2.0:
                assessment = f'High tourism activity nearby ({len(elements)} facilities, {len(facility_types)} types). Good for tourism-related projects.'
            elif nearest_km < 5.0:
                assessment = f'Moderate tourism presence ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Low tourism activity ({len(elements)} facilities, nearest {nearest_km:.2f} km).'
        
        return {
            'tourism_facilities': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'facility_types': facility_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess tourism infrastructure. Proceed with manual verification.'
        }
