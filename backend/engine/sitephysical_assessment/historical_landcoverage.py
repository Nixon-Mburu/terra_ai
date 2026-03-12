import os
import ee
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from functools import lru_cache
import requests
from time import sleep

try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv(*args, **kwargs):
        return False

LAND_COVER_CLASSES = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen"
}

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

def _get_area_of_interest(lat: float, lon: float, buffer_km: float = 5.0) -> ee.Geometry:
    point = ee.Geometry.Point([lon, lat])
    return point.buffer(buffer_km * 1000)

def _get_land_cover_for_year(aoi: ee.Geometry, year: int) -> ee.Image:
    if year >= 2021:
        year = 2021
    
    if year >= 2020:
        try:
            collection = ee.ImageCollection('ESA/WorldCover/v200').filterBounds(aoi)
            
            start_date = f'{year}-01-01'
            end_date = f'{year}-12-31'
            
            filtered = collection.filterDate(start_date, end_date)
            
            if filtered.size().getInfo() > 0:
                image = filtered.first()
                return image.select('Map').clip(aoi)
        except Exception as e:
            print(f"ESA WorldCover error: {e}")
    
    start_date = f'{year}-01-01'
    end_date = f'{year}-12-31'
    
    try:
        dw_collection = (ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1')
                         .filterBounds(aoi)
                         .filterDate(start_date, end_date))
        
        if dw_collection.size().getInfo() > 0:
            classification = dw_collection.select('label').mode().clip(aoi)
            return classification
    except Exception as e:
        print(f"Dynamic World error: {e}")
    
    try:
        copernicus = (ee.ImageCollection('COPERNICUS/Landcover/100m/Proba-V-C3/Global')
                      .filterDate(start_date, end_date)
                      .first())
        
        if copernicus is not None:
            return copernicus.select('discrete_classification').clip(aoi)
    except Exception as e:
        print(f"Copernicus error: {e}")
    
    return None

def _calculate_land_cover_statistics(image: ee.Image, aoi: ee.Geometry) -> Dict[str, float]:
    area_image = ee.Image.pixelArea().addBands(image)
    
    stats = area_image.reduceRegion(
        reducer=ee.Reducer.sum().group(
            groupField=1,
            groupName='class'
        ),
        geometry=aoi,
        scale=30,
        maxPixels=1e9
    )
    
    groups = ee.List(stats.get('groups'))
    
    try:
        groups_info = groups.getInfo()
        
        total_area = sum([group['sum'] for group in groups_info])
        
        statistics = {}
        for group in groups_info:
            class_value = int(group['class'])
            area = group['sum']
            percentage = (area / total_area) * 100
            
            class_name = LAND_COVER_CLASSES.get(class_value, f"Class_{class_value}")
            statistics[class_name] = round(percentage, 2)
        
        return statistics
    except Exception as e:
        print(f"Error calculating statistics: {e}")
        return {}

def _detect_land_cover_changes(stats_baseline: Dict[str, float], 
                                stats_current: Dict[str, float]) -> Dict[str, Dict]:
    changes = {}
    
    all_classes = set(list(stats_baseline.keys()) + list(stats_current.keys()))
    
    for land_class in all_classes:
        baseline_pct = stats_baseline.get(land_class, 0.0)
        current_pct = stats_current.get(land_class, 0.0)
        
        absolute_change = current_pct - baseline_pct
        
        if baseline_pct > 0:
            relative_change = (absolute_change / baseline_pct) * 100
        else:
            relative_change = 100.0 if current_pct > 0 else 0.0
        
        is_significant = abs(absolute_change) >= 5.0 or abs(relative_change) >= 50.0
        
        changes[land_class] = {
            'baseline_percentage': round(baseline_pct, 2),
            'current_percentage': round(current_pct, 2),
            'absolute_change': round(absolute_change, 2),
            'relative_change': round(relative_change, 2),
            'significant': is_significant
        }
    
    return changes

def _calculate_urbanization_score(changes: Dict[str, Dict]) -> Tuple[float, str]:
    built_up_change = changes.get('Built-up', {})
    
    if not built_up_change:
        return 50.0, "No built-up area data available for assessment."
    
    current_pct = built_up_change.get('current_percentage', 0)
    absolute_change = built_up_change.get('absolute_change', 0)
    baseline_pct = built_up_change.get('baseline_percentage', 0)
    
    base_score = min(current_pct * 2, 60)
    growth_score = min(absolute_change * 4, 40)
    
    total_score = base_score + growth_score
    score = round(min(max(total_score, 0), 100), 2)
    
    explanation = f"The area currently has {current_pct:.1f}% built-up coverage"
    
    if absolute_change > 10:
        explanation += f", showing rapid urbanization with a {absolute_change:.1f}% increase from {baseline_pct:.1f}%. "
        explanation += "This indicates active construction, infrastructure expansion, and significant urban development."
    elif absolute_change > 5:
        explanation += f", with moderate growth of {absolute_change:.1f}% from {baseline_pct:.1f}%. "
        explanation += "The area is experiencing steady urban development and infrastructure expansion."
    elif absolute_change > 0:
        explanation += f", with minimal growth of {absolute_change:.1f}% from {baseline_pct:.1f}%. "
        explanation += "Urban development is occurring at a slow, controlled pace."
    elif absolute_change < 0:
        explanation += f", showing a decrease of {abs(absolute_change):.1f}% from {baseline_pct:.1f}%. "
        explanation += "This unusual pattern may indicate demolition, green space restoration, or data inconsistencies."
    else:
        explanation += " with no significant change over the analysis period. "
        explanation += "The area has maintained stable urban development levels."
    
    return score, explanation

