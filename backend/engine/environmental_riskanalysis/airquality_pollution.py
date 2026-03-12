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

def analyze_air_quality(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        end_date = ee.Date(ee.Date.now())
        start_date = end_date.advance(-30, 'day')
        
        no2 = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_NO2') \
            .select('NO2_column_number_density') \
            .filterDate(start_date, end_date) \
            .filterBounds(area) \
            .mean()
        
        co = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_CO') \
            .select('CO_column_number_density') \
            .filterDate(start_date, end_date) \
            .filterBounds(area) \
            .mean()
        
        aerosol = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_AER_AI') \
            .select('absorbing_aerosol_index') \
            .filterDate(start_date, end_date) \
            .filterBounds(area) \
            .mean()
        
        no2_stats = no2.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=1000,
            maxPixels=1e9
        ).getInfo()
        
        co_stats = co.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=1000,
            maxPixels=1e9
        ).getInfo()
        
        aerosol_stats = aerosol.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=1000,
            maxPixels=1e9
        ).getInfo()
        
        no2_value = no2_stats.get('NO2_column_number_density', 0) or 0
        co_value = co_stats.get('CO_column_number_density', 0) or 0
        aerosol_value = aerosol_stats.get('absorbing_aerosol_index', 0) or 0
        
        no2_molm2 = no2_value * 1e6
        co_molm2 = co_value * 1e3
        
        
        if no2_molm2 < 50:
            no2_score = 100
        elif no2_molm2 < 100:
            no2_score = 90 - (no2_molm2 - 50) * 0.4
        elif no2_molm2 < 150:
            no2_score = 70 - (no2_molm2 - 100) * 0.4
        else:
            no2_score = max(30, 50 - (no2_molm2 - 150) * 0.3)
        
        if co_molm2 < 0.02:
            co_score = 100
        elif co_molm2 < 0.04:
            co_score = 85 - (co_molm2 - 0.02) * 500
        else:
            co_score = max(40, 75 - (co_molm2 - 0.04) * 500)
        
        if aerosol_value < 0.5:
            aerosol_score = 100
        elif aerosol_value < 1.5:
            aerosol_score = 90 - (aerosol_value - 0.5) * 20
        else:
            aerosol_score = max(40, 70 - (aerosol_value - 1.5) * 15)
        
        suitability_score = (no2_score * 0.4 + co_score * 0.3 + aerosol_score * 0.3)
        
        if suitability_score >= 85:
            assessment = "Excellent air quality. Minimal pollution levels suitable for all development types."
            aqi_category = "Good"
        elif suitability_score >= 70:
            assessment = "Good air quality. Acceptable pollution levels for residential and commercial development."
            aqi_category = "Moderate"
        elif suitability_score >= 55:
            assessment = "Moderate air quality. Some pollution concerns, monitor for sensitive populations."
            aqi_category = "Moderate"
        else:
            assessment = "Poor air quality. Elevated pollution levels may require mitigation measures."
            aqi_category = "Poor"
        
        return {
            'no2_level_umol_m2': round(no2_molm2, 4),
            'co_level_mmol_m2': round(co_molm2, 6),
            'aerosol_index': round(aerosol_value, 3),
            'air_quality_category': aqi_category,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment,
            'data_period': '30-day average'
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 65.0,
            'assessment': 'Unable to assess air quality due to data unavailability. Assumed moderate.'
        }

if __name__ == "__main__":
    result = analyze_air_quality(-0.3031, 36.0800)
    print("Air Quality Analysis:")
    print(f"  NO2 Level: {result.get('no2_level_umol_m2', 'N/A')} µmol/m²")
    print(f"  CO Level: {result.get('co_level_mmol_m2', 'N/A')} mmol/m²")
    print(f"  Aerosol Index: {result.get('aerosol_index', 'N/A')}")
    print(f"  Category: {result.get('air_quality_category', 'N/A')}")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")