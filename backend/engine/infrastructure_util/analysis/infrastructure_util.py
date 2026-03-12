import sys
import os
import numpy as np
from typing import Dict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from educationalfacilities_proximity import analyze_educational_facilities
from healthfacility_proximity import analyze_health_facilities
from transport_network import analyze_transport_network
from water_supply import analyze_water_supply
from powergrid_proximity import analyze_power_grid
from telecommunications_coverage import analyze_telecommunications
from waste_management import analyze_waste_management
from public_amenties import analyze_public_amenities
from infrastructure_proximity import analyze_infrastructure_proximity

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
    print("🔍 SCANNING REGION FOR BEST INFRASTRUCTURE UTILITY LOCATIONS")
    print("="*100)
    
    region_info = _reverse_geocode(center_lat, center_lon)
    region_name = region_info.get('city') or region_info.get('county') or f"({center_lat:.4f}, {center_lon:.4f})"
    
    print(f"📍 Region: {region_name}")
    print(f"🎯 Center: ({center_lat}, {center_lon})")
    print(f"🏢 Project Type: {project_type}")
    print(f"🏘️  Building Type: {building_type}")
    print(f"📏 Search Radius: {search_radius_km} km")
    print(f"🔢 Analyzing 3 strategic locations")
    print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🎯 Will return: Top {top_n} location(s)")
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
    
    print(f"\n⏳ Analyzing {total_points} strategically distributed locations in {region_name}...\n")
    
    for point_num, (i, j) in enumerate(indices, 1):
        test_lat = lat_points[i]
        test_lon = lon_points[j]
        
        dist_km = np.sqrt(
            ((test_lat - center_lat) * 111.0)**2 + 
            ((test_lon - center_lon) * 111.0 * np.cos(np.radians(center_lat)))**2
        )
        
        print(f"[{point_num}/{total_points}] ({test_lat:.4f}, {test_lon:.4f}) - {dist_km:.1f}km from center...", end=" ")
        
        try:
            result = run_comprehensive_infrastructure_assessment(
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
    
    print(f"\n" + "="*100)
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

def run_comprehensive_infrastructure_assessment(
    lat: float,
    lon: float,
    project_type: str = 'general',
    building_type: str = 'general',
    buffer_km: float = 5.0,
    silent: bool = False
) -> Dict:
    if not silent:
        print("\n" + "="*100)
        print("🏗️  COMPREHENSIVE INFRASTRUCTURE UTILITY ASSESSMENT")
        print("="*100)
        print(f"📍 Location: ({lat}, {lon})")
        print(f"🏢 Project Type: {project_type}")
        print(f"🏘️  Building Type: {building_type}")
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
        'educational_facilities': 0.10,
        'health_facilities': 0.15,
        'transport_network': 0.15,
        'water_supply': 0.15,
        'power_grid': 0.15,
        'telecommunications': 0.10,
        'waste_management': 0.08,
        'public_amenities': 0.07,
        'infrastructure_proximity': 0.05
    }
    
    total_weight = 0.0
    weighted_score = 0.0
    
    if not silent:
        print("\n🔍 Running Individual Assessments...\n")
    
    if not silent:
        print("[1/9] Analyzing educational facilities proximity...")
    try:
        edu_result = analyze_educational_facilities(lat, lon, buffer_km)
        results['assessments']['educational_facilities'] = edu_result
        if 'suitability_score' in edu_result:
            weighted_score += edu_result['suitability_score'] * weights['educational_facilities']
            total_weight += weights['educational_facilities']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['educational_facilities'] = {'error': str(e)}
    
    if not silent:
        print("[2/9] Analyzing health facilities proximity...")
    try:
        health_result = analyze_health_facilities(lat, lon, buffer_km)
        results['assessments']['health_facilities'] = health_result
        if 'suitability_score' in health_result:
            weighted_score += health_result['suitability_score'] * weights['health_facilities']
            total_weight += weights['health_facilities']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['health_facilities'] = {'error': str(e)}
    
    if not silent:
        print("[3/9] Analyzing transport network...")
    try:
        transport_result = analyze_transport_network(lat, lon, buffer_km)
        results['assessments']['transport_network'] = transport_result
        if 'suitability_score' in transport_result:
            weighted_score += transport_result['suitability_score'] * weights['transport_network']
            total_weight += weights['transport_network']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['transport_network'] = {'error': str(e)}
    
    if not silent:
        print("[4/9] Analyzing water supply infrastructure...")
    try:
        water_result = analyze_water_supply(lat, lon, buffer_km)
        results['assessments']['water_supply'] = water_result
        if 'suitability_score' in water_result:
            weighted_score += water_result['suitability_score'] * weights['water_supply']
            total_weight += weights['water_supply']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['water_supply'] = {'error': str(e)}
    
    if not silent:
        print("[5/9] Analyzing power grid proximity...")
    try:
        power_result = analyze_power_grid(lat, lon, buffer_km)
        results['assessments']['power_grid'] = power_result
        if 'suitability_score' in power_result:
            weighted_score += power_result['suitability_score'] * weights['power_grid']
            total_weight += weights['power_grid']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['power_grid'] = {'error': str(e)}
    
    if not silent:
        print("[6/9] Analyzing telecommunications coverage...")
    try:
        telecom_result = analyze_telecommunications(lat, lon, buffer_km)
        results['assessments']['telecommunications'] = telecom_result
        if 'suitability_score' in telecom_result:
            weighted_score += telecom_result['suitability_score'] * weights['telecommunications']
            total_weight += weights['telecommunications']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['telecommunications'] = {'error': str(e)}
    
    if not silent:
        print("[7/9] Analyzing waste management facilities...")
    try:
        waste_result = analyze_waste_management(lat, lon, 10.0)
        results['assessments']['waste_management'] = waste_result
        if 'suitability_score' in waste_result:
            weighted_score += waste_result['suitability_score'] * weights['waste_management']
            total_weight += weights['waste_management']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['waste_management'] = {'error': str(e)}
    
    if not silent:
        print("[8/9] Analyzing public amenities...")
    try:
        amenities_result = analyze_public_amenities(lat, lon, 3.0)
        results['assessments']['public_amenities'] = amenities_result
        if 'suitability_score' in amenities_result:
            weighted_score += amenities_result['suitability_score'] * weights['public_amenities']
            total_weight += weights['public_amenities']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['public_amenities'] = {'error': str(e)}
    
    if not silent:
        print("[9/9] Analyzing general infrastructure proximity...")
    try:
        infra_result = analyze_infrastructure_proximity(lat, lon, 2.0)
        results['assessments']['infrastructure_proximity'] = infra_result
        if 'suitability_score' in infra_result:
            weighted_score += infra_result['suitability_score'] * weights['infrastructure_proximity']
            total_weight += weights['infrastructure_proximity']
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['infrastructure_proximity'] = {'error': str(e)}
    
    if total_weight > 0:
        overall_score = weighted_score / total_weight
    else:
        overall_score = 50.0
    
    results['overall_suitability_score'] = round(overall_score, 2)
    results['overall_suitability_percentage'] = f"{round(overall_score * 0.3, 2)}%"
    
    if overall_score >= 80:
        overall_assessment = "EXCELLENT infrastructure utilities. All major services readily available."
        recommendation = "Highly recommended - Ready for immediate development with full infrastructure support."
    elif overall_score >= 65:
        overall_assessment = "GOOD infrastructure utilities. Most essential services are accessible."
        recommendation = "Recommended - Suitable for development with minor infrastructure considerations."
    elif overall_score >= 50:
        overall_assessment = "MODERATE infrastructure utilities. Basic services available with some gaps."
        recommendation = "Acceptable - May require infrastructure improvements for optimal operation."
    else:
        overall_assessment = "LIMITED infrastructure utilities. Significant service gaps identified."
        recommendation = "Not recommended - Requires substantial infrastructure investment before development."
    
    results['overall_assessment'] = overall_assessment
    results['recommendation'] = recommendation
    
    return results