def _calculate_environmental_impact_score(changes: Dict[str, Dict]) -> Tuple[float, str]:
    natural_classes = ['Tree cover', 'Grassland', 'Herbaceous wetland', 
                       'Mangroves', 'Permanent water bodies']
    
    total_natural_loss = 0.0
    total_natural_gain = 0.0
    changes_detail = []
    
    for land_class in natural_classes:
        if land_class in changes:
            change = changes[land_class].get('absolute_change', 0)
            if change < 0:
                total_natural_loss += abs(change)
                changes_detail.append(f"{land_class} decreased by {abs(change):.1f}%")
            elif change > 1:
                total_natural_gain += change
                changes_detail.append(f"{land_class} increased by {change:.1f}%")
    
    impact_score = 100 - (total_natural_loss * 2)
    score = round(min(max(impact_score, 0), 100), 2)
    
    if score >= 95:
        explanation = "Excellent environmental preservation. "
        if total_natural_gain > 0:
            explanation += f"Natural land cover has increased by {total_natural_gain:.1f}%, indicating positive environmental stewardship, afforestation, or ecosystem restoration efforts."
        else:
            explanation += "Natural ecosystems have remained stable with minimal disturbance, suggesting sustainable land management practices."
    elif score >= 80:
        explanation = "Good environmental condition. "
        if total_natural_loss > 0:
            explanation += f"Minor natural cover loss of {total_natural_loss:.1f}% detected, but overall environmental impact remains low. "
        if total_natural_gain > 0:
            explanation += f"Positive trends include {total_natural_gain:.1f}% gain in natural areas."
        else:
            explanation += "Environmental features are relatively well-preserved."
    elif score >= 60:
        explanation = "Moderate environmental impact. "
        explanation += f"Natural land cover has decreased by {total_natural_loss:.1f}%, indicating conversion to other uses. "
        explanation += "This level of change requires monitoring to ensure sustainable development practices."
    else:
        explanation = "Significant environmental impact detected. "
        explanation += f"Natural ecosystems have lost {total_natural_loss:.1f}% coverage, representing substantial habitat loss. "
        explanation += "This may affect biodiversity, water quality, and climate resilience. Mitigation measures are recommended."
    
    if changes_detail:
        explanation += f" Key changes: {'; '.join(changes_detail[:3])}."
    
    return score, explanation

def analyze_historical_land_coverage(lat: float, lon: float, 
                                      years_back: int = 5,
                                      buffer_km: float = 5.0) -> Dict:
    try:
        _initialize_ee()
        
        current_year = 2021
        baseline_year = current_year - min(max(years_back, 5), 10)
        
        aoi = _get_area_of_interest(lat, lon, buffer_km)
        
        baseline_image = _get_land_cover_for_year(aoi, baseline_year)
        current_image = _get_land_cover_for_year(aoi, current_year)
        
        if baseline_image is None or current_image is None:
            return {
                'error': 'Unable to retrieve land cover data for specified time period',
                'suitability_score': 50.0
            }
        
        baseline_stats = _calculate_land_cover_statistics(baseline_image, aoi)
        current_stats = _calculate_land_cover_statistics(current_image, aoi)
        
        changes = _detect_land_cover_changes(baseline_stats, current_stats)
        
        urbanization_score, urbanization_explanation = _calculate_urbanization_score(changes)
        environmental_impact_score, environmental_explanation = _calculate_environmental_impact_score(changes)
        
        if 40 <= urbanization_score <= 60:
            urban_component = 50
        else:
            urban_component = 50 - abs(50 - urbanization_score) * 0.5
        
        suitability_score = (urban_component * 0.4 + environmental_impact_score * 0.6)
        
        significant_changes = [k for k, v in changes.items() if v.get('significant', False)]
        
        summary = f"Land cover analysis spanning {baseline_year} to {current_year} ({current_year - baseline_year} years) over {round((buffer_km ** 2) * 3.14159, 2)} km²: "
        
        if significant_changes:
            num_changes = len(significant_changes)
            summary += f"{num_changes} significant land cover transitions detected, including {', '.join(significant_changes[:3])}"
            if num_changes > 3:
                summary += f" and {num_changes - 3} others"
            summary += ". "
        else:
            summary += "The landscape has remained relatively stable with minimal land cover changes. "
        
        if urbanization_score > 80:
            summary += "The area is highly urbanized with extensive built-up infrastructure. "
            summary += "Future development should focus on densification and infill rather than expansion. "
        elif urbanization_score > 60:
            summary += "Significant urban development is present and ongoing. "
            summary += "The area shows strong growth patterns suitable for additional infrastructure investment. "
        elif urbanization_score > 40:
            summary += "Moderate development activity indicates emerging growth. "
            summary += "The area has potential for planned infrastructure expansion with careful environmental consideration. "
        else:
            summary += "Low urbanization levels suggest undeveloped or rural character. "
            summary += "This area may be suitable for greenfield development projects or should be preserved for conservation. "
        
        if environmental_impact_score >= 90:
            summary += "Environmental conditions are excellent with strong ecosystem preservation."
        elif environmental_impact_score >= 75:
            summary += "Environmental quality remains good despite development pressures."
        elif environmental_impact_score >= 60:
            summary += "Moderate environmental impact detected; sustainable practices are recommended."
        else:
            summary += "Significant environmental degradation observed; mitigation and restoration efforts are needed."
        
        return {
            'baseline_year': baseline_year,
            'current_year': current_year,
            'baseline_stats': baseline_stats,
            'current_stats': current_stats,
            'changes': changes,
            'urbanization_score': urbanization_score,
            'urbanization_explanation': urbanization_explanation,
            'environmental_impact_score': environmental_impact_score,
            'environmental_explanation': environmental_explanation,
            'suitability_score': round(suitability_score, 2),
            'summary': summary,
            'analysis_area_km2': round((buffer_km ** 2) * 3.14159, 2)
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suitability_score': 50.0
        }

