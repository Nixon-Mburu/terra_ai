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

def analyze_population_density(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        population = ee.ImageCollection('WorldPop/GP/100m/pop') \
            .filterBounds(area) \
            .sort('system:time_start', False) \
            .first()
        
        pop_stats = population.reduceRegion(
            reducer=ee.Reducer.sum().combine(
                ee.Reducer.mean(), '', True
            ),
            geometry=area,
            scale=100,
            maxPixels=1e9
        ).getInfo()
        
        total_population = pop_stats.get('population_sum', 0)
        mean_density = pop_stats.get('population_mean', 0)
        
        area_km2 = (buffer_km ** 2) * 3.14159
        population_density = total_population / area_km2 if area_km2 > 0 else 0
        
        if population_density < 50:
            density_score = 70
        elif population_density < 200:
            density_score = 95
        elif population_density < 1000:
            density_score = 100
        elif population_density < 5000:
            density_score = 90
        else:
            density_score = 75
        
        suitability_score = density_score
        
        if population_density < 50:
            assessment = f"Rural area with low population density ({population_density:.0f} people/km²). Limited immediate labor pool and market."
            density_category = "Rural"
        elif population_density < 200:
            assessment = f"Suburban area ({population_density:.0f} people/km²). Good balance of workforce availability and space."
            density_category = "Suburban"
        elif population_density < 1000:
            assessment = f"Urban area ({population_density:.0f} people/km²). Good population base for labor and services."
            density_category = "Urban"
        elif population_density < 5000:
            assessment = f"Dense urban area ({population_density:.0f} people/km²). High workforce availability but potential congestion."
            density_category = "Dense Urban"
        else:
            assessment = f"Very dense area ({population_density:.0f} people/km²). Excellent market but high competition and congestion."
            density_category = "Very Dense"
        
        return {
            'total_population': int(total_population),
            'population_density_per_km2': round(population_density, 2),
            'mean_density': round(mean_density, 2),
            'density_category': density_category,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 75.0,
            'assessment': 'Unable to assess population density. Assumed moderate.'
        }

if __name__ == "__main__":
    result = analyze_population_density(-0.3031, 36.0800)
    print(f"Population: {result.get('total_population', 'N/A')}")
    print(f"Density: {result.get('population_density_per_km2', 'N/A')} people/km²")
    print(f"Score: {result.get('suitability_score', 'N/A')}/100")