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

def analyze_invasive_species_risk(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        end_date = ee.Date(ee.Date.now())
        start_date = end_date.advance(-90, 'day')
        
        s2 = ee.ImageCollection('COPERNICUS/S2_SR') \
            .filterDate(start_date, end_date) \
            .filterBounds(area) \
            .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20)) \
            .median()
        
        ndvi = s2.normalizedDifference(['B8', 'B4']).rename('NDVI')
        
        ndvi_stats = ndvi.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                ee.Reducer.stdDev(), '', True
            ),
            geometry=area,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        ndvi_mean = ndvi_stats.get('NDVI_mean', 0.3)
        ndvi_std = ndvi_stats.get('NDVI_stdDev', 0.1)
        
        
        if ndvi_std > 0.25:
            variability_risk = 40
        elif ndvi_std > 0.15:
            variability_risk = 20
        else:
            variability_risk = 10
        
        if ndvi_mean > 0.8:
            ndvi_risk = 20
        elif ndvi_mean < 0.2:
            ndvi_risk = 5
        else:
            ndvi_risk = 10
        
        total_risk = variability_risk + ndvi_risk
        
        suitability_score = 100 - total_risk
        
        if total_risk < 20:
            risk_level = "Low"
            assessment = "Low invasive species risk. Vegetation patterns appear normal and uniform."
        elif total_risk < 40:
            risk_level = "Moderate"
            assessment = "Moderate invasive species risk. Some vegetation irregularities detected. Monitoring recommended."
        else:
            risk_level = "High"
            assessment = "High invasive species risk. Significant vegetation variability suggests potential invasive patches. Detailed survey recommended."
        
        return {
            'ndvi_mean': round(ndvi_mean, 3),
            'ndvi_variability': round(ndvi_std, 3),
            'risk_level': risk_level,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 75.0,
            'assessment': 'Unable to assess invasive species risk. Assumed moderate.'
        }

if __name__ == "__main__":
    result = analyze_invasive_species_risk(-0.3031, 36.0800)
    print(f"Risk Level: {result.get('risk_level', 'N/A')}")
    print(f"Score: {result.get('suitability_score', 'N/A')}/100")