def get_land_coverage_suitability(lat: float, lon: float, 
                                   infrastructure_type: str = 'general') -> float:
    result = analyze_historical_land_coverage(lat, lon)
    
    if 'error' in result:
        return 50.0
    
    base_score = result.get('suitability_score', 50.0)
    
    if infrastructure_type == 'residential':
        env_score = result.get('environmental_impact_score', 50)
        adjusted_score = base_score * 0.7 + env_score * 0.3
    elif infrastructure_type == 'industrial':
        urban_score = result.get('urbanization_score', 50)
        adjusted_score = base_score * 0.8 + (urban_score * 0.4) * 0.2
    else:
        adjusted_score = base_score
    
    return round(adjusted_score, 2)

def _reverse_geocode(lat: float, lon: float) -> Dict[str, str]:
    try:
        url = f"https://nominatim.openstreetmap.org/reverse"
        params = {
            'lat': lat,
            'lon': lon,
            'format': 'json',
            'zoom': 14,
            'addressdetails': 1
        }
        headers = {
            'User-Agent': 'InfrastructureAnalysisTool/1.0'
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            address = data.get('address', {})
            
            name_parts = []
            
            if 'suburb' in address:
                name_parts.append(address['suburb'])
            elif 'neighbourhood' in address:
                name_parts.append(address['neighbourhood'])
            elif 'village' in address:
                name_parts.append(address['village'])
            elif 'hamlet' in address:
                name_parts.append(address['hamlet'])
            
            if 'city' in address:
                name_parts.append(address['city'])
            elif 'town' in address:
                name_parts.append(address['town'])
            elif 'municipality' in address:
                name_parts.append(address['municipality'])
            elif 'county' in address:
                name_parts.append(address['county'])
            
            if name_parts:
                display_name = ', '.join(name_parts)
            else:
                display_name = data.get('display_name', f"{lat:.4f}, {lon:.4f}").split(',')[0]
            
            return {
                'name': display_name,
                'city': address.get('city') or address.get('town') or address.get('municipality', ''),
                'county': address.get('county', ''),
                'state': address.get('state', ''),
                'country': address.get('country', ''),
                'full_address': data.get('display_name', '')
            }
        else:
            return {
                'name': f"Location ({lat:.4f}, {lon:.4f})",
                'city': '',
                'county': '',
                'state': '',
                'country': '',
                'full_address': ''
            }
    except Exception as e:
        print(f"Reverse geocoding error: {e}")
        return {
            'name': f"Location ({lat:.4f}, {lon:.4f})",
            'city': '',
            'county': '',
            'state': '',
            'country': '',
            'full_address': ''
        }

def _normalize_infrastructure_type(project_type: str = None, 
                                   building_type: str = None,
                                   infrastructure_type: str = None) -> str:
    input_type = (project_type or infrastructure_type or building_type or 'general').lower().strip()
    
    type_mapping = {
        'school': 'school',
        'hospital': 'hospital',
        'roads': 'roads',
        'water': 'water',
        'energy': 'energy',
        'residential': 'residential',
        'commercial': 'commercial',
        'industrial': 'industrial',
        'transport': 'transport',
        'telecommunications': 'telecommunications',
        'institutional': 'institutional',
        'mixed-use': 'mixed-use',
        
        'school/institution': 'school',
        'institution': 'institutional',
        'hospital/healthcare': 'hospital',
        'healthcare': 'hospital',
        'medical': 'hospital',
        'clinic': 'hospital',
        'roads & infrastructure': 'roads',
        'road': 'roads',
        'highway': 'roads',
        'water systems': 'water',
        'water supply': 'water',
        'water treatment': 'water',
        'energy facility': 'energy',
        'power plant': 'energy',
        'solar': 'energy',
        'wind': 'energy',
        'residential complex': 'residential',
        'housing': 'residential',
        'apartments': 'residential',
        'commercial center': 'commercial',
        'shopping': 'commercial',
        'office': 'commercial',
        'retail': 'commercial',
        'industrial park': 'industrial',
        'factory': 'industrial',
        'manufacturing': 'industrial',
        'warehouse': 'industrial',
        'transport hub': 'transport',
        'transportation': 'transport',
        'airport': 'transport',
        'port': 'transport',
        'station': 'transport',
        'mixed use': 'mixed-use',
        'mixed': 'mixed-use',
    }
    
    return type_mapping.get(input_type, 'general')

def _get_infrastructure_land_preferences(infrastructure_type: str) -> Dict[str, Dict[str, float]]:
    preferences = {
        'school': {
            'preferred': {'Grassland': 0.9, 'Bare / sparse vegetation': 0.8, 'Built-up': 0.6},
            'acceptable': {'Cropland': 0.5, 'Shrubland': 0.4},
            'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0, 'Snow and ice': -1.0}
        },
        'hospital': {
            'preferred': {'Grassland': 0.9, 'Built-up': 0.7, 'Bare / sparse vegetation': 0.8},
            'acceptable': {'Shrubland': 0.5, 'Cropland': 0.4},
            'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0, 'Tree cover': -0.6}
        },
        'residential': {
            'preferred': {'Grassland': 0.9, 'Bare / sparse vegetation': 0.85, 'Built-up': 0.8},
            'acceptable': {'Tree cover': 0.6, 'Shrubland': 0.5, 'Cropland': 0.4},
            'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0, 'Snow and ice': -1.0}
        },
        'commercial': {
            'preferred': {'Built-up': 0.95, 'Bare / sparse vegetation': 0.8, 'Grassland': 0.7},
            'acceptable': {'Cropland': 0.5, 'Shrubland': 0.4},
            'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Tree cover': -0.5, 'Mangroves': -1.0}
        },
        'industrial': {
            'preferred': {'Bare / sparse vegetation': 0.95, 'Built-up': 0.85, 'Grassland': 0.7},
            'acceptable': {'Cropland': 0.6, 'Shrubland': 0.5},
            'avoid': {'Permanent water bodies': -0.8, 'Herbaceous wetland': -0.9, 'Tree cover': -0.7, 'Mangroves': -1.0, 'Residential areas': -0.8}
        },
        'roads': {
            'preferred': {'Bare / sparse vegetation': 0.9, 'Grassland': 0.8, 'Shrubland': 0.7},
            'acceptable': {'Cropland': 0.6, 'Built-up': 0.5, 'Tree cover': 0.4},
            'avoid': {'Permanent water bodies': -0.9, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0, 'Snow and ice': -1.0}
        },
        'water': {
            'preferred': {'Permanent water bodies': 0.9, 'Herbaceous wetland': 0.8, 'Grassland': 0.7},
            'acceptable': {'Cropland': 0.6, 'Bare / sparse vegetation': 0.5},
            'avoid': {'Built-up': -0.9, 'Tree cover': -0.7, 'Mangroves': -0.8, 'Snow and ice': -1.0}
        },
        'energy': {
            'preferred': {'Bare / sparse vegetation': 0.95, 'Grassland': 0.85, 'Shrubland': 0.75},
            'acceptable': {'Cropland': 0.5, 'Built-up': 0.4},
            'avoid': {'Permanent water bodies': -0.7, 'Tree cover': -0.8, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0}
        },
        'transport': {
            'preferred': {'Bare / sparse vegetation': 0.9, 'Built-up': 0.85, 'Grassland': 0.75},
            'acceptable': {'Shrubland': 0.6, 'Cropland': 0.5},
            'avoid': {'Permanent water bodies': -0.9, 'Herbaceous wetland': -0.9, 'Tree cover': -0.6, 'Mangroves': -1.0}
        },
        'telecommunications': {
            'preferred': {'Built-up': 0.9, 'Bare / sparse vegetation': 0.85, 'Grassland': 0.8},
            'acceptable': {'Shrubland': 0.6, 'Tree cover': 0.5},
            'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0}
        },
        'institutional': {
            'preferred': {'Grassland': 0.9, 'Bare / sparse vegetation': 0.85, 'Built-up': 0.7},
            'acceptable': {'Tree cover': 0.6, 'Shrubland': 0.5},
            'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0}
        },
        'mixed-use': {
            'preferred': {'Built-up': 0.9, 'Grassland': 0.8, 'Bare / sparse vegetation': 0.75},
            'acceptable': {'Tree cover': 0.6, 'Shrubland': 0.5, 'Cropland': 0.5},
            'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0}
        }
    }
    
    default = {
        'preferred': {'Grassland': 0.8, 'Bare / sparse vegetation': 0.8, 'Built-up': 0.7},
        'acceptable': {'Shrubland': 0.5, 'Cropland': 0.5},
        'avoid': {'Permanent water bodies': -1.0, 'Herbaceous wetland': -0.9, 'Mangroves': -1.0}
    }
    
    return preferences.get(infrastructure_type.lower(), default)

