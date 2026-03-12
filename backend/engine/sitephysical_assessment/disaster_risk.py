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

def analyze_disaster_risk(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        elevation = ee.Image('USGS/SRTMGL1_003').select('elevation')
        slope = ee.Terrain.slope(elevation)
        water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence')
        
        elev_stats = elevation.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point.buffer(500),
            scale=30
        ).getInfo()
        
        slope_stats = slope.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.max(), '', True),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        water_stats = water.reduceRegion(
            reducer=ee.Reducer.max(),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        site_elevation = elev_stats.get('elevation', 0)
        mean_slope = slope_stats.get('slope_mean', 0)
        max_slope = slope_stats.get('slope_max', 0)
        water_occurrence = water_stats.get('occurrence', 0)
        
        flood_risk = 0
        if site_elevation < 100:
            flood_risk = 40
        elif site_elevation < 300:
            flood_risk = 20
        elif site_elevation < 600:
            flood_risk = 10
        
        if water_occurrence > 30:
            flood_risk += 30
        elif water_occurrence > 10:
            flood_risk += 15
        
        landslide_risk = 0
        if max_slope > 30:
            landslide_risk = 50
        elif max_slope > 20:
            landslide_risk = 35
        elif max_slope > 15:
            landslide_risk = 20
        elif max_slope > 10:
            landslide_risk = 10
        
        total_risk = flood_risk + landslide_risk
        suitability_score = max(0, 100 - total_risk)
        
        risks = []
        if flood_risk > 25:
            risks.append("Flood")
        if landslide_risk > 25:
            risks.append("Landslide/Erosion")
        
        if suitability_score >= 80:
            risk_level = "Low"
            assessment = "Low disaster risk. Site is relatively safe for development."
        elif suitability_score >= 60:
            risk_level = "Moderate"
            assessment = "Moderate disaster risk. Standard risk mitigation measures recommended."
        elif suitability_score >= 40:
            risk_level = "High"
            assessment = f"High disaster risk. Primary concerns: {', '.join(risks) if risks else 'Multiple hazards'}. Comprehensive risk management required."
        else:
            risk_level = "Severe"
            assessment = f"Severe disaster risk. Major concerns: {', '.join(risks) if risks else 'Multiple hazards'}. Consider alternative location."
        
        return {
            'overall_risk_level': risk_level,
            'flood_risk_score': flood_risk,
            'landslide_risk_score': landslide_risk,
            'primary_risks': risks if risks else ["None significant"],
            'site_elevation_m': round(site_elevation, 2),
            'max_slope_degrees': round(max_slope, 2),
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_disaster_risk(-0.3031, 36.0800)
    print("Disaster Risk Analysis:")
    print(f"  Overall Risk: {result.get('overall_risk_level', 'N/A')}")
    print(f"  Primary Risks: {', '.join(result.get('primary_risks', []))}")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