def print_comprehensive_report(results: Dict):
    print("\n\n" + "="*100)
    print("📊 COMPREHENSIVE INFRASTRUCTURE UTILITY ASSESSMENT REPORT")
    print("="*100)
    
    print(f"\n📍 LOCATION INFORMATION")
    print(f"  Coordinates: ({results['location']['latitude']}, {results['location']['longitude']})")
    print(f"  Project Type: {results['project_info']['project_type']}")
    print(f"  Building Type: {results['project_info']['building_type']}")
    
    print(f"\n🎯 OVERALL SUITABILITY SCORE: {results['overall_suitability_score']}/100")
    print(f"📈 CONTRIBUTES {results['overall_suitability_percentage']} TO TOTAL PROJECT FEASIBILITY")
    print(f"✨ ASSESSMENT: {results['overall_assessment']}")
    print(f"💡 RECOMMENDATION: {results['recommendation']}")
    
    print(f"\n📋 DETAILED ASSESSMENT BREAKDOWN:")
    print("-"*100)
    
    assessments = results.get('assessments', {})
    
    for i, (key, value) in enumerate(assessments.items(), 1):
        module_name = key.replace('_', ' ').title()
        print(f"\n[{i}/9] {module_name}")
        
        if 'error' in value:
            print(f"  ❌ Error: {value['error']}")
        else:
            score = value.get('suitability_score', 'N/A')
            assessment = value.get('assessment', 'No assessment available')
            print(f"  Score: {score}/100")
            print(f"  Assessment: {assessment}")
            
            for k, v in value.items():
                if k not in ['suitability_score', 'assessment', 'nearest_facilities', 'nearest_roads', 
                            'nearest_stations', 'nearest_amenities', 'error']:
                    if isinstance(v, dict):
                        print(f"  {k.replace('_', ' ').title()}:")
                        for sub_k, sub_v in v.items():
                            print(f"    - {sub_k.replace('_', ' ').title()}: {sub_v}")
                    elif not isinstance(v, list):
                        print(f"  {k.replace('_', ' ').title()}: {v}")
    
    print("\n" + "="*100)
    print("✅ INFRASTRUCTURE UTILITY ASSESSMENT COMPLETE")
    print("="*100)