def _calculate_infrastructure_suitability_score(land_stats: Dict[str, float],
                                                  infrastructure_type: str,
                                                  urbanization_score: float,
                                                  environmental_score: float) -> Tuple[float, List[str]]:
    preferences = _get_infrastructure_land_preferences(infrastructure_type)
    
    score = 50.0
    reasons = []
    
    land_cover_score = 0.0
    total_weight = 0.0
    
    for land_class, percentage in land_stats.items():
        if land_class in preferences['preferred']:
            weight = preferences['preferred'][land_class]
            contribution = (percentage / 100.0) * weight * 50
            land_cover_score += contribution
            total_weight += abs(weight)
            if percentage > 20:
                reasons.append(f"Good: {percentage:.1f}% {land_class} is favorable for {infrastructure_type}")
        
        elif land_class in preferences['acceptable']:
            weight = preferences['acceptable'][land_class]
            contribution = (percentage / 100.0) * weight * 30
            land_cover_score += contribution
            total_weight += abs(weight)
        
        elif land_class in preferences['avoid']:
            weight = preferences['avoid'][land_class]
            penalty = (percentage / 100.0) * abs(weight) * 40
            land_cover_score -= penalty
            total_weight += abs(weight)
            if percentage > 10:
                reasons.append(f"Concern: {percentage:.1f}% {land_class} may complicate {infrastructure_type} development")
    
    if total_weight > 0:
        land_cover_score = (land_cover_score / total_weight) * 60
    
    score += land_cover_score
    
    if infrastructure_type in ['school', 'hospital', 'residential', 'institutional']:
        if 30 <= urbanization_score <= 70:
            score += 15
            reasons.append("Optimal: Moderate urbanization level suitable for community infrastructure")
        elif urbanization_score < 30:
            score -= 10
            reasons.append("Challenge: Low urbanization may require extensive supporting infrastructure")
        
        if environmental_score >= 70:
            score += 15
            reasons.append("Excellent: High environmental quality benefits community health")
        elif environmental_score < 50:
            score -= 10
            reasons.append("Concern: Environmental degradation may impact quality of life")
    
    elif infrastructure_type in ['commercial', 'industrial', 'transport']:
        if urbanization_score >= 60:
            score += 20
            reasons.append("Excellent: High urbanization provides market access and labor pool")
        elif urbanization_score < 40:
            score -= 15
            reasons.append("Challenge: Low urbanization may limit economic viability")
        
        if environmental_score >= 60:
            score += 5
        elif environmental_score < 40:
            reasons.append("Note: Environmental remediation may be needed")
    
    elif infrastructure_type in ['energy', 'telecommunications']:
        if urbanization_score < 50:
            score += 15
            reasons.append("Favorable: Open land provides space for infrastructure installation")
        
        if environmental_score >= 70:
            score += 10
            reasons.append("Good: Minimal environmental impact expected")
    
    final_score = round(min(max(score, 0), 100), 2)
    
    return final_score, reasons

