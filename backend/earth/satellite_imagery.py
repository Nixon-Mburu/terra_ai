import os
import ee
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
            os.path.dirname(os.path.dirname(__file__)), 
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

def get_imagery(lat: float, lon: float, zoom: int = 13, start_date: str = None, 
                end_date: str = None, resolution: str = 'high') -> dict:
    try:
        _initialize_ee()
        
        import datetime
        if not end_date:
            end_date = datetime.date.today().isoformat()
        
        if not start_date:
            start_dt = datetime.date.today() - datetime.timedelta(days=180)
            start_date = start_dt.isoformat()
        
        end_date_ee = ee.Date(end_date)
        start_date_ee = ee.Date(start_date)
        
        point = ee.Geometry.Point([lon, lat])
        
        zoom_to_degrees = {
            8: 2.0, 9: 1.0, 10: 0.5, 11: 0.25, 12: 0.125, 
            13: 0.0625, 14: 0.03125, 15: 0.015625, 
            16: 0.0078125, 17: 0.00390625, 18: 0.001953125
        }
        buffer_degrees = zoom_to_degrees.get(zoom, 0.0625)
        
        west = lon - buffer_degrees
        east = lon + buffer_degrees
        south = lat - buffer_degrees
        north = lat + buffer_degrees
        
        region = ee.Geometry.Rectangle([west, south, east, north])
        
        try:
            if resolution == 'high':
                collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                             .filterBounds(region)
                             .filterDate(start_date_ee, end_date_ee)
                             .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30))
                             .limit(10))
                
                if collection.size().getInfo() == 0:
                    raise Exception("No Sentinel-2 images found")
                
                image = collection.median().clip(region)
                
                vis_params = {
                    'min': 0,
                    'max': 2500,
                    'bands': ['B4', 'B3', 'B2'],
                    'gamma': 1.3
                }
            else:
                collection = (ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
                             .filterBounds(region)
                             .filterDate(start_date_ee, end_date_ee)
                             .filter(ee.Filter.lt('CLOUD_COVER', 30))
                             .limit(10))
                
                image = collection.median().clip(region)
                
                vis_params = {
                    'min': 7000,
                    'max': 12000,
                    'bands': ['SR_B4', 'SR_B3', 'SR_B2']
                }
            
            map_id_dict = image.getMapId(vis_params)
            
            return {
                'success': True,
                'tile_url': map_id_dict['tile_fetcher'].url_format,
                'map_id': map_id_dict['mapid'],
                'token': map_id_dict['token'],
                'center': [lon, lat],
                'zoom': zoom,
                'bounds': [[west, south], [east, north]],
                'resolution': resolution,
                'date_range': {
                    'start': start_date,
                    'end': end_date
                }
            }
        except Exception as inner_error:
            # Fallback to Landsat if high resolution fails
            try:
                collection = (ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
                             .filterBounds(region)
                             .filterDate(start_date_ee, end_date_ee)
                             .filter(ee.Filter.lt('CLOUD_COVER', 30))
                             .limit(10))
                
                image = collection.median().clip(region)
                map_id_dict = image.getMapId({
                    'min': 7000,
                    'max': 12000,
                    'bands': ['SR_B4', 'SR_B3', 'SR_B2']
                })
                
                return {
                    'success': True,
                    'tile_url': map_id_dict['tile_fetcher'].url_format,
                    'map_id': map_id_dict['mapid'],
                    'token': map_id_dict['token'],
                    'center': [lon, lat],
                    'zoom': zoom,
                    'bounds': [[west, south], [east, north]],
                    'resolution': 'low',
                    'date_range': {
                        'start': start_date,
                        'end': end_date
                    },
                    'note': 'Using Landsat fallback'
                }
            except:
                raise inner_error
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'message': f'Failed to retrieve satellite imagery: {str(e)}'
        }

def get_static_image(lat: float, lon: float, width: int = 800, height: int = 600,
                    start_date: str = None, end_date: str = None) -> dict:
    try:
        _initialize_ee()
        
        import datetime
        if not end_date:
            end_date = datetime.date.today().isoformat()
        
        if not start_date:
            start_dt = datetime.date.today() - datetime.timedelta(days=180)
            start_date = start_dt.isoformat()
        
        end_date_ee = ee.Date(end_date)
        start_date_ee = ee.Date(start_date)
        
        point = ee.Geometry.Point([lon, lat])
        region = point.buffer(5000).bounds()
        
        collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                     .filterBounds(region)
                     .filterDate(start_date_ee, end_date_ee)
                     .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
                     .select(['B4', 'B3', 'B2']))
        
        image = collection.median().clip(region)
        
        thumbnail_url = image.getThumbURL({
            'min': 0,
            'max': 3000,
            'dimensions': f'{width}x{height}',
            'region': region,
            'format': 'png'
        })
        
        bounds = region.bounds().getInfo()['coordinates'][0]
        
        return {
            'success': True,
            'image_url': thumbnail_url,
            'bounds': bounds,
            'size': {'width': width, 'height': height}
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
