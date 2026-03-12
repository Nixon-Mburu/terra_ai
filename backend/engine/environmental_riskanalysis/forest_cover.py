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

def analyze_forest_cover(lat: float, lon: float, buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        point = ee.Geometry.Point([lon, lat])
        area = point.buffer(buffer_km * 1000)
        
        gfc = ee.Image('UMD/hansen/global_forest_change_2023_v1_11')
        
        tree_cover = gfc.select('treecover2000')
        loss = gfc.select('loss')
        gain = gfc.select('gain')
        
        stats = tree_cover.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        loss_stats = loss.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        gain_stats = gain.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=area,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        forest_cover_pct = stats.get('treecover2000', 0)
        forest_loss_pixels = loss_stats.get('loss', 0)
        forest_gain_pixels = gain_stats.get('gain', 0)
        
        if forest_cover_pct < 10:
            cover_score = 100
        elif forest_cover_pct < 30:
            cover_score = 95
        elif forest_cover_pct < 50:
            cover_score = 85
        elif forest_cover_pct < 70:
            cover_score = 70
        else:
            cover_score = 60
        
        if forest_loss_pixels > 1000:
            loss_penalty = 15
        elif forest_loss_pixels > 500:
            loss_penalty = 10
        elif forest_loss_pixels > 100:
            loss_penalty = 5
        else:
            loss_penalty = 0
        
        suitability_score = max(50, cover_score - loss_penalty)
        
        if forest_cover_pct < 10:
            assessment = "Minimal forest cover. Low environmental constraints for development."
        elif forest_cover_pct < 30:
            assessment = f"Light forest cover ({forest_cover_pct:.1f}%). Manageable clearing with proper permits."
        elif forest_cover_pct < 50:
            assessment = f"Moderate forest cover ({forest_cover_pct:.1f}%). Environmental impact assessment recommended."
        else:
            assessment = f"Heavy forest cover ({forest_cover_pct:.1f}%). Significant environmental restrictions likely."
        
        if forest_loss_pixels > 500:
            assessment += f" Recent deforestation detected ({forest_loss_pixels} pixels). Environmental scrutiny expected."
        
        return {
            'forest_cover_percentage': round(forest_cover_pct, 2),
            'forest_loss_pixels': int(forest_loss_pixels),
            'forest_gain_pixels': int(forest_gain_pixels),
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 75.0,
            'assessment': 'Unable to assess forest cover. Assumed moderate.'
        }

if __name__ == "__main__":
    result = analyze_forest_cover(-0.3031, 36.0800)
    print(f"Forest Cover: {result.get('forest_cover_percentage', 'N/A')}%")
    print(f"Score: {result.get('suitability_score', 'N/A')}/100")