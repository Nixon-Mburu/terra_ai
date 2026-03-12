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

def analyze_terrain_slope(lat: float, lon: float, buffer_km: float = 1.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        elevation = ee.Image('USGS/SRTMGL1_003').select('elevation')
        slope = ee.Terrain.slope(elevation)
        
        stats = slope.reduceRegion(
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
        
        mean_slope = stats.get('slope_mean', 0)
        min_slope = stats.get('slope_min', 0)
        max_slope = stats.get('slope_max', 0)
        std_slope = stats.get('slope_stdDev', 0)
        
        if mean_slope <= 2:
            slope_score = 100
        elif mean_slope <= 5:
            slope_score = 95 - (mean_slope - 2) * 5
        elif mean_slope <= 10:
            slope_score = 80 - (mean_slope - 5) * 4
        elif mean_slope <= 15:
            slope_score = 60 - (mean_slope - 10) * 3
        elif mean_slope <= 25:
            slope_score = 45 - (mean_slope - 15) * 2
        else:
            slope_score = max(10, 25 - (mean_slope - 25))
        
        suitability_score = round(slope_score, 2)
        
        if mean_slope < 2:
            assessment = "Flat terrain, ideal for construction. Excellent drainage design needed."
        elif mean_slope < 5:
            assessment = "Gentle slope, suitable for most infrastructure. Good for drainage."
        elif mean_slope < 10:
            assessment = "Moderate slope, acceptable for development. May require terracing."
        elif mean_slope < 15:
            assessment = "Steep slope, challenging for construction. Significant earthwork required."
        elif mean_slope < 25:
            assessment = "Very steep, limited development options. Specialized engineering needed."
        else:
            assessment = "Extremely steep, generally unsuitable for construction. Consider alternative sites."
        
        if max_slope > 30:
            assessment += f" Areas with slopes up to {max_slope:.1f}° present significant challenges."
        
        return {
            'mean_slope_degrees': round(mean_slope, 2),
            'min_slope_degrees': round(min_slope, 2),
            'max_slope_degrees': round(max_slope, 2),
            'std_deviation_degrees': round(std_slope, 2),
            'mean_slope_percent': round(mean_slope * 1.75, 2),
            'suitability_score': suitability_score,
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_terrain_slope(-0.3031, 36.0800)
    print("Terrain Slope Analysis:")
    print(f"  Mean Slope: {result.get('mean_slope_degrees', 'N/A')}°")
    print(f"  Max Slope: {result.get('max_slope_degrees', 'N/A')}°")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
