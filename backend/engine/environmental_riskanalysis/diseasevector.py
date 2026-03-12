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

def analyze_disease_vector_risk(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        end_date = ee.Date(ee.Date.now())
        start_date = end_date.advance(-90, 'day')
        
        temp = ee.ImageCollection('ECMWF/ERA5/DAILY') \
            .filterDate(start_date, end_date) \
            .select('mean_2m_air_temperature') \
            .mean()
        
        precip = ee.ImageCollection('ECMWF/ERA5/DAILY') \
            .filterDate(start_date, end_date) \
            .select('total_precipitation') \
            .sum()
        
        water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence')
        
        temp_stats = temp.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=11132,
            maxPixels=1e9
        ).getInfo()
        
        precip_stats = precip.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=11132,
            maxPixels=1e9
        ).getInfo()
        
        water_stats = water.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        mean_temp_k = temp_stats.get('mean_2m_air_temperature', 293.15)
        mean_temp_c = mean_temp_k - 273.15
        total_precip_m = precip_stats.get('total_precipitation', 0.1)
        water_occurrence = water_stats.get('occurrence', 0)
        
        if 20 <= mean_temp_c <= 30:
            temp_risk = 40
        elif 15 <= mean_temp_c < 20 or 30 < mean_temp_c <= 35:
            temp_risk = 25
        else:
            temp_risk = 10
        
        precip_3month_mm = total_precip_m * 1000
        if precip_3month_mm > 500:
            precip_risk = 30
        elif precip_3month_mm > 250:
            precip_risk = 20
        else:
            precip_risk = 10
        
        if water_occurrence > 50:
            water_risk = 20
        elif water_occurrence > 20:
            water_risk = 10
        else:
            water_risk = 5
        
        total_risk = temp_risk + precip_risk + water_risk
        suitability_score = 100 - total_risk
        
        if total_risk > 60:
            risk_level = "High"
            assessment = "High disease vector risk. Warm, wet conditions favor mosquitoes and other vectors. Prevention measures essential."
        elif total_risk > 40:
            risk_level = "Moderate"
            assessment = "Moderate vector risk. Some environmental conditions favor disease vectors. Basic prevention recommended."
        else:
            risk_level = "Low"
            assessment = "Low disease vector risk. Environmental conditions not ideal for vector proliferation."
        
        return {
            'mean_temperature_celsius': round(mean_temp_c, 2),
            'precipitation_3month_mm': round(precip_3month_mm, 2),
            'water_occurrence_pct': round(water_occurrence, 2),
            'risk_level': risk_level,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 70.0,
            'assessment': 'Unable to assess disease vector risk. Assumed moderate.'
        }

if __name__ == "__main__":
    result = analyze_disease_vector_risk(-0.3031, 36.0800)
    print(f"Risk Level: {result.get('risk_level', 'N/A')}")
    print(f"Score: {result.get('suitability_score', 'N/A')}/100")