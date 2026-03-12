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

def analyze_labor_market(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["amenity"="university"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="university"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="college"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="college"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="school"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="school"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="training"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="training"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'educational_institutions': 0,
                'nearest_distance_km': None,
                'suitability_score': 40,
                'assessment': 'No educational institutions found. Limited skilled workforce availability.'
            }
        
        distances = []
        institution_types = {'university': 0, 'college': 0, 'school': 0, 'training': 0}
        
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
            if amenity in institution_types:
                institution_types[amenity] += 1
        
        if not distances:
            nearest_km = None
            suitability_score = 40
        else:
            nearest_km = min(distances)
            university_count = institution_types.get('university', 0)
            
            if nearest_km < 5.0:
                base_score = 90
            elif nearest_km < 10.0:
                base_score = 75
            else:
                base_score = 60
            
            education_bonus = university_count * 10
            suitability_score = min(100, base_score + education_bonus)
            
            if university_count > 0:
                assessment = f'Good skilled workforce potential ({university_count} universities, {len(elements)} institutions total, nearest {nearest_km:.2f} km).'
            else:
                assessment = f'Moderate workforce potential ({len(elements)} educational institutions, nearest {nearest_km:.2f} km).'
        
        return {
            'educational_institutions': len(elements),
            'nearest_distance_km': round(nearest_km, 2) if nearest_km else None,
            'institution_types': institution_types,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess labor market. Proceed with manual verification.'
        }
