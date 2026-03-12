import os
from functools import lru_cache

try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv(*args, **kwargs):
        return False

import ee

@lru_cache(maxsize=1)
def _initialize_ee() -> None:
    load_dotenv()

    service_account = os.getenv("EE_SERVICE_ACCOUNT")
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if service_account and credentials_path and os.path.exists(credentials_path):
        credentials = ee.ServiceAccountCredentials(service_account, credentials_path)
        ee.Initialize(credentials)
    else:
        try:
            ee.Initialize()
        except Exception:
            raise

@lru_cache(maxsize=1024)
def _get_place_stats_cached(lat_key: float, lon_key: float) -> dict:
    point = ee.Geometry.Point([float(lon_key), float(lat_key)])

    elevation_img = ee.Image("CGIAR/SRTM90_V4")
    elev_dict = elevation_img.reduceRegion(
        reducer=ee.Reducer.first(),
        geometry=point,
        scale=90,
        maxPixels=1_000_000_000,
    )
    elevation = elev_dict.get("elevation")

    pop_img = ee.Image("CIESIN/GPWv411/GPW_Population_Density").select(
        "population_density"
    )
    pop_dict = pop_img.reduceRegion(
        reducer=ee.Reducer.first(),
        geometry=point,
        scale=1000,
        maxPixels=1_000_000_000,
    )
    population_density = pop_dict.get("population_density")

    try:
        elev_val = ee.Number(elevation).getInfo()
    except Exception:
        elev_val = None

    try:
        pop_val = ee.Number(population_density).getInfo()
    except Exception:
        pop_val = None

    return {
        "elevation_m": elev_val,
        "population_density_km2": pop_val,
    }

def get_place_stats(lat: float, lon: float) -> dict:
    _initialize_ee()

    lat_key = round(float(lat), 3)
    lon_key = round(float(lon), 3)
    return _get_place_stats_cached(lat_key, lon_key)
