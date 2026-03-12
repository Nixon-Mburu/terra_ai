import ee
import os
from typing import Dict
from functools import lru_cache
from datetime import datetime, timedelta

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

def analyze_drought_conditions(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
        
        precipitation = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
            .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')) \
            .filterBounds(area)
        
        total_precip = precipitation.sum()
        
        precip_stats = total_precip.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=5000,
            maxPixels=1e9
        ).getInfo()
        
        annual_precip_mm = precip_stats.get('precipitation', 0)
        
        recent_start = end_date - timedelta(days=90)
        
        ndvi = ee.ImageCollection('MODIS/061/MOD13Q1') \
            .filterDate(recent_start.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')) \
            .select('NDVI')
        
        if ndvi.size().getInfo() > 0:
            mean_ndvi = ndvi.mean().multiply(0.0001)
            
            ndvi_stats = mean_ndvi.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=area,
                scale=250,
                maxPixels=1e9
            ).getInfo()
            
            ndvi_value = ndvi_stats.get('NDVI', 0)
        else:
            ndvi_value = 0.5
        
        risk_score = 50
        
        if annual_precip_mm > 1000:
            risk_score += 30
        elif annual_precip_mm > 600:
            risk_score += 20
        elif annual_precip_mm > 300:
            risk_score += 10
        else:
            risk_score -= 10
        
        if ndvi_value > 0.6:
            risk_score += 20
        elif ndvi_value > 0.4:
            risk_score += 10
        elif ndvi_value > 0.2:
            risk_score += 0
        else:
            risk_score -= 10
        
        suitability_score = max(0, min(100, risk_score))
        
        if suitability_score >= 75:
            risk_level = "Low"
            assessment = "Low drought risk. Adequate rainfall and healthy vegetation."
        elif suitability_score >= 55:
            risk_level = "Moderate"
            assessment = "Moderate drought risk. Water conservation measures recommended."
        elif suitability_score >= 35:
            risk_level = "High"
            assessment = "High drought risk. Requires reliable water supply and irrigation systems."
        else:
            risk_level = "Severe"
            assessment = "Severe drought conditions. Critical water infrastructure planning essential."
        
        return {
            'drought_risk_level': risk_level,
            'annual_precipitation_mm': round(annual_precip_mm, 2),
            'ndvi_recent': round(ndvi_value, 3),
            'vegetation_health': 'Healthy' if ndvi_value > 0.6 else 'Moderate' if ndvi_value > 0.4 else 'Stressed',
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_drought_conditions(-0.3031, 36.0800)
    print("Drought Conditions Analysis:")
    print(f"  Risk Level: {result.get('drought_risk_level', 'N/A')}")
    print(f"  Annual Precipitation: {result.get('annual_precipitation_mm', 'N/A')} mm")
    print(f"  Vegetation Health: {result.get('vegetation_health', 'N/A')}")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