def recommend_infrastructure_location(lat: float, lon: float,
                                      infrastructure_type: str = None,
                                      project_type: str = None,
                                      building_type: str = None,
                                      search_radius_km: float = 5.0,
                                      num_locations: int = 5) -> Dict:
    try:
        _initialize_ee()
        
        infra_type = _normalize_infrastructure_type(project_type, building_type, infrastructure_type)
        
        print(f"Analyzing location: {lat}, {lon}")
        center_location_info = _reverse_geocode(lat, lon)
        region_name = center_location_info['name']
        print(f"Region: {region_name}")
        
        center_analysis = analyze_historical_land_coverage(lat, lon, years_back=5, buffer_km=2.0)
        
        if 'error' in center_analysis:
            return {
                'error': center_analysis['error'],
                'infrastructure_type': infra_type
            }
        
        center_infra_score, center_reasons = _calculate_infrastructure_suitability_score(
            center_analysis.get('current_stats', {}),
            infra_type,
            center_analysis.get('urbanization_score', 50),
            center_analysis.get('environmental_impact_score', 50)
        )
        
        recommendations = []
        
        if search_radius_km <= 5:
            grid_points = [-0.8, -0.4, 0, 0.4, 0.8]
        else:
            grid_points = [-1, -0.5, 0, 0.5, 1]
        
        print(f"Searching within {search_radius_km} km radius of {region_name}...")
        sample_count = 0
        
        for dy_factor in grid_points:
            for dx_factor in grid_points:
                offset_lat = (dy_factor * search_radius_km) / 111.0
                offset_lon = (dx_factor * search_radius_km) / (111.0 * np.cos(np.radians(lat)))
                
                sample_lat = lat + offset_lat
                sample_lon = lon + offset_lon
                
                distance_km = np.sqrt((dy_factor * search_radius_km)**2 + (dx_factor * search_radius_km)**2)
                
                if dx_factor == 0 and dy_factor == 0:
                    sample_analysis = center_analysis
                    sample_score = center_infra_score
                    sample_reasons = center_reasons
                else:
                    sample_analysis = analyze_historical_land_coverage(
                        sample_lat, sample_lon, 
                        years_back=5, 
                        buffer_km=1.5
                    )
                    
                    if 'error' in sample_analysis:
                        continue
                    
                    sample_score, sample_reasons = _calculate_infrastructure_suitability_score(
                        sample_analysis.get('current_stats', {}),
                        infra_type,
                        sample_analysis.get('urbanization_score', 50),
                        sample_analysis.get('environmental_impact_score', 50)
                    )
                
                sample_count += 1
                if sample_count > 1 and sample_count % 3 == 0:
                    sleep(1)
                
                location_info = _reverse_geocode(sample_lat, sample_lon)
                
                recommendations.append({
                    'latitude': round(sample_lat, 6),
                    'longitude': round(sample_lon, 6),
                    'location_name': location_info['name'],
                    'city': location_info['city'],
                    'county': location_info['county'],
                    'suitability_score': sample_score,
                    'distance_from_center_km': round(distance_km, 2),
                    'urbanization_score': sample_analysis.get('urbanization_score', 50),
                    'environmental_score': sample_analysis.get('environmental_impact_score', 50),
                    'dominant_land_cover': max(sample_analysis.get('current_stats', {'Unknown': 100}).items(), 
                                               key=lambda x: x[1])[0],
                    'reasons': sample_reasons[:3],
                    'land_cover_stats': sample_analysis.get('current_stats', {})
                })
                
                print(f"  Analyzed: {location_info['name']} (Score: {sample_score}/100)")
        
        recommendations.sort(key=lambda x: x['suitability_score'], reverse=True)
        
        top_recommendations = recommendations[:min(num_locations, len(recommendations))]
        
        requirements = _generate_infrastructure_requirements(infra_type)
        
        general_recs = _generate_general_recommendations(
            infra_type,
            top_recommendations[0] if top_recommendations else None,
            center_analysis
        )
        
        return {
            'infrastructure_type': infra_type,
            'region_name': region_name,
            'region_full_address': center_location_info['full_address'],
            'search_radius_km': search_radius_km,
            'center_location': {
                'latitude': lat,
                'longitude': lon,
                'location_name': center_location_info['name'],
                'city': center_location_info['city'],
                'county': center_location_info['county'],
                'country': center_location_info['country'],
                'suitability_score': center_infra_score,
                'urbanization_score': center_analysis.get('urbanization_score', 50),
                'environmental_score': center_analysis.get('environmental_impact_score', 50),
                'analysis': center_analysis.get('summary', ''),
                'reasons': center_reasons
            },
            'recommended_locations': top_recommendations,
            'best_location': top_recommendations[0] if top_recommendations else None,
            'infrastructure_requirements': requirements,
            'general_recommendations': general_recs,
            'total_locations_analyzed': len(recommendations)
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'infrastructure_type': infra_type
        }

