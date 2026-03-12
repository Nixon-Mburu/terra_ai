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

def analyze_soil_moisture(lat: float, lon: float, buffer_km: float = 1.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)
        
        smap = ee.ImageCollection('NASA/SMAP/SPL4SMGP/008') \
            .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')) \
            .select('sm_surface')
        
        if smap.size().getInfo() == 0:
            return {
                'error': 'No soil moisture data available for this location/period',
                'suitability_score': 50.0
            }
        
        mean_image = smap.mean()
        stats = mean_image.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                ee.Reducer.min(), '', True
            ).combine(
                ee.Reducer.max(), '', True
            ),
            geometry=area,
            scale=9000,
            maxPixels=1e9
        ).getInfo()
        
        mean_moisture = stats.get('sm_surface_mean', 0) * 100
        min_moisture = stats.get('sm_surface_min', 0) * 100
        max_moisture = stats.get('sm_surface_max', 0) * 100
        
        if 15 <= mean_moisture <= 30:
            suitability_score = 100 - abs(22.5 - mean_moisture) * 2
        elif mean_moisture < 15:
            suitability_score = 60 + (mean_moisture * 2.67)
        else:
            suitability_score = max(30, 100 - (mean_moisture - 30) * 1.5)
        
        if mean_moisture < 10:
            condition = "Very Dry"
            assessment = "Low soil moisture. May require irrigation and special foundation considerations."
        elif mean_moisture < 20:
            condition = "Dry"
            assessment = "Below-average soil moisture. Good for construction with standard drainage."
        elif mean_moisture < 35:
            condition = "Moderate"
            assessment = "Healthy soil moisture levels. Suitable for most construction types."
        elif mean_moisture < 50:
            condition = "Moist"
            assessment = "High soil moisture. Enhanced drainage systems recommended."
        else:
            condition = "Very Moist/Saturated"
            assessment = "Saturated soils. Significant drainage and foundation engineering required."
        
        return {
            'mean_soil_moisture_percent': round(mean_moisture, 2),
            'min_soil_moisture_percent': round(min_moisture, 2),
            'max_soil_moisture_percent': round(max_moisture, 2),
            'moisture_condition': condition,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment,
            'data_period_days': 90
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_soil_moisture(-0.3031, 36.0800)
    if 'error' not in result:
        print("Soil Moisture Analysis:")
        print(f"  Condition: {result.get('moisture_condition', 'N/A')}")
        print(f"  Mean Moisture: {result.get('mean_soil_moisture_percent', 'N/A')}%")
        print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
        print(f"  Assessment: {result.get('assessment', 'N/A')}")
    else:
        print(f"Error: {result['error']}")
