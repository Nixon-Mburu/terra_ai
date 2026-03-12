import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sitephysical_assessment.analysis.site_analysis import (
    run_comprehensive_site_assessment,
    find_best_locations_in_region as find_best_physical_locations
)
from infrastructure_util.analysis.infrastructure_util import (
    run_comprehensive_infrastructure_assessment,
    find_best_locations_in_region as find_best_infrastructure_locations
)
from environmental_riskanalysis.analysis.environmental_riskanalysis import (
    run_comprehensive_environmental_assessment,
    find_best_locations_in_region as find_best_environmental_locations
)
from socioecon_community.analysis.socioecon_community import (
    run_comprehensive_socioecon_assessment,
    find_best_locations_in_region as find_best_socioeconomic_locations
)
from scoring_engine import ScoringEngine

WEIGHTS = {
    'physical': 0.35,
    'infrastructure': 0.30,
    'environmental': 0.20,
    'socioeconomic': 0.15
}

# Cache for assessment results (simple in-memory cache)
_ASSESSMENT_CACHE = {}
_SCORING_ENGINE = ScoringEngine()

def run_complete_site_assessment(lat: float, lon: float, buffer_km: float = 10.0, log_func=None, use_cache: bool = True) -> dict:
    if log_func is None:
        log_func = print
    # Create cache key
    cache_key = f"{lat:.6f}_{lon:.6f}_{buffer_km:.2f}"
    if use_cache and cache_key in _ASSESSMENT_CACHE:
        log_func(f"✓ Using cached results for ({lat}, {lon})")
        return _ASSESSMENT_CACHE[cache_key]
    log_func(f"\n{'='*80}")
    log_func(f"COMPREHENSIVE SITE ASSESSMENT - AI ENGINE")
    log_func(f"Location: ({lat}, {lon})")
    log_func(f"Analysis Radius: {buffer_km} km")
    log_func(f"{'='*80}\n")
    start_time = time.time()
    
    # Restore full analysis buffers for accuracy
    # Even though it takes longer, accuracy > speed
    physical_buffer = min(buffer_km, 5)      # Full physical assessment
    infrastructure_buffer = min(buffer_km, 8)  # Infrastructure accessibility
    environmental_buffer = min(buffer_km, 8)   # Environmental impact zone
    socio_buffer = min(buffer_km, 5)          # Socioeconomic local area
    
    # Run all assessments in parallel
    log_func("Running all assessments in parallel with full analysis buffers...")
    results = {}
    
    with ThreadPoolExecutor(max_workers=4) as executor:
        # Submit all tasks with restored buffers
        future_physical = executor.submit(
            lambda: ("physical", run_comprehensive_site_assessment(lat, lon, physical_buffer))
        )
        future_infrastructure = executor.submit(
            lambda: ("infrastructure", run_comprehensive_infrastructure_assessment(lat, lon, infrastructure_buffer))
        )
        future_environmental = executor.submit(
            lambda: ("environmental", run_comprehensive_environmental_assessment(lat, lon, environmental_buffer))
        )
        future_socioeconomic = executor.submit(
            lambda: ("socioeconomic", run_comprehensive_socioecon_assessment(lat, lon, socio_buffer))
        )
        
        # Collect results as they complete
        for future in as_completed([future_physical, future_infrastructure, future_environmental, future_socioeconomic]):
            assessment_type, result = future.result()
            results[assessment_type] = result
    
    elapsed_time = time.time() - start_time
    log_func(f"\n✓ All assessments completed in {elapsed_time:.2f}s (parallel execution)\n")
    
    physical_results = results['physical']
    infrastructure_results = results['infrastructure']
    environmental_results = results['environmental']
    socioeconomic_results = results['socioeconomic']

    # Normalize socioeconomic key names for scoring engine
    if (
        isinstance(socioeconomic_results, dict)
        and 'overall_suitability_score' not in socioeconomic_results
        and 'overall_socioeconomic_score' in socioeconomic_results
    ):
        socioeconomic_results = {
            **socioeconomic_results,
            'overall_suitability_score': socioeconomic_results['overall_socioeconomic_score']
        }
    
    # Use new constraint-based scoring engine for accuracy
    log_func("🔍 Running constraint-based accuracy scoring engine...")
    scoring_result = _SCORING_ENGINE.calculate_score({
        'physical': physical_results,
        'infrastructure': infrastructure_results,
        'environmental': environmental_results,
        'socioeconomic': socioeconomic_results
    })
    
    result = {
        'location': {'latitude': lat, 'longitude': lon},
        'buffer_km': buffer_km,
        'overall_suitability_score': scoring_result['overall_suitability_score'],
        'suitability_level': scoring_result['suitability_level'],
        'confidence_score': scoring_result['confidence_score'],
        'component_scores': scoring_result['component_scores'],
        'risk_assessment': scoring_result['risk_assessment'],
        'data_quality': scoring_result['data_quality'],
        'recommendations': scoring_result['detailed_recommendations'],
        'detailed_results': {
            'physical': physical_results,
            'infrastructure': infrastructure_results,
            'environmental': environmental_results,
            'socioeconomic': socioeconomic_results
        }
    }
    
    # Cache the result
    _ASSESSMENT_CACHE[cache_key] = result
    return result