def _generate_infrastructure_requirements(infrastructure_type: str) -> Dict[str, List[str]]:
    requirements_db = {
        'school': {
            'site': [
                'Minimum 2-5 hectares depending on capacity',
                'Flat to gently sloping terrain (< 5% grade)',
                'Well-drained soil, avoid wetlands',
                'Distance from industrial/noisy areas'
            ],
            'environmental': [
                'Good air quality away from pollution sources',
                'Adequate natural light and ventilation',
                'Green space for playgrounds and sports',
                'Safe from flood and landslide zones'
            ],
            'access': [
                'Proximity to residential areas (walkable distance)',
                'Access to public transportation',
                'Safe pedestrian pathways',
                'Emergency vehicle access'
            ]
        },
        'hospital': {
            'site': [
                'Minimum 5-10 hectares for full-service facility',
                'Flat terrain preferred for construction efficiency',
                'Stable foundation, avoid problematic soils',
                'Space for future expansion'
            ],
            'environmental': [
                'Clean environment, away from pollution',
                'Low noise levels for patient comfort',
                'Distance from flood-prone areas',
                'Adequate water supply and waste disposal'
            ],
            'access': [
                'Central location accessible from multiple directions',
                'Major road access for emergency services',
                'Public transport connectivity',
                'Helicopter landing capability (optional)'
            ]
        },
        'residential': {
            'site': [
                'Variable size based on housing density',
                'Terrain suitable for construction',
                'Good drainage and soil stability',
                'Orientation for natural light'
            ],
            'environmental': [
                'Safe from natural hazards',
                'Access to green spaces',
                'Low pollution and noise levels',
                'Climate-appropriate design considerations'
            ],
            'access': [
                'Proximity to schools, healthcare, shopping',
                'Public transportation access',
                'Road network connectivity',
                'Utility infrastructure availability'
            ]
        },
        'commercial': {
            'site': [
                'High-visibility locations preferred',
                'Size appropriate for market demand',
                'Flat terrain for parking and access',
                'Stable ground for multi-story structures'
            ],
            'environmental': [
                'Compliance with zoning regulations',
                'Waste management facilities',
                'Energy efficiency considerations',
                'Stormwater management'
            ],
            'access': [
                'High traffic areas for customer access',
                'Ample parking and loading facilities',
                'Public transit connectivity',
                'Major road and highway access'
            ]
        },
        'industrial': {
            'site': [
                'Large land area (10+ hectares typical)',
                'Flat terrain for efficient operations',
                'Heavy load-bearing capacity',
                'Buffer zones from residential areas'
            ],
            'environmental': [
                'Compliance with environmental regulations',
                'Pollution control infrastructure',
                'Waste treatment and disposal systems',
                'Distance from sensitive ecosystems'
            ],
            'access': [
                'Rail and highway connectivity',
                'Heavy vehicle access routes',
                'Proximity to suppliers and markets',
                'Utility infrastructure (power, water)'
            ]
        },
        'roads': {
            'site': [
                'Topography suitable for road alignment',
                'Stable soil and geology',
                'Minimal environmental disruption',
                'Right-of-way availability'
            ],
            'environmental': [
                'Avoid sensitive habitats and wetlands',
                'Erosion and sediment control',
                'Drainage and flood management',
                'Wildlife crossing considerations'
            ],
            'access': [
                'Connects major destinations efficiently',
                'Integration with existing road network',
                'Emergency service access',
                'Future expansion possibilities'
            ]
        },
        'water': {
            'site': [
                'Proximity to water sources (rivers, lakes, aquifers)',
                'Elevation suitable for gravity distribution',
                'Storage and treatment facility space',
                'Flood protection measures'
            ],
            'environmental': [
                'Watershed protection requirements',
                'Water quality maintenance',
                'Ecosystem impact mitigation',
                'Climate resilience planning'
            ],
            'access': [
                'Distribution network feasibility',
                'Maintenance access roads',
                'Power supply for pumping',
                'Security and monitoring systems'
            ]
        },
        'energy': {
            'site': [
                'Type-specific: solar needs sun exposure, wind needs wind resource',
                'Large land area for utility-scale facilities',
                'Transmission line proximity',
                'Stable ground for equipment'
            ],
            'environmental': [
                'Environmental impact assessment',
                'Wildlife and habitat considerations',
                'Visual impact mitigation',
                'Decommissioning plans'
            ],
            'access': [
                'Grid connection feasibility',
                'Construction and maintenance access',
                'Security perimeter',
                'Remote monitoring capability'
            ]
        },
        'transport': {
            'site': [
                'Strategic location for connectivity',
                'Large area for terminals and facilities',
                'Flat terrain for infrastructure',
                'Multi-modal integration space'
            ],
            'environmental': [
                'Noise and air quality management',
                'Stormwater and waste management',
                'Green infrastructure integration',
                'Emissions reduction strategies'
            ],
            'access': [
                'Excellent road and highway connections',
                'Public transport integration',
                'Pedestrian and cyclist access',
                'Future expansion capacity'
            ]
        },
        'telecommunications': {
            'site': [
                'Elevated positions for signal coverage',
                'Small footprint for towers/equipment',
                'Structural stability',
                'Co-location opportunities'
            ],
            'environmental': [
                'Visual impact considerations',
                'Electromagnetic field safety',
                'Wildlife protection (birds)',
                'Energy efficiency measures'
            ],
            'access': [
                'Power supply reliability',
                'Fiber optic connectivity',
                'Maintenance access',
                'Security measures'
            ]
        },
        'institutional': {
            'site': [
                'Context-appropriate size (2-10 hectares)',
                'Flat to gently sloping terrain',
                'Architectural significance potential',
                'Expansion capability'
            ],
            'environmental': [
                'Pleasant surroundings for users',
                'Green space integration',
                'Climate-appropriate design',
                'Sustainable operations'
            ],
            'access': [
                'Central or prominent location',
                'Public transportation access',
                'Parking for staff and visitors',
                'Universal accessibility'
            ]
        },
        'mixed-use': {
            'site': [
                'Flexible zoning for multiple uses',
                'Medium to large area (5-20 hectares)',
                'Varied terrain accommodation',
                'Phased development potential'
            ],
            'environmental': [
                'Integrated sustainability design',
                'Green infrastructure networks',
                'Mixed ecology support',
                'Climate adaptation features'
            ],
            'access': [
                'Multi-modal transportation hub',
                'Pedestrian-priority design',
                'Diverse accessibility needs',
                'Complete streets approach'
            ]
        }
    }
    
    default = {
        'site': [
            'Appropriate land area for intended use',
            'Suitable terrain and soil conditions',
            'Safe from natural hazards',
            'Expansion potential'
        ],
        'environmental': [
            'Environmental impact compliance',
            'Sustainable design considerations',
            'Natural resource conservation',
            'Climate resilience'
        ],
        'access': [
            'Transportation connectivity',
            'Utility infrastructure access',
            'Emergency services access',
            'Future development compatibility'
        ]
    }
    
    return requirements_db.get(infrastructure_type, default)

