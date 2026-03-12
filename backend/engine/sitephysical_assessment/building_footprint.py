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

def analyze_building_footprint(lat: float, lon: float, buffer_km: float = 1.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        landcover = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map')
        
        built_up = landcover.eq(50)
        
        area_image = ee.Image.pixelArea().updateMask(built_up)
        
        stats = area_image.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=area,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        total_area = 3.14159 * (buffer_km * 1000) ** 2
        built_area = stats.get('area', 0)
        coverage_percentage = (built_area / total_area * 100) if total_area > 0 else 0
        
        if 10 <= coverage_percentage <= 50:
            suitability_score = 100 - abs(coverage_percentage - 30)
        elif coverage_percentage < 10:
            suitability_score = 70 + coverage_percentage * 2
        else:
            suitability_score = max(40, 100 - (coverage_percentage - 50) * 0.8)
        
        suitability_score = round(suitability_score, 2)
        
        if coverage_percentage < 5:
            coverage_level = "Minimal"
            assessment = "Minimal existing buildings. Greenfield site requiring full infrastructure."
        elif coverage_percentage < 15:
            coverage_level = "Low"
            assessment = "Low building coverage. Good opportunity for planned development."
        elif coverage_percentage < 35:
            coverage_level = "Moderate"
            assessment = "Moderate building density. Infrastructure likely exists, space available."
        elif coverage_percentage < 60:
            coverage_level = "High"
            assessment = "High building coverage. Limited space for new construction, consider infill."
        else:
            coverage_level = "Very High"
            assessment = "Very high building density. Primarily redevelopment opportunities."
        
        return {
            'coverage_level': coverage_level,
            'building_coverage_percentage': round(coverage_percentage, 2),
            'built_area_m2': round(built_area, 2),
            'analysis_area_m2': round(total_area, 2),
            'available_space_percentage': round(100 - coverage_percentage, 2),
            'suitability_score': suitability_score,
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_building_footprint(-0.3031, 36.0800)
    print("Building Footprint Analysis:")
    print(f"  Coverage Level: {result.get('coverage_level', 'N/A')}")
    print(f"  Building Coverage: {result.get('building_coverage_percentage', 'N/A')}%")
    print(f"  Available Space: {result.get('available_space_percentage', 'N/A')}%")
    print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
    print(f"  Assessment: {result.get('assessment', 'N/A')}")