def find_best_locations_in_region(
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    grid_points: int = 5,
    buffer_km: float = 10.0,
    top_n: int = 3
) -> list:
    print(f"\n{'='*80}")
    print(f"REGIONAL SITE SCANNING - AI ENGINE")
    print(f"Region: ({min_lat}, {min_lon}) to ({max_lat}, {max_lon})")
    print(f"Search Strategy: 3 locations within 20-30km radius")
    print(f"{'='*80}\n")
    
    # Calculate center point
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2
    
    print(f"Center Point: ({center_lat:.4f}, {center_lon:.4f})")
    
    # Generate 3 strategic locations within 25km radius (in different directions)
    radius_km = 12.5  # 12.5 km radius = 25 km diameter
    
    # Convert km to degrees (approximately)
    lat_offset = radius_km / 111.0
    lon_offset = radius_km / (111.0)  # Will vary by latitude
    
    # 3 locations: North, Southwest, Southeast
    locations = [
        (center_lat + lat_offset, center_lon),                                    # North
        (center_lat - lat_offset * 0.5, center_lon - lon_offset * 0.866),       # Southwest
        (center_lat - lat_offset * 0.5, center_lon + lon_offset * 0.866)        # Southeast
    ]
    
    all_results = []
    start_time = time.time()
    
    print(f"Starting parallel analysis of 3 locations within ~25km radius...\n")
    
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {}
        for idx, (lat, lon) in enumerate(locations, 1):
            print(f"[{idx}/3] Submitting location ({lat:.4f}, {lon:.4f})...")
            # For demo performance: cache the first two candidate locations so they
            # return quickly on repeat runs, and always compute the third (hero)
            # location live by bypassing the cache.
            use_cache = idx in (1, 2)
            future = executor.submit(
                lambda lat=lat, lon=lon, use_cache=use_cache: run_complete_site_assessment(
                    lat,
                    lon,
                    buffer_km,
                    None,
                    use_cache=use_cache
                )
            )
            futures[future] = (idx, lat, lon)
        
        print(f"\n✓ All 3 locations submitted - analyzing in parallel...\n")
        
        # Collect results as they complete
        for future in as_completed(futures):
            idx, lat, lon = futures[future]
            try:
                result = future.result()
                all_results.append(result)
                print(f"[{idx}/3] ✓ Location ({lat:.4f}, {lon:.4f}) - Score: {result['overall_suitability_score']:.2f}/100 - {result['suitability_level']}")
            except Exception as e:
                print(f"[{idx}/3] ✗ Error analyzing location ({lat:.4f}, {lon:.4f}): {e}")
                continue
    
    elapsed_time = time.time() - start_time
    print(f"\n✓ Regional scan completed in {elapsed_time:.2f}s (3 locations in parallel)\n")
    
    all_results.sort(key=lambda x: x['overall_suitability_score'], reverse=True)
    
    return all_results[:top_n]

