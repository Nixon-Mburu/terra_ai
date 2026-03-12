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

def analyze_housing_density(lat: float, lon: float, buffer_km: float = 2.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        landcover = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map')
        
        area_image = ee.Image.pixelArea().addBands(landcover)
        
        stats = area_image.reduceRegion(
            reducer=ee.Reducer.sum().group(
                groupField=1,
                groupName='class'
            ),
            geometry=area,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        groups = stats.get('groups', [])
        total_area = sum([group['sum'] for group in groups])
        
        built_up_area = 0
        for group in groups:
            if group['class'] == 50:
                built_up_area = group['sum']
                break
        
        built_up_percentage = (built_up_area / total_area * 100) if total_area > 0 else 0
        
        if 20 <= built_up_percentage <= 60:
            suitability_score = 90 + (40 - abs(built_up_percentage - 40)) / 4
        elif built_up_percentage < 20:
            suitability_score = 70 + built_up_percentage
        else:
            suitability_score = max(50, 110 - built_up_percentage)
        
        suitability_score = round(min(100, suitability_score), 2)
        
        if built_up_percentage < 5:
            density_level = "Rural/Undeveloped"
            assessment = "Rural area with minimal development. Suitable for greenfield projects."
        elif built_up_percentage < 20:
            density_level = "Low Density"
            assessment = "Low-density area. Good for residential or institutional development."
        elif built_up_percentage < 40:
            density_level = "Moderate Density"
            assessment = "Moderate density. Balanced development opportunities with existing infrastructure."
        elif built_up_percentage < 60:
            density_level = "High Density"
            assessment = "High-density urban area. Suitable for infill development and densification."
        else:
            density_level = "Very High Density"
            assessment = "Very high-density area. Limited space, focus on vertical development or redevelopment."
        
        return {
            'density_level': density_level,
            'built_up_percentage': round(built_up_percentage, 2),
            'analysis_area_km2': round(total_area / 1_000_000, 2),
            'built_up_area_km2': round(built_up_area / 1_000_000, 3),
            'suitability_score': suitability_score,
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_housing_density(-0.3031, 36.0800)
    print("Housing Density Analysis:")
    print(f"  Density Level: {result.get('density_level', 'N/A')}")
    print(f"  Built-up: {result.get('built_up_percentage', 'N/A')}%")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
