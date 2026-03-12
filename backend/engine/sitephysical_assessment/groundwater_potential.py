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

def analyze_groundwater_potential(lat: float, lon: float, buffer_km: float = 2.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        elevation = ee.Image('USGS/SRTMGL1_003').select('elevation')
        slope = ee.Terrain.slope(elevation)
        
        elev_stats = elevation.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=30
        ).getInfo()
        
        slope_stats = slope.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=30
        ).getInfo()
        
        mean_elevation = elev_stats.get('elevation', 0)
        mean_slope = slope_stats.get('slope', 0)
        
        water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence')
        water_stats = water.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        water_presence = water_stats.get('occurrence', 0)
        
        potential_score = 50
        
        if mean_elevation < 500:
            potential_score += 20
        elif mean_elevation < 1000:
            potential_score += 10
        elif mean_elevation > 2000:
            potential_score -= 10
        
        if mean_slope < 5:
            potential_score += 20
        elif mean_slope < 10:
            potential_score += 10
        elif mean_slope > 15:
            potential_score -= 10
        
        if water_presence > 30:
            potential_score += 15
        elif water_presence > 10:
            potential_score += 10
        
        suitability_score = max(0, min(100, potential_score))
        
        if suitability_score >= 75:
            potential_level = "High"
            assessment = "High groundwater potential. Favorable conditions for water well development."
        elif suitability_score >= 55:
            potential_level = "Moderate"
            assessment = "Moderate groundwater potential. Hydrogeological survey recommended."
        elif suitability_score >= 35:
            potential_level = "Low"
            assessment = "Low groundwater potential. Alternative water sources should be considered."
        else:
            potential_level = "Very Low"
            assessment = "Very low groundwater potential. Reliance on surface water or piped supply advised."
        
        return {
            'groundwater_potential': potential_level,
            'mean_elevation_m': round(mean_elevation, 2),
            'mean_slope_degrees': round(mean_slope, 2),
            'surface_water_presence': water_presence > 10,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_groundwater_potential(-0.3031, 36.0800)
    print("Groundwater Potential Analysis:")
    print(f"  Potential: {result.get('groundwater_potential', 'N/A')}")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
