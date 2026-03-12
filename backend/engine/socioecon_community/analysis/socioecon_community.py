from typing import Dict, List, Tuple
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from socioecon_community.population_density import analyze_population_density
from socioecon_community.economic_activity import analyze_economic_activity
from socioecon_community.agricultural_market import analyze_agricultural_market
from socioecon_community.labormarket_skills import analyze_labor_market
from socioecon_community.security_safety import analyze_security_safety
from socioecon_community.tourism_infrastructure import analyze_tourism_infrastructure
from socioecon_community.urban_sprawl import analyze_urban_sprawl

MODULE_WEIGHTS = {
    'population_density': 20.0,
    'economic_activity': 20.0,
    'agricultural_market': 15.0,
    'labor_market': 15.0,
    'security_safety': 15.0,
    'tourism_infrastructure': 10.0,
    'urban_sprawl': 5.0
}

def run_comprehensive_socioecon_assessment(lat: float, lon: float, buffer_km: float = 10.0) -> Dict:
    print(f"\n{'='*80}")
    print(f"COMPREHENSIVE SOCIOECONOMIC & COMMUNITY ASSESSMENT")
    print(f"Location: ({lat}, {lon}) | Buffer: {buffer_km}km")
    print(f"{'='*80}\n")
    
    results = {}
    
    print("[1/7] Analyzing population density...")
    results['population_density'] = analyze_population_density(lat, lon, buffer_km)
    
    print("[2/7] Analyzing economic activity...")
    results['economic_activity'] = analyze_economic_activity(lat, lon, buffer_km)
    
    print("[3/7] Analyzing agricultural market access...")
    results['agricultural_market'] = analyze_agricultural_market(lat, lon, buffer_km)
    
    print("[4/7] Analyzing labor market and skills...")
    results['labor_market'] = analyze_labor_market(lat, lon, buffer_km)
    
    print("[5/7] Analyzing security and safety...")
    results['security_safety'] = analyze_security_safety(lat, lon, buffer_km)
    
    print("[6/7] Analyzing tourism infrastructure...")
    results['tourism_infrastructure'] = analyze_tourism_infrastructure(lat, lon, buffer_km)
    
    print("[7/7] Analyzing urban sprawl patterns...")
    results['urban_sprawl'] = analyze_urban_sprawl(lat, lon, buffer_km)
    
    total_score = 0.0
    total_weight = 0.0
    
    for module_name, weight in MODULE_WEIGHTS.items():
        module_result = results.get(module_name, {})
        module_score = module_result.get('suitability_score', 0.0)
        total_score += module_score * (weight / 100.0)
        total_weight += weight
    
    overall_score = (total_score / total_weight) * 100 if total_weight > 0 else 0.0
    
    results['overall_socioeconomic_score'] = round(overall_score, 2)
    results['location'] = {'latitude': lat, 'longitude': lon}
    results['buffer_km'] = buffer_km
    
    print(f"\n{'='*80}")
    print(f"OVERALL SOCIOECONOMIC SUITABILITY SCORE: {overall_score:.2f}/100")
    print(f"{'='*80}\n")
    
    return results

def find_best_locations_in_region(
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    grid_points: int = 5,
    buffer_km: float = 10.0
) -> List[Tuple[float, float, float]]:
    print(f"\n{'='*80}")
    print(f"REGIONAL SOCIOECONOMIC ANALYSIS")
    print(f"Region: ({min_lat}, {min_lon}) to ({max_lat}, {max_lon})")
    print(f"Grid Points: {grid_points}x{grid_points} = {grid_points**2} locations")
    print(f"{'='*80}\n")
    
    lat_step = (max_lat - min_lat) / (grid_points - 1)
    lon_step = (max_lon - min_lon) / (grid_points - 1)
    
    location_scores = []
    total_points = grid_points * grid_points
    current_point = 0
    
    for i in range(grid_points):
        lat = min_lat + (i * lat_step)
        for j in range(grid_points):
            lon = min_lon + (j * lon_step)
            current_point += 1
            
            print(f"Analyzing location {current_point}/{total_points}: ({lat:.4f}, {lon:.4f})")
            
            result = run_comprehensive_socioecon_assessment(lat, lon, buffer_km)
            score = result.get('overall_socioeconomic_score', 0.0)
            location_scores.append((lat, lon, score))
    
    location_scores.sort(key=lambda x: x[2], reverse=True)
    
    print(f"\n{'='*80}")
    print(f"TOP 5 LOCATIONS BY SOCIOECONOMIC SCORE:")
    print(f"{'='*80}")
    for idx, (lat, lon, score) in enumerate(location_scores[:5], 1):
        print(f"{idx}. ({lat:.4f}, {lon:.4f}) - Score: {score:.2f}/100")
    print(f"{'='*80}\n")
    
    return location_scores

