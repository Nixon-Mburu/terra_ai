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

def analyze_erosion_risk(lat: float, lon: float, buffer_km: float = 1.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        elevation = ee.Image('USGS/SRTMGL1_003').select('elevation')
        slope = ee.Terrain.slope(elevation)
        
        landcover = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map')
        
        slope_stats = slope.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        mean_slope = slope_stats.get('slope', 0)
        
        lc_stats = landcover.reduceRegion(
            reducer=ee.Reducer.mode(),
            geometry=area,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        lc_class = lc_stats.get('Map', 50)
        
        vegetation_types = {
            10: 0.9,
            20: 0.7,
            30: 0.6,
            40: 0.4,
            50: 0.2,
            60: 0.1,
        }
        
        veg_protection = vegetation_types.get(lc_class, 0.5)
        
        if mean_slope < 5:
            slope_score = 100
        elif mean_slope < 10:
            slope_score = 85
        elif mean_slope < 15:
            slope_score = 70
        elif mean_slope < 25:
            slope_score = 50
        else:
            slope_score = 30
        
        risk_score = slope_score * (0.4 + veg_protection * 0.6)
        suitability_score = round(risk_score, 2)
        
        if suitability_score >= 80:
            risk_level = "Low"
            assessment = "Low erosion risk. Stable terrain with adequate protection."
        elif suitability_score >= 60:
            risk_level = "Moderate"
            assessment = "Moderate erosion risk. Standard erosion control measures recommended."
        elif suitability_score >= 40:
            risk_level = "High"
            assessment = "High erosion risk. Comprehensive erosion control and terracing required."
        else:
            risk_level = "Severe"
            assessment = "Severe erosion risk. Major engineering interventions needed including retaining walls."
        
        return {
            'erosion_risk_level': risk_level,
            'mean_slope_degrees': round(mean_slope, 2),
            'vegetation_protection_factor': round(veg_protection, 2),
            'land_cover_type': lc_class,
            'suitability_score': suitability_score,
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_erosion_risk(-0.3031, 36.0800)
    print("Erosion Risk Analysis:")
    print(f"  Risk Level: {result.get('erosion_risk_level', 'N/A')}")
    print(f"  Mean Slope: {result.get('mean_slope_degrees', 'N/A')}°")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