def _generate_general_recommendations(infrastructure_type: str,
                                      best_location: Dict,
                                      center_analysis: Dict) -> List[str]:
    recommendations = []
    
    if not best_location:
        recommendations.append("⚠️ Unable to identify suitable locations. Consider expanding search radius or reassessing project requirements.")
        return recommendations
    
    if best_location['suitability_score'] >= 80:
        recommendations.append(f"✅ Excellent location identified at ({best_location['latitude']}, {best_location['longitude']}) with {best_location['suitability_score']}/100 suitability score.")
    elif best_location['suitability_score'] >= 60:
        recommendations.append(f"✓ Good location identified at ({best_location['latitude']}, {best_location['longitude']}) with {best_location['suitability_score']}/100 suitability score. Minor site improvements may be needed.")
    else:
        recommendations.append(f"⚠️ Best available location has moderate suitability ({best_location['suitability_score']}/100). Significant site development may be required.")
    
    urban_score = best_location.get('urbanization_score', 50)
    if infrastructure_type in ['residential', 'school', 'hospital']:
        if urban_score < 30:
            recommendations.append("📍 Low urbanization area - Budget for supporting infrastructure (roads, utilities, services).")
        elif urban_score > 70:
            recommendations.append("🏙️ Highly urbanized area - Consider infill development and community integration strategies.")
    
    env_score = best_location.get('environmental_score', 50)
    if env_score < 60:
        recommendations.append("🌱 Environmental remediation recommended - Conduct detailed environmental impact assessment and develop mitigation plans.")
    elif env_score >= 80:
        recommendations.append("🌿 Excellent environmental conditions - Incorporate green building practices to maintain ecological balance.")
    
    dominant_cover = best_location.get('dominant_land_cover', 'Unknown')
    if dominant_cover == 'Cropland':
        recommendations.append("🌾 Agricultural land present - Ensure proper land acquisition processes and consider agricultural land preservation alternatives.")
    elif dominant_cover == 'Tree cover':
        recommendations.append("🌳 Forested area - Minimize tree removal and implement reforestation plans where clearing is necessary.")
    elif dominant_cover == 'Built-up':
        recommendations.append("🏗️ Existing development - Assess existing infrastructure integration, potential for renovation vs new construction.")
    elif dominant_cover == 'Bare / sparse vegetation':
        recommendations.append("🏜️ Open land - Ideal for greenfield development but verify soil quality and implement erosion control.")
    
    if infrastructure_type in ['school', 'hospital', 'institutional']:
        recommendations.append("👥 Community infrastructure - Engage local stakeholders early and ensure accessibility for all community members.")
        recommendations.append("🚌 Transportation access - Verify public transportation routes and safe pedestrian access.")
    elif infrastructure_type in ['commercial', 'industrial']:
        recommendations.append("💼 Economic infrastructure - Conduct market analysis and assess labor force availability.")
        recommendations.append("🚛 Logistics planning - Ensure adequate loading/unloading facilities and supply chain access.")
    elif infrastructure_type == 'energy':
        recommendations.append("⚡ Resource assessment - Conduct detailed renewable resource studies (solar irradiance, wind speeds) if applicable.")
        recommendations.append("🔌 Grid connection - Early coordination with utility providers for transmission infrastructure.")
    elif infrastructure_type == 'water':
        recommendations.append("💧 Water rights - Secure necessary water extraction permits and assess source sustainability.")
        recommendations.append("🔬 Water quality - Perform comprehensive water quality testing before facility design.")
    
    recommendations.append("📋 Regulatory compliance - Obtain all necessary permits, conduct required studies (EIA, geotechnical, hydrological).")
    recommendations.append("⏱️ Phased development - Consider staged implementation to manage risk and adapt to market conditions.")
    recommendations.append("🔄 Future adaptability - Design with flexibility for changing needs and climate adaptation.")
    
    distance = best_location.get('distance_from_center_km', 0)
    if distance > 5:
        recommendations.append(f"📏 Recommended location is {distance} km from search center - Assess accessibility and transportation implications.")
    
    return recommendations

