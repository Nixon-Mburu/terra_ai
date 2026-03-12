import ee
from typing import Dict

def analyze_urban_sprawl(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    try:
        ee.Initialize()
        
        point = ee.Geometry.Point([lon, lat])
        region = point.buffer(buffer_km * 1000)
        
        worldcover_2021 = ee.ImageCollection('ESA/WorldCover/v200').first()
        built_up_2021 = worldcover_2021.eq(50)
        
        built_stats = built_up_2021.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=region,
            scale=100,
            maxPixels=1e9
        )
        
        built_percentage = built_stats.getInfo().get('Map', 0) * 100
        
        modis_2010 = ee.ImageCollection('MODIS/006/MCD12Q1').filterDate('2010-01-01', '2010-12-31').first().select('LC_Type1')
        historical_built = modis_2010.eq(13)
        
        hist_stats = historical_built.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=region,
            scale=500,
            maxPixels=1e9
        )
        
        historical_percentage = hist_stats.getInfo().get('LC_Type1', 0) * 100
        
        expansion_rate = built_percentage - historical_percentage
        
        if expansion_rate < 5:
            sprawl_level = "Low"
            suitability_score = 95
            assessment = f"Minimal urban sprawl. Built-up area: {round(built_percentage, 2)}%, expansion rate: {round(expansion_rate, 2)}%. Well-controlled growth."
        elif expansion_rate < 15:
            sprawl_level = "Moderate"
            suitability_score = 75
            assessment = f"Moderate urban expansion. Built-up: {round(built_percentage, 2)}%, expansion: {round(expansion_rate, 2)}%. Growing but manageable."
        else:
            sprawl_level = "High"
            suitability_score = 50
            assessment = f"High urban sprawl. Built-up: {round(built_percentage, 2)}%, expansion: {round(expansion_rate, 2)}%. Rapid uncontrolled growth."
        
        return {
            'current_built_percentage': round(built_percentage, 2),
            'historical_built_percentage': round(historical_percentage, 2),
            'expansion_rate_percentage': round(expansion_rate, 2),
            'sprawl_level': sprawl_level,
            'suitability_score': round(suitability_score, 2),
            'assessment': assessment
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 70.0,
            'assessment': 'Unable to assess urban sprawl. Assumed moderate development.'
        }

if __name__ == "__main__":
    result = analyze_urban_sprawl(-0.3031, 36.0800)
    print(f"Sprawl Level: {result.get('sprawl_level', 'N/A')}")
    print(f"Score: {result.get('suitability_score', 'N/A')}/100")
