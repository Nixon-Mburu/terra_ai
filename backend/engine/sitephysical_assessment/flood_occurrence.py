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

def analyze_flood_risk(lat: float, lon: float, buffer_km: float = 2.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        elevation = ee.Image('USGS/SRTMGL1_003').select('elevation')
        slope = ee.Terrain.slope(elevation)
        
        water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence')
        
        elevation_stats = elevation.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point.buffer(500),
            scale=30
        ).getInfo()
        
        slope_stats = slope.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point.buffer(500),
            scale=30
        ).getInfo()
        
        water_stats = water.reduceRegion(
            reducer=ee.Reducer.max().combine(ee.Reducer.mean(), '', True),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        site_elevation = elevation_stats.get('elevation', 0)
        site_slope = slope_stats.get('slope', 0)
        water_occurrence = water_stats.get('occurrence_max', 0)
        water_occurrence_avg = water_stats.get('occurrence_mean', 0)
        
        risk_score = 100
        
        if site_elevation < 50:
            risk_score -= 40
        elif site_elevation < 200:
            risk_score -= 20
        elif site_elevation < 500:
            risk_score -= 10
        
        if site_slope < 1:
            risk_score -= 20
        elif site_slope < 2:
            risk_score -= 10
        elif site_slope < 5:
            risk_score -= 5
        
        if water_occurrence > 50:
            risk_score -= 40
        elif water_occurrence > 20:
            risk_score -= 25
        elif water_occurrence > 5:
            risk_score -= 10
        
        if water_occurrence_avg > 10:
            risk_score -= 10
        
        suitability_score = max(0, min(100, risk_score))
        
        if suitability_score >= 80:
            risk_level = "Low"
            assessment = "Minimal flood risk. Elevation and drainage characteristics are favorable."
        elif suitability_score >= 60:
            risk_level = "Moderate"
            assessment = "Moderate flood risk. Standard drainage infrastructure recommended."
        elif suitability_score >= 40:
            risk_level = "High"
            assessment = "Significant flood risk. Advanced drainage systems and flood protection required."
        else:
            risk_level = "Very High"
            assessment = "Severe flood risk. Site may be in floodplain or wetland. Consider alternative location."
        
        return {
            'flood_risk_level': risk_level,
            'site_elevation_m': round(site_elevation, 2),
            'site_slope_degrees': round(site_slope, 2),
            'water_occurrence_percent': round(water_occurrence, 2),
            'avg_water_occurrence_percent': round(water_occurrence_avg, 2),
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_flood_risk(-0.3031, 36.0800)
    print("Flood Risk Analysis:")
    print(f"  Risk Level: {result.get('flood_risk_level', 'N/A')}")
    print(f"  Elevation: {result.get('site_elevation_m', 'N/A')} m")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
