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

def analyze_waterlogging_risk(lat: float, lon: float, buffer_km: float = 1.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        elevation = ee.Image('USGS/SRTMGL1_003').select('elevation')
        slope = ee.Terrain.slope(elevation)
        
        landcover = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map')
        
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
        
        lc_stats = landcover.reduceRegion(
            reducer=ee.Reducer.mode(),
            geometry=area,
            scale=10
        ).getInfo()
        
        mean_elevation = elev_stats.get('elevation', 0)
        mean_slope = slope_stats.get('slope', 0)
        lc_class = lc_stats.get('Map', 50)
        
        risk_score = 100
        
        if mean_slope < 0.5:
            risk_score -= 40
        elif mean_slope < 1:
            risk_score -= 25
        elif mean_slope < 2:
            risk_score -= 15
        elif mean_slope < 3:
            risk_score -= 5
        
        if mean_elevation < 100:
            risk_score -= 20
        elif mean_elevation < 300:
            risk_score -= 10
        
        if lc_class == 80:
            risk_score -= 40
        elif lc_class == 90:
            risk_score -= 35
        elif lc_class == 50:
            risk_score += 10
        
        suitability_score = max(0, risk_score)
        
        if suitability_score >= 80:
            risk_level = "Low"
            assessment = "Low waterlogging risk. Good natural drainage characteristics."
        elif suitability_score >= 60:
            risk_level = "Moderate"
            assessment = "Moderate waterlogging risk. Standard drainage systems adequate."
        elif suitability_score >= 40:
            risk_level = "High"
            assessment = "High waterlogging risk. Advanced drainage infrastructure required."
        else:
            risk_level = "Severe"
            assessment = "Severe waterlogging risk. Site may be in wetland or poorly drained area."
        
        return {
            'waterlogging_risk_level': risk_level,
            'mean_slope_degrees': round(mean_slope, 2),
            'mean_elevation_m': round(mean_elevation, 2),
            'drainage_quality': "Good" if mean_slope > 2 else "Moderate" if mean_slope > 1 else "Poor",
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_waterlogging_risk(-0.3031, 36.0800)
    print("Waterlogging Risk Analysis:")
    print(f"  Risk Level: {result.get('waterlogging_risk_level', 'N/A')}")
    print(f"  Drainage Quality: {result.get('drainage_quality', 'N/A')}")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
