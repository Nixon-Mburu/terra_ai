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

def analyze_elevation(lat: float, lon: float, buffer_km: float = 1.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        elevation = ee.Image('USGS/SRTMGL1_003').select('elevation')
        
        stats = elevation.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                ee.Reducer.min(), '', True
            ).combine(
                ee.Reducer.max(), '', True
            ).combine(
                ee.Reducer.stdDev(), '', True
            ),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        mean_elevation = stats.get('elevation_mean', 0)
        min_elevation = stats.get('elevation_min', 0)
        max_elevation = stats.get('elevation_max', 0)
        std_elevation = stats.get('elevation_stdDev', 0)
        elevation_range = max_elevation - min_elevation
        
        if 500 <= mean_elevation <= 2000:
            elevation_score = 100 - abs(1250 - mean_elevation) / 25
        elif mean_elevation < 500:
            elevation_score = max(50, 100 - (500 - mean_elevation) / 10)
        else:
            elevation_score = max(30, 100 - (mean_elevation - 2000) / 20)
        
        variation_penalty = min(std_elevation * 2, 30)
        suitability_score = max(0, elevation_score - variation_penalty)
        
        if mean_elevation < 200:
            assessment = "Low-lying area, may be prone to flooding. Good for water-related infrastructure."
        elif mean_elevation < 1000:
            assessment = "Moderate elevation, generally suitable for most infrastructure types."
        elif mean_elevation < 2000:
            assessment = "Higher elevation, good for visibility and drainage. May require specialized design."
        else:
            assessment = "High altitude area, requires special engineering considerations."
        
        if elevation_range > 100:
            assessment += f" Significant elevation variation ({elevation_range:.1f}m) requires careful site grading."
        
        return {
            'mean_elevation_m': round(mean_elevation, 2),
            'min_elevation_m': round(min_elevation, 2),
            'max_elevation_m': round(max_elevation, 2),
            'elevation_range_m': round(elevation_range, 2),
            'std_deviation_m': round(std_elevation, 2),
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_elevation(-0.3031, 36.0800)
    print("Elevation Analysis:")
    print(f"  Mean: {result.get('mean_elevation_m', 'N/A')} m")
    print(f"  Range: {result.get('elevation_range_m', 'N/A')} m")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