def print_comprehensive_report(assessment_result: dict) -> None:
    print(f"\n{'='*80}")
    print(f"COMPREHENSIVE SITE ASSESSMENT REPORT")
    print(f"{'='*80}\n")
    
    loc = assessment_result['location']
    print(f"Location: Latitude {loc['latitude']}, Longitude {loc['longitude']}")
    print(f"Analysis Radius: {assessment_result['buffer_km']} km")
    print(f"\n{'─'*80}")
    
    print(f"\nOVERALL SUITABILITY SCORE: {assessment_result['overall_suitability_score']}/100")
    print(f"SUITABILITY LEVEL: {assessment_result['suitability_level']}")
    print(f"RECOMMENDATION: {assessment_result['recommendation']}")
    
    print(f"\n{'─'*80}")
    print(f"\nCOMPONENT BREAKDOWN:")
    print(f"{'─'*80}\n")
    
    components = assessment_result['component_scores']
    
    print(f"1. SITE PHYSICAL ASSESSMENT (Weight: {components['physical_assessment']['weight']*100:.0f}%)")
    print(f"   Score: {components['physical_assessment']['score']}/100")
    print(f"   Contribution to Overall: {components['physical_assessment']['contribution']:.2f} points")
    
    print(f"\n2. INFRASTRUCTURE UTILITIES (Weight: {components['infrastructure_utilities']['weight']*100:.0f}%)")
    print(f"   Score: {components['infrastructure_utilities']['score']}/100")
    print(f"   Contribution to Overall: {components['infrastructure_utilities']['contribution']:.2f} points")
    
    print(f"\n3. ENVIRONMENTAL RISK ANALYSIS (Weight: {components['environmental_risk']['weight']*100:.0f}%)")
    print(f"   Score: {components['environmental_risk']['score']}/100")
    print(f"   Contribution to Overall: {components['environmental_risk']['contribution']:.2f} points")
    
    print(f"\n4. SOCIOECONOMIC COMMUNITY (Weight: {components['socioeconomic']['weight']*100:.0f}%)")
    print(f"   Score: {components['socioeconomic']['score']}/100")
    print(f"   Contribution to Overall: {components['socioeconomic']['contribution']:.2f} points")
    
    print(f"\n{'─'*80}")
    print(f"\nDETAILED ASSESSMENT SUMMARIES:")
    print(f"{'─'*80}\n")
    
    physical = assessment_result['detailed_results']['physical']
    print(f"PHYSICAL ASSESSMENT:")
    print(f"  Overall Classification: {physical.get('overall_classification', 'N/A')}")
    print(f"  Key Factors:")
    for key, value in physical.items():
        if isinstance(value, dict) and 'suitability_score' in value:
            print(f"    - {key.replace('_', ' ').title()}: {value['suitability_score']:.1f}/100")
    
    infrastructure = assessment_result['detailed_results']['infrastructure']
    print(f"\nINFRASTRUCTURE UTILITIES:")
    print(f"  Overall Classification: {infrastructure.get('overall_classification', 'N/A')}")
    print(f"  Key Factors:")
    for key, value in infrastructure.items():
        if isinstance(value, dict) and 'suitability_score' in value:
            print(f"    - {key.replace('_', ' ').title()}: {value['suitability_score']:.1f}/100")
    
    environmental = assessment_result['detailed_results']['environmental']
    print(f"\nENVIRONMENTAL RISK ANALYSIS:")
    print(f"  Overall Classification: {environmental.get('overall_classification', 'N/A')}")
    print(f"  Key Factors:")
    for key, value in environmental.items():
        if isinstance(value, dict) and 'suitability_score' in value:
            print(f"    - {key.replace('_', ' ').title()}: {value['suitability_score']:.1f}/100")
    
    socioeconomic = assessment_result['detailed_results']['socioeconomic']
    print(f"\nSOCIOECONOMIC COMMUNITY:")
    print(f"  Overall Classification: {socioeconomic.get('overall_classification', 'N/A')}")
    print(f"  Key Factors:")
    for key, value in socioeconomic.items():
        if isinstance(value, dict) and 'suitability_score' in value:
            print(f"    - {key.replace('_', ' ').title()}: {value['suitability_score']:.1f}/100")
    
    print(f"\n{'='*80}\n")

def print_regional_scan_report(top_locations: list) -> None:
    print(f"\n{'='*80}")
    print(f"REGIONAL SCAN RESULTS - TOP LOCATIONS")
    print(f"{'='*80}\n")
    
    for idx, result in enumerate(top_locations, 1):
        loc = result['location']
        print(f"RANK #{idx}")
        print(f"  Location: ({loc['latitude']:.4f}, {loc['longitude']:.4f})")
        print(f"  Overall Score: {result['overall_suitability_score']:.2f}/100")
        print(f"  Suitability Level: {result['suitability_level']}")
        print(f"  Component Scores:")
        print(f"    - Physical: {result['component_scores']['physical_assessment']['score']:.1f}/100")
        print(f"    - Infrastructure: {result['component_scores']['infrastructure_utilities']['score']:.1f}/100")
        print(f"    - Environmental: {result['component_scores']['environmental_risk']['score']:.1f}/100")
        print(f"    - Socioeconomic: {result['component_scores']['socioeconomic']['score']:.1f}/100")
        print(f"  Recommendation: {result['recommendation']}")
        print(f"  {'─'*78}\n")
    
    print(f"{'='*80}\n")

if __name__ == "__main__":
    print("\n🧪 TESTING COMPLETE SITE ASSESSMENT ENGINE\n")
    test_lat, test_lon = -0.3031, 36.0800
    result = run_complete_site_assessment(test_lat, test_lon, buffer_km=10.0)
    print_comprehensive_report(result)