if __name__ == "__main__":
    test_lat = -0.3031
    test_lon = 36.0800
    
    print("Testing Historical Land Coverage Analysis for Nakuru, Kenya...")
    print("\n" + "="*100)
    print("PART 1: HISTORICAL LAND COVERAGE ANALYSIS")
    print("="*100)
    
    result = analyze_historical_land_coverage(test_lat, test_lon, years_back=5)
    
    if 'error' in result:
        print(f"Error: {result['error']}")
    else:
        print(f"\nAnalysis Period: {result['baseline_year']} - {result['current_year']}")
        print(f"Analysis Area: {result['analysis_area_km2']} km²")
        
        print(f"\n{'─'*100}")
        print(f"URBANIZATION ASSESSMENT")
        print(f"{'─'*100}")
        print(f"Score: {result['urbanization_score']}/100")
        print(f"\n{result['urbanization_explanation']}")
        
        print(f"\n{'─'*100}")
        print(f"ENVIRONMENTAL IMPACT ASSESSMENT")
        print(f"{'─'*100}")
        print(f"Score: {result['environmental_impact_score']}/100")
        print(f"\n{result['environmental_explanation']}")
        
        print(f"\n{'─'*100}")
        print(f"OVERALL SUITABILITY FOR INFRASTRUCTURE DEVELOPMENT")
        print(f"{'─'*100}")
        print(f"Score: {result['suitability_score']}/100")
        print(f"\n{result['summary']}")
        
        print(f"\n{'─'*100}")
        print(f"DETAILED LAND COVER CHANGES")
        print(f"{'─'*100}")
        significant_found = False
        for land_class, change_data in result['changes'].items():
            if change_data.get('significant'):
                significant_found = True
                print(f"\n  • {land_class}: {change_data['absolute_change']:+.2f}% "
                      f"({change_data['baseline_percentage']:.1f}% → "
                      f"{change_data['current_percentage']:.1f}%)")
        
        if not significant_found:
            print("\n  No significant changes detected (threshold: ±5% or ±50% relative change)")
    
    print("\n\n" + "="*100)
    print("PART 2: INFRASTRUCTURE LOCATION RECOMMENDATION")
    print("="*100)
    
    test_project_type = 'school'
    test_building_type = 'institutional'
    
    print(f"\nSimulating user selection:")
    print(f"  Project Type: {test_project_type}")
    print(f"  Building Type: {test_building_type}")
    print(f"  Location: Nakuru, Kenya")
    
    recommendation = recommend_infrastructure_location(
        test_lat, test_lon,
        project_type=test_project_type,
        building_type=test_building_type,
        search_radius_km=5.0,
        num_locations=5
    )
    
    if 'error' in recommendation:
        print(f"Error: {recommendation['error']}")
    else:
        print(f"\n{'═'*100}")
        print(f"ANALYSIS REGION: {recommendation['region_name'].upper()}")
        print(f"{'═'*100}")
        print(f"Infrastructure Type: {recommendation['infrastructure_type'].upper()}")
        print(f"Search Radius: {recommendation['search_radius_km']} km (staying within region)")
        print(f"Total Locations Analyzed: {recommendation['total_locations_analyzed']}")
        
        print(f"\n{'─'*100}")
        print(f"CENTER LOCATION ANALYSIS: {recommendation['region_name']}")
        print(f"{'─'*100}")
        center = recommendation['center_location']
        print(f"Location Name: {center['location_name']}")
        if center['city']:
            print(f"City: {center['city']}")
        if center['county']:
            print(f"County: {center['county']}")
        print(f"Coordinates: ({center['latitude']}, {center['longitude']})")
        print(f"\nSuitability Scores:")
        print(f"  Overall Suitability: {center['suitability_score']}/100")
        print(f"  Urbanization Level: {center['urbanization_score']}/100")
        print(f"  Environmental Quality: {center['environmental_score']}/100")
        print(f"\nKey Factors:")
        for reason in center['reasons'][:5]:
            print(f"  • {reason}")
        
        print(f"\n{'─'*100}")
        print(f"TOP RECOMMENDED LOCATIONS WITHIN {recommendation['region_name'].upper()}")
        print(f"{'─'*100}")
        for i, loc in enumerate(recommendation['recommended_locations'][:5], 1):
            print(f"\n
            print(f"   📊 Suitability Score: {loc['suitability_score']}/100")
            print(f"   📍 Coordinates: ({loc['latitude']}, {loc['longitude']})")
            print(f"   📏 Distance from center: {loc['distance_from_center_km']} km")
            if loc['city']:
                print(f"   🏙️  City: {loc['city']}")
            print(f"   🌍 Dominant land cover: {loc['dominant_land_cover']}")
            print(f"   📈 Urbanization: {loc['urbanization_score']}/100 | Environmental: {loc['environmental_score']}/100")
            if loc['reasons']:
                print(f"   ✨ Key factors:")
                for reason in loc['reasons']:
                    print(f"      • {reason}")
        
        print(f"\n{'─'*100}")
        print(f"INFRASTRUCTURE REQUIREMENTS FOR {test_infrastructure.upper()}")
        print(f"{'─'*100}")
        reqs = recommendation['infrastructure_requirements']
        print("\n📍 SITE REQUIREMENTS:")
        for req in reqs['site']:
            print(f"  • {req}")
        print("\n🌍 ENVIRONMENTAL REQUIREMENTS:")
        for req in reqs['environmental']:
            print(f"  • {req}")
        print("\n🚗 ACCESS REQUIREMENTS:")
        for req in reqs['access']:
            print(f"  • {req}")
        
        print(f"\n{'─'*100}")
        print(f"GENERAL RECOMMENDATIONS")
        print(f"{'─'*100}")
        for rec in recommendation['general_recommendations']:
            print(f"\n{rec}")
        
        print(f"\n{'='*100}")
        print(f"🎯 BEST LOCATION RECOMMENDATION")
        print(f"{'='*100}")
        best = recommendation['best_location']
        if best:
            print(f"\n📍 Location: {best['location_name']}")
            if best['city']:
                print(f"   City: {best['city']}")
            if best['county']:
                print(f"   County: {best['county']}")
            print(f"   Coordinates: ({best['latitude']}, {best['longitude']})")
            print(f"\n📊 Scores:")
            print(f"   Suitability: {best['suitability_score']}/100")
            print(f"   Urbanization: {best['urbanization_score']}/100")
            print(f"   Environmental: {best['environmental_score']}/100")
            print(f"\n📏 Location Details:")
            print(f"   Distance from {recommendation['region_name']}: {best['distance_from_center_km']} km")
            print(f"   Dominant land cover: {best['dominant_land_cover']}")
            print(f"\n✨ This location in {recommendation['region_name']} offers the best balance of land")
            print(f"   suitability, urbanization level, and environmental quality for")
            print(f"   {recommendation['infrastructure_type']} infrastructure development.")
        
        print(f"\n{'='*100}")
