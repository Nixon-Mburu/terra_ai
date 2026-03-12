import sys
import os
import numpy as np
from typing import Dict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from airquality_pollution import analyze_air_quality
from climatechange_vulnerability import analyze_climate_vulnerability
from cultural_historicalsite import analyze_cultural_sites
from diseasevector import analyze_disease_vector_risk
from environmental_impact import analyze_environmental_impact
from forest_cover import analyze_forest_cover
from invasivespecies_monitoring import analyze_invasive_species_risk

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

def _reverse_geocode(lat: float, lon: float) -> Dict[str, str]:
    if not HAS_REQUESTS:
        return {'display_name': f"({lat:.4f}, {lon:.4f})", 'city': '', 'county': ''}
    
    try:
        url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
        headers = {'User-Agent': 'RealityComposer/1.0'}
        response = requests.get(url, headers=headers, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            return {
                'display_name': data.get('display_name', f"({lat:.4f}, {lon:.4f})"),
                'city': data.get('address', {}).get('city', ''),
                'county': data.get('address', {}).get('county', '')
            }
    except Exception:
        pass
    
    return {'display_name': f"({lat:.4f}, {lon:.4f})", 'city': '', 'county': ''}

def find_best_locations_in_region(
    center_lat: float,
    center_lon: float,
    project_type: str = 'general',
    building_type: str = 'general',
    search_radius_km: float = 30.0,
    buffer_km: float = 5.0,
    top_n: int = 1,
    grid_size: int = 3
) -> Dict:
    print("\n" + "="*100)
    print("🔍 SCANNING REGION FOR BEST ENVIRONMENTAL RISK LOCATIONS")
    print("="*100)
    
    region_info = _reverse_geocode(center_lat, center_lon)
    region_name = region_info.get('city') or region_info.get('county') or f"({center_lat:.4f}, {center_lon:.4f})"
    
    print(f"📍 Region: {region_name}")
    print(f"🎯 Center: ({center_lat}, {center_lon})")
    print(f"🏢 Project Type: {project_type}")
    print(f"📏 Search Radius: {search_radius_km} km")
    print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*100)
    
    lat_offset = search_radius_km / 111.0
    lon_offset = search_radius_km / (111.0 * np.cos(np.radians(center_lat)))
    
    lat_points = np.linspace(center_lat - lat_offset, center_lat + lat_offset, grid_size)
    lon_points = np.linspace(center_lon - lon_offset, center_lon + lon_offset, grid_size)
    
    indices = [
        (0, grid_size//2),
        (grid_size//2, grid_size//2),
        (grid_size-1, grid_size//2)
    ]
    
    all_results = []
    total_points = len(indices)
    
    print(f"\n⏳ Analyzing {total_points} locations...\n")
    
    for point_num, (i, j) in enumerate(indices, 1):
        test_lat = lat_points[i]
        test_lon = lon_points[j]
        
        dist_km = np.sqrt(
            ((test_lat - center_lat) * 111.0)**2 + 
            ((test_lon - center_lon) * 111.0 * np.cos(np.radians(center_lat)))**2
        )
        
        print(f"[{point_num}/{total_points}] ({test_lat:.4f}, {test_lon:.4f}) - {dist_km:.1f}km from center...", end=" ")
        
        try:
            result = run_comprehensive_environmental_assessment(
                test_lat, test_lon,
                project_type=project_type,
                building_type=building_type,
                buffer_km=buffer_km,
                silent=True
            )
            
            score = result.get('overall_suitability_score', 0)
            print(f"Score: {score:.1f}/100 ✓")
            
            result['distance_from_center_km'] = round(dist_km, 2)
            all_results.append(result)
                
        except Exception as e:
            print(f"✗ Error: {str(e)}")
    
    all_results.sort(key=lambda x: x.get('overall_suitability_score', 0), reverse=True)
    top_locations = all_results[:top_n]
    
    print(f"\n{'='*100}")
    print(f"✅ ANALYSIS COMPLETE - Found {len(all_results)} valid locations")
    print("="*100)
    
    return {
        'region': {
            'name': region_name,
            'center_lat': center_lat,
            'center_lon': center_lon
        },
        'project_info': {
            'project_type': project_type,
            'building_type': building_type
        },
        'search_parameters': {
            'search_radius_km': search_radius_km,
            'analysis_buffer_km': buffer_km,
            'grid_size': grid_size,
            'total_analyzed': len(all_results)
        },
        'top_locations': top_locations,
        'all_results': all_results,
        'timestamp': datetime.now().isoformat()
    }

def run_comprehensive_environmental_assessment(
    lat: float,
    lon: float,
    project_type: str = 'general',
    building_type: str = 'general',
    buffer_km: float = 5.0,
    silent: bool = False
) -> Dict:
    if not silent:
        print("\n" + "="*100)
        print("🌍 COMPREHENSIVE ENVIRONMENTAL RISK ASSESSMENT")
        print("="*100)
        print(f"📍 Location: ({lat}, {lon})")
        print(f"🏢 Project Type: {project_type}")
        print(f"📏 Analysis Radius: {buffer_km} km")
        print(f"⏰ Analysis Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*100)
    
    results = {
        'location': {'latitude': lat, 'longitude': lon},
        'project_info': {'project_type': project_type, 'building_type': building_type},
        'analysis_timestamp': datetime.now().isoformat(),
        'assessments': {}
    }
    
    weights = {
        'air_quality': 0.15,
        'climate_vulnerability': 0.20,
        'cultural_sites': 0.10,
        'disease_vector': 0.15,
        'environmental_impact': 0.15,
        'forest_cover': 0.15,
        'invasive_species': 0.10
    }
    
    total_weight = 0.0
    weighted_score = 0.0
    
    if not silent:
        print("\n🔍 Running Environmental Assessments...\n")
    
    if not silent:
        print("[1/7] Analyzing air quality...")
    try:
        air_result = analyze_air_quality(lat, lon, buffer_km)
        results['assessments']['air_quality'] = air_result
        if 'suitability_score' in air_result:
            weighted_score += air_result['suitability_score'] * weights['air_quality']
            total_weight += weights['air_quality']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['air_quality'] = {'error': str(e)}
    
    if not silent:
        print("[2/7] Analyzing climate vulnerability...")
    try:
        climate_result = analyze_climate_vulnerability(lat, lon, buffer_km)
        results['assessments']['climate_vulnerability'] = climate_result
        if 'suitability_score' in climate_result:
            weighted_score += climate_result['suitability_score'] * weights['climate_vulnerability']
            total_weight += weights['climate_vulnerability']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['climate_vulnerability'] = {'error': str(e)}
    
    if not silent:
        print("[3/7] Analyzing cultural and historical sites...")
    try:
        cultural_result = analyze_cultural_sites(lat, lon, 10.0)
        results['assessments']['cultural_sites'] = cultural_result
        if 'suitability_score' in cultural_result:
            weighted_score += cultural_result['suitability_score'] * weights['cultural_sites']
            total_weight += weights['cultural_sites']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['cultural_sites'] = {'error': str(e)}
    
    if not silent:
        print("[4/7] Analyzing disease vector risk...")
    try:
        disease_result = analyze_disease_vector_risk(lat, lon, buffer_km)
        results['assessments']['disease_vector'] = disease_result
        if 'suitability_score' in disease_result:
            weighted_score += disease_result['suitability_score'] * weights['disease_vector']
            total_weight += weights['disease_vector']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['disease_vector'] = {'error': str(e)}
    
    if not silent:
        print("[5/7] Analyzing environmental impact...")
    try:
        env_result = analyze_environmental_impact(lat, lon, buffer_km)
        results['assessments']['environmental_impact'] = env_result
        if 'suitability_score' in env_result:
            weighted_score += env_result['suitability_score'] * weights['environmental_impact']
            total_weight += weights['environmental_impact']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['environmental_impact'] = {'error': str(e)}
    
    if not silent:
        print("[6/7] Analyzing forest cover...")
    try:
        forest_result = analyze_forest_cover(lat, lon, buffer_km)
        results['assessments']['forest_cover'] = forest_result
        if 'suitability_score' in forest_result:
            weighted_score += forest_result['suitability_score'] * weights['forest_cover']
            total_weight += weights['forest_cover']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['forest_cover'] = {'error': str(e)}
    
    if not silent:
        print("[7/7] Analyzing invasive species risk...")
    try:
        invasive_result = analyze_invasive_species_risk(lat, lon, buffer_km)
        results['assessments']['invasive_species'] = invasive_result
        if 'suitability_score' in invasive_result:
            weighted_score += invasive_result['suitability_score'] * weights['invasive_species']
            total_weight += weights['invasive_species']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['invasive_species'] = {'error': str(e)}
    
    if total_weight > 0:
        overall_score = weighted_score / total_weight
    else:
        overall_score = 65.0
    
    results['overall_suitability_score'] = round(overall_score, 2)
    results['overall_suitability_percentage'] = f"{round(overall_score * 0.2, 2)}%"
    
    if overall_score >= 80:
        overall_assessment = "EXCELLENT environmental conditions. Minimal environmental risks."
        recommendation = "Highly recommended - Low environmental impact expected."
    elif overall_score >= 65:
        overall_assessment = "GOOD environmental conditions. Manageable environmental considerations."
        recommendation = "Recommended - Standard environmental management sufficient."
    elif overall_score >= 50:
        overall_assessment = "MODERATE environmental risks. Some mitigation measures required."
        recommendation = "Acceptable - Enhanced environmental monitoring recommended."
    else:
        overall_assessment = "SIGNIFICANT environmental risks identified."
        recommendation = "Caution advised - Comprehensive environmental mitigation required."
    
    results['overall_assessment'] = overall_assessment
    results['recommendation'] = recommendation
    
    return results

def print_comprehensive_report(results: Dict):
    print("\n\n" + "="*100)
    print("📊 COMPREHENSIVE ENVIRONMENTAL RISK ASSESSMENT REPORT")
    print("="*100)
    
    print(f"\n📍 LOCATION INFORMATION")
    print(f"  Coordinates: ({results['location']['latitude']}, {results['location']['longitude']})")
    print(f"  Project Type: {results['project_info']['project_type']}")
    
    print(f"\n🎯 OVERALL SUITABILITY SCORE: {results['overall_suitability_score']}/100")
    print(f"📈 CONTRIBUTES {results['overall_suitability_percentage']} TO TOTAL PROJECT FEASIBILITY")
    print(f"✨ ASSESSMENT: {results['overall_assessment']}")
    print(f"💡 RECOMMENDATION: {results['recommendation']}")
    
    print(f"\n📋 DETAILED ASSESSMENT BREAKDOWN:")
    print("-"*100)
    
    assessments = results.get('assessments', {})
    
    for i, (key, value) in enumerate(assessments.items(), 1):
        module_name = key.replace('_', ' ').title()
        print(f"\n[{i}/7] {module_name}")
        
        if 'error' in value:
            print(f"  ❌ Error: {value['error']}")
        else:
            score = value.get('suitability_score', 'N/A')
            assessment = value.get('assessment', 'No assessment available')
            print(f"  Score: {score}/100")
            print(f"  Assessment: {assessment}")
            
            for k, v in value.items():
                if k not in ['suitability_score', 'assessment', 'nearest_sites', 'error']:
                    if isinstance(v, dict):
                        print(f"  {k.replace('_', ' ').title()}:")
                        for sub_k, sub_v in v.items():
                            print(f"    - {sub_k.replace('_', ' ').title()}: {sub_v}")
                    elif not isinstance(v, list):
                        print(f"  {k.replace('_', ' ').title()}: {v}")
    
    print("\n" + "="*100)
    print("✅ ENVIRONMENTAL RISK ASSESSMENT COMPLETE")
    print("="*100)

if __name__ == "__main__":
    print("\n🧪 TESTING ENVIRONMENTAL RISK ASSESSMENT\n")
    
    test_lat = -0.3031
    test_lon = 36.0800
    
    try:
        results = run_comprehensive_environmental_assessment(
            test_lat, test_lon,
            project_type='mixed_use_development',
            building_type='commercial',
            buffer_km=5.0
        )
        
        print_comprehensive_report(results)
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
