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

def analyze_land_productivity(lat: float, lon: float, buffer_km: float = 2.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=180)
        
        ndvi = ee.ImageCollection('MODIS/061/MOD13Q1') \
            .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')) \
            .select('NDVI')
        
        if ndvi.size().getInfo() == 0:
            return {
                'error': 'No NDVI data available',
                'suitability_score': 50.0
            }
        
        mean_ndvi = ndvi.mean().multiply(0.0001)
        
        stats = mean_ndvi.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=250,
            maxPixels=1e9
        ).getInfo()
        
        ndvi_value = stats.get('NDVI', 0)
        
        landcover = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map')
        lc_stats = landcover.reduceRegion(
            reducer=ee.Reducer.mode(),
            geometry=area,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        lc_class = lc_stats.get('Map', 50)
        
        if ndvi_value > 0.7:
            productivity_score = 65
            productivity_level = "Very High"
        elif ndvi_value > 0.5:
            productivity_score = 75
            productivity_level = "High"
        elif ndvi_value > 0.3:
            productivity_score = 85
            productivity_level = "Moderate"
        elif ndvi_value > 0.1:
            productivity_score = 90
            productivity_level = "Low"
        else:
            productivity_score = 95
            productivity_level = "Very Low/Barren"
        
        land_types = {
            10: "Forest",
            20: "Shrubland",
            30: "Grassland",
            40: "Cropland",
            50: "Built-up",
            60: "Barren",
            80: "Water"
        }
        
        land_type = land_types.get(lc_class, "Mixed")
        
        if lc_class == 40:
            assessment = "Agricultural land with high productivity. Consider agricultural impact in planning."
        elif lc_class == 10:
            assessment = "Forested area. Environmental clearances and reforestation plans required."
        elif lc_class == 50:
            assessment = "Already developed area. Suitable for infill or redevelopment."
        elif lc_class == 60:
            assessment = "Low productivity land, minimal agricultural value. Good for development."
        else:
            assessment = f"{land_type} area with {productivity_level.lower()} productivity."
        
        return {
            'productivity_level': productivity_level,
            'ndvi_value': round(ndvi_value, 3),
            'land_type': land_type,
            'suitability_score': round(productivity_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

if __name__ == "__main__":
    result = analyze_land_productivity(-0.3031, 36.0800)
    if 'error' not in result:
        print("Land Productivity Analysis:")
        print(f"  Productivity: {result.get('productivity_level', 'N/A')}")
        print(f"  NDVI: {result.get('ndvi_value', 'N/A')}")
        print(f"  Land Type: {result.get('land_type', 'N/A')}")
        print(f"  Score: {result.get('suitability_score', 'N/A')}/100")
        print(f"  Assessment: {result.get('assessment', 'N/A')}")
    else:
        print(f"Error: {result['error']}")
