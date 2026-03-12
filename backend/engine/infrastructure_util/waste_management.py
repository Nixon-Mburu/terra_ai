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

def analyze_waste_management(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    try:
        overpass_url = "http://overpass-api.de/api/interpreter"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["amenity"="waste_disposal"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="waste_disposal"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="waste_transfer_station"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="waste_transfer_station"](around:{buffer_km * 1000},{lat},{lon});
          node["amenity"="recycling"](around:{buffer_km * 1000},{lat},{lon});
          way["amenity"="recycling"](around:{buffer_km * 1000},{lat},{lon});
          node["landuse"="landfill"](around:{buffer_km * 1000},{lat},{lon});
          way["landuse"="landfill"](around:{buffer_km * 1000},{lat},{lon});
        );
        out center;
        """
        
        response = requests.post(overpass_url, data={'data': query}, timeout=30)
        response.raise_for_status()
        data = response.json()
        elements = data.get('elements', [])
        
        if not elements:
            return {
                'facility_count': 0,
                'nearest_distance_km': None,
                'suitability_score': 55,
                'assessment': 'No waste management facilities found. May require private arrangements.'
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
            
            amenity = elem.get('tags', {}).get('amenity', 'unknown')
            facility_types[amenity] = facility_types.get(amenity, 0) + 1
        
        if not distances:
            nearest_km = None
            suitability_score = 55
        else:
            nearest_km = min(distances)
            
            if 3.0 <= nearest_km <= 10.0:
                suitability_score = 100 - abs(6.5 - nearest_km) * 5
            elif nearest_km < 3.0:
                suitability_score = 70 - (3.0 - nearest_km) * 10
            else:
                suitability_score = max(55, 67 - (nearest_km - 10.0) * 3)
            
            if 3.0 <= nearest_km <= 10.0:
                assessment = f'Optimal waste management distance ({nearest_km:.2f} km). Close enough for service, far enough to avoid nuisance.'
            elif nearest_km < 3.0:
                assessment = f'Very close to waste facilities ({nearest_km:.2f} km). Potential odor/noise concerns.'
            else:
                assessment = f'Distant from waste facilities ({nearest_km:.2f} km). Higher collection costs likely.'
        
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
            'assessment': 'Unable to assess waste management facilities. Proceed with manual verification.'
        }
