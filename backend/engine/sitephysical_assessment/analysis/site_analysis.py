import sys
import os
from typing import Dict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from elevation import analyze_elevation
from terrainslope import analyze_terrain_slope
from flood_occurrence import analyze_flood_risk
from floodrisk_waterlogging import analyze_waterlogging_risk
from droughtcondition import analyze_drought_conditions
from erosion_risk import analyze_erosion_risk
from soilmoisture import analyze_soil_moisture
from groundwater_potential import analyze_groundwater_potential
from energy_resource import analyze_energy_resources
from housing_density import analyze_housing_density
from building_footprint import analyze_building_footprint
from disaster_risk import analyze_disaster_risk
from land_productivity import analyze_land_productivity
import numpy as np
import time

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
            address = data.get('address', {})
            
            return {
                'display_name': data.get('display_name', ''),
                'city': address.get('city', address.get('town', address.get('village', ''))),
                'county': address.get('county', address.get('state', ''))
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
    buffer_km: float = 2.0,
    top_n: int = 1,
    grid_size: int = 3
) -> Dict:
    print("\n" + "="*100)
    print("🔍 SCANNING REGION FOR BEST INFRASTRUCTURE LOCATIONS")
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
            result = run_comprehensive_site_assessment(
                lat=test_lat,
                lon=test_lon,
                project_type=project_type,
                building_type=building_type,
                buffer_km=buffer_km,
                silent=True
            )
            
            location_info = _reverse_geocode(test_lat, test_lon)
            result['location_name'] = location_info.get('display_name', '')
            result['city'] = location_info.get('city', '')
            result['county'] = location_info.get('county', '')
            result['distance_from_center_km'] = round(dist_km, 2)
            
            score = result['overall_suitability_score']
            assessment = result['assessment'] if 'assessment' in result else result['overall_assessment']
            print(f"✓ {score}/100 ({assessment})")
            
            all_results.append(result)
            
            if point_num % 3 == 0:
                time.sleep(1)
                
        except Exception as e:
            print(f"✗ Error: {str(e)[:60]}")
    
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

