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

def analyze_energy_resources(lat: float, lon: float, buffer_km: float = 1.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
        
        solar = ee.ImageCollection('ECMWF/ERA5/DAILY') \
            .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')) \
            .select('surface_solar_radiation_downwards_sum')
        
        if solar.size().getInfo() == 0:
            return {
                'error': 'No solar radiation data available',
                'suitability_score': 50.0
            }
        
        mean_solar = solar.mean()
        
        stats = mean_solar.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=27830,
            maxPixels=1e9
        ).getInfo()
        
        solar_radiation_j = stats.get('surface_solar_radiation_downwards_sum', 0)
        solar_radiation_kwh = solar_radiation_j / 3600000
        
        if solar_radiation_kwh >= 5.5:
            suitability_score = 100
        elif solar_radiation_kwh >= 5.0:
            suitability_score = 90
        elif solar_radiation_kwh >= 4.5:
            suitability_score = 80
        elif solar_radiation_kwh >= 4.0:
            suitability_score = 70
        elif solar_radiation_kwh >= 3.5:
            suitability_score = 60
        else:
            suitability_score = max(30, 60 - (3.5 - solar_radiation_kwh) * 10)
        
        if suitability_score >= 85:
            potential = "Excellent"
            assessment = "Excellent solar potential. Ideal for large-scale solar installations."
        elif suitability_score >= 70:
            potential = "Good"
            assessment = "Good solar potential. Suitable for solar power generation."
        elif suitability_score >= 55:
            potential = "Moderate"
            assessment = "Moderate solar potential. Viable for supplementary solar energy."
        else:
            potential = "Limited"
            assessment = "Limited solar potential. Other energy sources may be more cost-effective."
        
        return {
            'solar_potential': potential,
            'avg_solar_radiation_kwh_m2_day': round(solar_radiation_kwh, 2),
            'estimated_annual_kwh_m2': round(solar_radiation_kwh * 365, 2),
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_energy_resources(-0.3031, 36.0800)
    if 'error' not in result:
        print("Energy Resources Analysis:")
        print(f"  Solar Potential: {result.get('solar_potential', 'N/A')}")
        print(f"  Daily Radiation: {result.get('avg_solar_radiation_kwh_m2_day', 'N/A')} kWh/m²/day")
        print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
        print(f"  Assessment: {result.get('assessment', 'N/A')}")
    else:
        print(f"Error: {result['error']}")
