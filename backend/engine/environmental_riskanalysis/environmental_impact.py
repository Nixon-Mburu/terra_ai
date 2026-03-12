import ee
import os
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

def analyze_environmental_impact(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        landcover = ee.ImageCollection('ESA/WorldCover/v200').first()
        
        lc_stats = landcover.reduceRegion(
            reducer=ee.Reducer.frequencyHistogram(),
            geometry=area,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        histogram = lc_stats.get('Map', {})
        total_pixels = sum(histogram.values()) if histogram else 1
        
        
        natural_veg = (histogram.get('10', 0) + histogram.get('20', 0) + histogram.get('30', 0)) / total_pixels * 100
        cropland = histogram.get('40', 0) / total_pixels * 100
        built_up = histogram.get('50', 0) / total_pixels * 100
        water = histogram.get('80', 0) / total_pixels * 100
        bare = histogram.get('60', 0) / total_pixels * 100
        
        if built_up > 60:
            development_score = 70
        elif built_up > 30:
            development_score = 95
        elif built_up > 10:
            development_score = 100
        else:
            development_score = 85
        
        if natural_veg > 70:
            veg_penalty = 15
        elif natural_veg > 40:
            veg_penalty = 5
        else:
            veg_penalty = 0
        
        suitability_score = max(60, development_score - veg_penalty)
        
        if built_up > 50:
            assessment = f"Highly developed area ({built_up:.1f}% built-up). Limited environmental constraints."
        elif built_up > 20:
            assessment = f"Moderately developed ({built_up:.1f}% built-up). Balanced development-environment ratio."
        elif natural_veg > 60:
            assessment = f"High natural vegetation ({natural_veg:.1f}%). Environmental impact assessment required."
        else:
            assessment = "Low development. Environmental baseline good for sustainable development."
        
        return {
            'natural_vegetation_pct': round(natural_veg, 2),
            'cropland_pct': round(cropland, 2),
            'built_up_pct': round(built_up, 2),
            'water_pct': round(water, 2),
            'bare_land_pct': round(bare, 2),
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 75.0,
            'assessment': 'Unable to assess environmental impact. Assumed moderate.'
        }

if __name__ == "__main__":
    result = analyze_environmental_impact(-0.3031, 36.0800)
    print(f"Built-up: {result.get('built_up_pct', 'N/A')}%")
    print(f"Score: {result.get('suitability_score', 'N/A')}/100")