def run_comprehensive_site_assessment(
    lat: float,
    lon: float,
    project_type: str = 'general',
    building_type: str = 'general',
    buffer_km: float = 2.0,
    silent: bool = False
) -> Dict:
    if not silent:
        print("\n" + "="*100)
        print("🏗️  COMPREHENSIVE SITE PHYSICAL ASSESSMENT")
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
        'elevation': 0.08,
        'terrain_slope': 0.10,
        'flood_risk': 0.12,
        'waterlogging_risk': 0.08,
        'drought_conditions': 0.06,
        'erosion_risk': 0.08,
        'soil_moisture': 0.06,
        'groundwater_potential': 0.08,
        'energy_resources': 0.05,
        'housing_density': 0.08,
        'building_footprint': 0.07,
        'disaster_risk': 0.10,
        'land_productivity': 0.04
    }
    
    total_weight = 0.0
    weighted_score = 0.0
    
    if not silent:
        print("\n🔍 Running Individual Assessments...\n")
    
    if not silent:
        print("[1/13] Analyzing elevation...")
    try:
        elevation_result = analyze_elevation(lat, lon, buffer_km)
        results['assessments']['elevation'] = elevation_result
        if 'suitability_score' in elevation_result:
            weighted_score += elevation_result['suitability_score'] * weights['elevation']
            total_weight += weights['elevation']
            if not silent:
                print(f"  ✓ Score: {elevation_result['suitability_score']}/100")
    except Exception as e:
        if not silent:
            print(f"  ✗ Error: {str(e)}")
        results['assessments']['elevation'] = {'error': str(e)}
    
    if not silent:
        print("[2/13] Analyzing terrain slope...")
    try:
        slope_result = analyze_terrain_slope(lat, lon, buffer_km)
        results['assessments']['terrain_slope'] = slope_result
        if 'suitability_score' in slope_result:
            weighted_score += slope_result['suitability_score'] * weights['terrain_slope']
            total_weight += weights['terrain_slope']
            print(f"  ✓ Score: {slope_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['terrain_slope'] = {'error': str(e)}
    
    if not silent:
        print("[3/13] Analyzing flood risk...")
    try:
        flood_result = analyze_flood_risk(lat, lon, buffer_km)
        results['assessments']['flood_risk'] = flood_result
        if 'suitability_score' in flood_result:
            weighted_score += flood_result['suitability_score'] * weights['flood_risk']
            total_weight += weights['flood_risk']
            print(f"  ✓ Score: {flood_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['flood_risk'] = {'error': str(e)}
    
    print("[4/13] Analyzing waterlogging risk...")
    try:
        waterlog_result = analyze_waterlogging_risk(lat, lon, buffer_km)
        results['assessments']['waterlogging_risk'] = waterlog_result
        if 'suitability_score' in waterlog_result:
            weighted_score += waterlog_result['suitability_score'] * weights['waterlogging_risk']
            total_weight += weights['waterlogging_risk']
            print(f"  ✓ Score: {waterlog_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['waterlogging_risk'] = {'error': str(e)}
    
    print("[5/13] Analyzing drought conditions...")
    try:
        drought_result = analyze_drought_conditions(lat, lon, buffer_km)
        results['assessments']['drought_conditions'] = drought_result
        if 'suitability_score' in drought_result:
            weighted_score += drought_result['suitability_score'] * weights['drought_conditions']
            total_weight += weights['drought_conditions']
            print(f"  ✓ Score: {drought_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['drought_conditions'] = {'error': str(e)}
    
    print("[6/13] Analyzing erosion risk...")
    try:
        erosion_result = analyze_erosion_risk(lat, lon, buffer_km)
        results['assessments']['erosion_risk'] = erosion_result
        if 'suitability_score' in erosion_result:
            weighted_score += erosion_result['suitability_score'] * weights['erosion_risk']
            total_weight += weights['erosion_risk']
            print(f"  ✓ Score: {erosion_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['erosion_risk'] = {'error': str(e)}
    
    print("[7/13] Analyzing soil moisture...")
    try:
        soil_result = analyze_soil_moisture(lat, lon, buffer_km)
        results['assessments']['soil_moisture'] = soil_result
        if 'suitability_score' in soil_result:
            weighted_score += soil_result['suitability_score'] * weights['soil_moisture']
            total_weight += weights['soil_moisture']
            print(f"  ✓ Score: {soil_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['soil_moisture'] = {'error': str(e)}
    
    print("[8/13] Analyzing groundwater potential...")
    try:
        groundwater_result = analyze_groundwater_potential(lat, lon, buffer_km)
        results['assessments']['groundwater_potential'] = groundwater_result
        if 'suitability_score' in groundwater_result:
            weighted_score += groundwater_result['suitability_score'] * weights['groundwater_potential']
            total_weight += weights['groundwater_potential']
            print(f"  ✓ Score: {groundwater_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['groundwater_potential'] = {'error': str(e)}
    
    print("[9/13] Analyzing energy resources...")
    try:
        energy_result = analyze_energy_resources(lat, lon, buffer_km)
        results['assessments']['energy_resources'] = energy_result
        if 'suitability_score' in energy_result:
            weighted_score += energy_result['suitability_score'] * weights['energy_resources']
            total_weight += weights['energy_resources']
            print(f"  ✓ Score: {energy_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['energy_resources'] = {'error': str(e)}
    
    print("[10/13] Analyzing housing density...")
    try:
        housing_result = analyze_housing_density(lat, lon, buffer_km)
        results['assessments']['housing_density'] = housing_result
        if 'suitability_score' in housing_result:
            weighted_score += housing_result['suitability_score'] * weights['housing_density']
            total_weight += weights['housing_density']
            print(f"  ✓ Score: {housing_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['housing_density'] = {'error': str(e)}
    
    print("[11/13] Analyzing building footprint...")
    try:
        building_result = analyze_building_footprint(lat, lon, buffer_km)
        results['assessments']['building_footprint'] = building_result
        if 'suitability_score' in building_result:
            weighted_score += building_result['suitability_score'] * weights['building_footprint']
            total_weight += weights['building_footprint']
            print(f"  ✓ Score: {building_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['building_footprint'] = {'error': str(e)}
    
    print("[12/13] Analyzing disaster risk...")
    try:
        disaster_result = analyze_disaster_risk(lat, lon, buffer_km)
        results['assessments']['disaster_risk'] = disaster_result
        if 'suitability_score' in disaster_result:
            weighted_score += disaster_result['suitability_score'] * weights['disaster_risk']
            total_weight += weights['disaster_risk']
            print(f"  ✓ Score: {disaster_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['disaster_risk'] = {'error': str(e)}
    
    print("[13/13] Analyzing land productivity...")
    try:
        productivity_result = analyze_land_productivity(lat, lon, buffer_km)
        results['assessments']['land_productivity'] = productivity_result
        if 'suitability_score' in productivity_result:
            weighted_score += productivity_result['suitability_score'] * weights['land_productivity']
            total_weight += weights['land_productivity']
            print(f"  ✓ Score: {productivity_result['suitability_score']}/100")
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        results['assessments']['land_productivity'] = {'error': str(e)}
    
    if total_weight > 0:
        overall_score = (weighted_score / total_weight)
    else:
        overall_score = 50.0
    
    results['overall_suitability_score'] = round(overall_score, 2)
    results['overall_suitability_percentage'] = f"{round(overall_score * 0.3, 2)}%"
    
    if overall_score >= 80:
        results['overall_assessment'] = "EXCELLENT - Highly suitable for development"
        results['recommendation'] = "Proceed with detailed planning and design"
    elif overall_score >= 65:
        results['overall_assessment'] = "GOOD - Suitable for development with standard measures"
        results['recommendation'] = "Proceed with appropriate engineering solutions"
    elif overall_score >= 50:
        results['overall_assessment'] = "MODERATE - Suitable with significant interventions"
        results['recommendation'] = "Requires comprehensive mitigation strategies"
    else:
        results['overall_assessment'] = "POOR - Challenging site conditions"
        results['recommendation'] = "Consider alternative location or major engineering works"
    
    return results

def print_comprehensive_report(results: Dict):
    print("\n\n" + "="*100)
    print("📊 COMPREHENSIVE SITE ASSESSMENT REPORT")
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
        name = key.replace('_', ' ').title()
        print(f"\n{i}. {name}")
        
        if 'error' in value:
            print(f"  ❌ Error: {value['error']}")
        else:
            score = value.get('suitability_score', 'N/A')
            print(f"  Score: {score}/100")
            
            for k, v in value.items():
                if k not in ['suitability_score', 'assessment', 'error']:
                    print(f"  • {k.replace('_', ' ').title()}: {v}")
            
            if 'assessment' in value:
                print(f"  📝 {value['assessment']}")
    
    print("\n" + "="*100)
    print("✅ SITE PHYSICAL ASSESSMENT COMPLETE")
    print("="*100)

def print_top_locations(results: Dict):
    print("\n\n" + "="*100)
    print("🏆 BEST RECOMMENDED LOCATION")
    print("="*100)
    
    region = results['region']['name']
    project = results['project_info']['project_type'].upper()
    
    print(f"\n📍 Region: {region}")
    print(f"🏢 Infrastructure Type: {project}")
    print(f"📊 Total Locations Analyzed: {results['search_parameters']['total_analyzed']}")
    
    top = results['top_locations']
    
    for i, loc in enumerate(top, 1):
        print(f"\n{'─'*100}")
        print(f"🥇 OPTIMAL LOCATION")
        print(f"{'─'*100}")
        
        print(f"📍 Coordinates: ({loc['location']['latitude']:.4f}, {loc['location']['longitude']:.4f})")
        if loc.get('city'):
            print(f"🏙️  City: {loc['city']}")
        if loc.get('county'):
            print(f"🗺️  County: {loc['county']}")
        print(f"📏 Distance from center: {loc['distance_from_center_km']} km")
        
        print(f"\n🎯 OVERALL SUITABILITY SCORE: {loc['overall_suitability_score']}/100")
        print(f"📈 Contributes {loc['overall_suitability_percentage']} to project feasibility")
        
        module_scores = {}
        for module, data in loc.get('assessments', {}).items():
            if isinstance(data, dict) and 'suitability_score' in data:
                module_scores[module] = data['suitability_score']
        
        if module_scores:
            print(f"\n📊 MODULE SCORES:")
            for module, score in sorted(module_scores.items(), key=lambda x: x[1], reverse=True):
                emoji = "🟢" if score >= 80 else "🟡" if score >= 60 else "🟠" if score >= 40 else "🔴"
                print(f"  {emoji} {module.replace('_', ' ').title()}: {score}/100")
            
            strengths = [(k, v) for k, v in module_scores.items() if v >= 80]
            weaknesses = [(k, v) for k, v in module_scores.items() if v < 50]
            
            if strengths:
                print(f"\n✅ STRENGTHS:")
                for module, score in strengths:
                    print(f"  • {module.replace('_', ' ').title()}: {score}/100")
            
            if weaknesses:
                print(f"\n⚠️  AREAS OF CONCERN:")
                for module, score in weaknesses:
                    print(f"  • {module.replace('_', ' ').title()}: {score}/100")
    
    print("\n" + "="*100)
    print("💡 FINAL RECOMMENDATION")
    print("="*100)
    
    if top:
        best = top[0]
        print(f"\n✅ Optimal Coordinates: ({best['location']['latitude']:.4f}, {best['location']['longitude']:.4f})")
        print(f"✅ Suitability Score: {best['overall_suitability_score']}/100")
        print(f"\nThis location represents the optimal site for {project} development")
        print(f"within the {region} region based on comprehensive satellite data analysis.")
    
    print("\n" + "="*100)

if __name__ == "__main__":
    print("\n🧪 TESTING LOCATION FINDER\n")
    
    test_lat = -0.3031
    test_lon = 36.0800
    
    try:
        results = find_best_locations_in_region(
            center_lat=test_lat,
            center_lon=test_lon,
            project_type='school',
            building_type='institutional',
            search_radius_km=30.0,
            buffer_km=2.0,
            top_n=1
        )
        
        print_top_locations(results)
        
        print("\n💾 Results can be exported to JSON/database for backend integration")
        
    except Exception as e:
        print(f"\n❌ Error running assessment: {str(e)}")
        import traceback
        traceback.print_exc()