def print_top_locations(results: Dict):
    print("\n\n" + "="*100)
    print("🏆 BEST RECOMMENDED LOCATION FOR INFRASTRUCTURE UTILITIES")
    print("="*100)
    
    region = results['region']['name']
    project = results['project_info']['project_type'].upper()
    
    print(f"\n📍 Region: {region}")
    print(f"🏢 Infrastructure Type: {project}")
    print(f"📊 Total Locations Analyzed: {results['search_parameters']['total_analyzed']}")
    
    top = results['top_locations']
    
    for i, loc in enumerate(top, 1):
        print(f"\n{'=' * 100}")
        print(f"🥇 RANK #{i}")
        print(f"{'=' * 100}")
        
        coords = loc['location']
        print(f"📍 Coordinates: ({coords['latitude']:.4f}, {coords['longitude']:.4f})")
        print(f"📏 Distance from search center: {loc.get('distance_from_center_km', 'N/A')} km")
        print(f"🎯 Overall Score: {loc['overall_suitability_score']}/100")
        print(f"✨ Assessment: {loc['overall_assessment']}")
        
        print(f"\n📊 Infrastructure Breakdown:")
        assessments = loc.get('assessments', {})
        
        for key, value in assessments.items():
            if 'error' not in value:
                module_name = key.replace('_', ' ').title()
                score = value.get('suitability_score', 'N/A')
                print(f"  • {module_name}: {score}/100")
        
        print(f"\n💡 Recommendation: {loc['recommendation']}")
    
    print("\n" + "="*100)
    print("💡 FINAL RECOMMENDATION")
    print("="*100)
    
    if top:
        best = top[0]
        print(f"✅ The location at ({best['location']['latitude']:.4f}, {best['location']['longitude']:.4f})")
        print(f"   with a score of {best['overall_suitability_score']}/100 is the BEST choice for infrastructure development.")
        print(f"\n📝 {best['recommendation']}")
    
    print("\n" + "="*100)

if __name__ == "__main__":
    print("\n🧪 TESTING INFRASTRUCTURE UTILITY ASSESSMENT\n")
    
    test_lat = -0.3031
    test_lon = 36.0800
    
    try:
        results = run_comprehensive_infrastructure_assessment(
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
