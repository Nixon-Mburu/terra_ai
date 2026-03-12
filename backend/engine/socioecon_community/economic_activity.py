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

def analyze_economic_activity(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        ntl = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG') \
            .filterDate('2023-01-01', '2024-01-01') \
            .select('avg_rad') \
            .mean()
        
        ntl_stats = ntl.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                ee.Reducer.max(), '', True
            ),
            geometry=area,
            scale=463,
            maxPixels=1e9
        ).getInfo()
        
        avg_radiance = ntl_stats.get('avg_rad_mean', 0)
        max_radiance = ntl_stats.get('avg_rad_max', 0)
        
        if avg_radiance < 1:
            activity_score = 60
            activity_level = "Low"
        elif avg_radiance < 5:
            activity_score = 80
            activity_level = "Moderate"
        elif avg_radiance < 20:
            activity_score = 95
            activity_level = "Good"
        elif avg_radiance < 50:
            activity_score = 100
            activity_level = "High"
        else:
            activity_score = 95
            activity_level = "Very High"
        
        suitability_score = activity_score
        
        if avg_radiance < 1:
            assessment = "Low economic activity. Limited commercial development. Suitable for agricultural or resource-based projects."
        elif avg_radiance < 5:
            assessment = "Moderate economic activity. Emerging commercial area with growth potential."
        elif avg_radiance < 20:
            assessment = "Good economic activity. Active commercial area with established businesses."
        elif avg_radiance < 50:
            assessment = "High economic activity. Vibrant commercial center with strong market demand."
        else:
            assessment = "Very high economic activity. Major commercial hub. High competition and operational costs expected."
        
        return {
            'average_radiance': round(avg_radiance, 2),
            'max_radiance': round(max_radiance, 2),
            'activity_level': activity_level,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 75.0,
            'assessment': 'Unable to assess economic activity. Assumed moderate.'
        }

if __name__ == "__main__":
    result = analyze_economic_activity(-0.3031, 36.0800)
    print(f"Activity Level: {result.get('activity_level', 'N/A')}")
    print(f"Score: {result.get('suitability_score', 'N/A')}/100")