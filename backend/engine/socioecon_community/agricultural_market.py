import ee
import os
import requests
import math
from typing import Dict
from functools import lru_cache

try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv(*args, **kwargs):
        return False

@lru_cache(maxsize=1)
def _initialize_ee() -> None:
    load_dotenv()
    service_account = os.getenv("EE_SERVICE_ACCOUNT")
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    project_id = os.getenv("EE_PROJECT_ID", "terraai-infrastructure")
    
    if not credentials_path:
        credentials_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
            'gee-credentials.json'
        )
    
    if service_account and credentials_path and os.path.exists(credentials_path):
        credentials = ee.ServiceAccountCredentials(service_account, credentials_path)
        ee.Initialize(credentials, project=project_id)
    elif credentials_path and os.path.exists(credentials_path):
        credentials = ee.ServiceAccountCredentials(
            email='275458328500-compute@developer.gserviceaccount.com',
            key_file=credentials_path
        )
        ee.Initialize(credentials, project=project_id)
    else:
        ee.Initialize(project=project_id)

def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

def analyze_agricultural_market(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        landcover = ee.ImageCollection('ESA/WorldCover/v200').first()
        
        cropland = landcover.eq(40)
        
        cropland_stats = cropland.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        cropland_pct = cropland_stats.get('Map', 0) * 100
        
        try:
            overpass_url = "http://overpass-api.de/api/interpreter"
            query = f"""
            [out:json][timeout:25];
            (
              node["amenity"="marketplace"](around:{buffer_km * 1000},{lat},{lon});
              way["amenity"="marketplace"](around:{buffer_km * 1000},{lat},{lon});
              node["shop"="farm"](around:{buffer_km * 1000},{lat},{lon});
              node["landuse"="farmyard"](around:{buffer_km * 1000},{lat},{lon});
            );
            out center;
            """
            
            response = requests.post(overpass_url, data={'data': query}, timeout=30)
            response.raise_for_status()
            data = response.json()
            elements = data.get('elements', [])
            
            market_count = len(elements)
            
        except Exception:
            market_count = 0
        
        if cropland_pct > 30:
            cropland_score = 90
            cropland_assessment = f'High agricultural activity ({cropland_pct:.1f}% cropland).'
        elif cropland_pct > 15:
            cropland_score = 75
            cropland_assessment = f'Moderate agricultural activity ({cropland_pct:.1f}% cropland).'
        elif cropland_pct > 5:
            cropland_score = 60
            cropland_assessment = f'Low agricultural activity ({cropland_pct:.1f}% cropland).'
        else:
            cropland_score = 45
            cropland_assessment = f'Minimal agricultural activity ({cropland_pct:.1f}% cropland).'
        
        if market_count > 5:
            market_score = 95
        elif market_count > 2:
            market_score = 80
        elif market_count > 0:
            market_score = 65
        else:
            market_score = 50
        
        suitability_score = (cropland_score * 0.6) + (market_score * 0.4)
        
        assessment = f'{cropland_assessment} {market_count} agricultural markets found.'
        
        return {
            'cropland_percentage': round(cropland_pct, 2),
            'market_count': market_count,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50,
            'assessment': 'Unable to assess agricultural market access. Proceed with manual verification.'
        }