def print_comprehensive_report(results: Dict) -> None:
    print(f"\n{'='*80}")
    print(f"COMPREHENSIVE SOCIOECONOMIC & COMMUNITY REPORT")
    print(f"{'='*80}\n")
    
    location = results.get('location', {})
    print(f"Location: ({location.get('latitude')}, {location.get('longitude')})")
    print(f"Buffer: {results.get('buffer_km')}km")
    print(f"Overall Score: {results.get('overall_socioeconomic_score')}/100\n")
    
    print(f"{'-'*80}")
    print("MODULE SCORES:")
    print(f"{'-'*80}")
    
    for module_name, weight in MODULE_WEIGHTS.items():
        module_result = results.get(module_name, {})
        score = module_result.get('suitability_score', 'N/A')
        assessment = module_result.get('assessment', 'No assessment available')
        print(f"\n{module_name.upper().replace('_', ' ')} (Weight: {weight}%)")
        print(f"  Score: {score}/100")
        print(f"  {assessment}")
    
    print(f"\n{'='*80}")
    print("DETAILED FINDINGS:")
    print(f"{'='*80}\n")
    
    pop = results.get('population_density', {})
    print(f"POPULATION DENSITY:")
    print(f"  Density: {pop.get('population_density', 'N/A')} people/km²")
    print(f"  Classification: {pop.get('density_class', 'N/A')}\n")
    
    econ = results.get('economic_activity', {})
    print(f"ECONOMIC ACTIVITY:")
    print(f"  Nighttime Radiance: {econ.get('mean_radiance', 'N/A')} nW/cm²/sr")
    print(f"  Activity Level: {econ.get('economic_level', 'N/A')}\n")
    
    agri = results.get('agricultural_market', {})
    print(f"AGRICULTURAL MARKET:")
    print(f"  Cropland Coverage: {agri.get('cropland_percentage', 'N/A')}%")
    print(f"  Markets Nearby: {agri.get('markets_nearby', 'N/A')}")
    print(f"  Nearest Market: {agri.get('nearest_market_km', 'N/A')}km\n")
    
    labor = results.get('labor_market', {})
    print(f"LABOR MARKET:")
    print(f"  Education Facilities: {labor.get('total_education_facilities', 'N/A')}")
    print(f"  Universities: {labor.get('universities', 'N/A')}")
    print(f"  Skill Level: {labor.get('skill_level', 'N/A')}\n")
    
    security = results.get('security_safety', {})
    print(f"SECURITY & SAFETY:")
    print(f"  Police Stations: {security.get('police_stations_count', 'N/A')}")
    print(f"  Fire Stations: {security.get('fire_stations_count', 'N/A')}")
    print(f"  Nearest Police: {security.get('nearest_police_km', 'N/A')}km")
    print(f"  Safety Level: {security.get('safety_level', 'N/A')}\n")
    
    tourism = results.get('tourism_infrastructure', {})
    print(f"TOURISM INFRASTRUCTURE:")
    print(f"  Hotels: {tourism.get('hotels', 'N/A')}")
    print(f"  Attractions: {tourism.get('attractions', 'N/A')}")
    print(f"  Museums: {tourism.get('museums', 'N/A')}")
    print(f"  Tourism Level: {tourism.get('tourism_level', 'N/A')}\n")
    
    sprawl = results.get('urban_sprawl', {})
    print(f"URBAN SPRAWL:")
    print(f"  Built-up Area: {sprawl.get('current_built_percentage', 'N/A')}%")
    print(f"  Expansion Rate: {sprawl.get('expansion_rate_percentage', 'N/A')}%")
    print(f"  Sprawl Level: {sprawl.get('sprawl_level', 'N/A')}\n")
    
    print(f"{'='*80}\n")

if __name__ == "__main__":
    test_lat, test_lon = -0.3031, 36.0800
    results = run_comprehensive_socioecon_assessment(test_lat, test_lon, buffer_km=10.0)
    print_comprehensive_report(results)
    
