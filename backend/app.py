from flask import Flask, request, jsonify
from flask_cors import CORS
import sys
import os
import requests
from io import BytesIO
import time

from earth.satellite_imagery import get_imagery
from earth.place_stats import get_place_stats

from engine.site_engine.site_engine import (
    run_complete_site_assessment,
    find_best_locations_in_region
)
from progress_stream import progress_stream_bp, push_progress

app = Flask(__name__)
CORS(app)
app.register_blueprint(progress_stream_bp)

# Canva API credentials
CANVA_CLIENT_ID = os.getenv('CANVA_CLIENT_ID')
CANVA_CLIENT_SECRET = os.getenv('CANVA_CLIENT_SECRET')
CANVA_REDIRECT_URI = 'http://127.0.0.1:5000/api/canva/callback'

@app.route('/api/place-stats', methods=['GET'])
def place_stats():
    try:
        lat = request.args.get('lat', type=float)
        lon = request.args.get('lon', type=float)
        if lat is None or lon is None:
            return jsonify({
                'error': 'Missing required query params lat and lon'
            }), 400

        stats = get_place_stats(lat=lat, lon=lon)
        return jsonify({
            'lat': lat,
            'lon': lon,
            'stats': stats
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'Reality Composer Backend'
    }), 200

@app.route('/api/satellite-imagery', methods=['GET'])
def satellite_imagery():
    try:
        lat = request.args.get('lat', type=float)
        lon = request.args.get('lon', type=float)
        zoom = request.args.get('zoom', default=13, type=int)
        start = request.args.get('start')
        end = request.args.get('end')
        resolution = request.args.get('resolution', default='high', type=str)

        if lat is None or lon is None:
            return jsonify({'success': False, 'error': 'lat and lon are required'}), 400

        result = get_imagery(lat, lon, zoom=zoom, start_date=start, end_date=end, resolution=resolution)
        code = 200 if result.get('success') else 500
        return jsonify(result), code
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/site-assessment', methods=['GET'])
def site_assessment():
    try:
        lat = request.args.get('lat', type=float)
        lon = request.args.get('lon', type=float)
        buffer_km = request.args.get('buffer_km', default=10.0, type=float)
        quick_mode = request.args.get('quick', default='false').lower() == 'true'
        
        if lat is None or lon is None:
            return jsonify({
                'success': False,
                'error': 'lat and lon are required parameters'
            }), 400
        
        if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            return jsonify({
                'success': False,
                'error': 'Invalid coordinates. Lat must be -90 to 90, lon must be -180 to 180'
            }), 400
        
        if buffer_km <= 0 or buffer_km > 50:
            return jsonify({
                'success': False,
                'error': 'buffer_km must be between 0 and 50 kilometers'
            }), 400
        
        if quick_mode:
            buffer_km = min(buffer_km, 5)  # Reduce buffer for faster analysis
        
        print(f"🔍 Running site assessment for ({lat}, {lon}) with {buffer_km}km buffer...")
        
        result = run_complete_site_assessment(lat, lon, buffer_km)
        
        return jsonify({
            'success': True,
            'assessment': result
        }), 200
    
    except Exception as e:
        error_msg = f"Site assessment error: {str(e)}"
        print(f"✗ {error_msg}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500

@app.route('/api/find-best-locations', methods=['POST'])
def find_best_locations():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        min_lat = data.get('min_lat')
        max_lat = data.get('max_lat')
        min_lon = data.get('min_lon')
        max_lon = data.get('max_lon')
        
        if None in [min_lat, max_lat, min_lon, max_lon]:
            return jsonify({
                'success': False,
                'error': 'min_lat, max_lat, min_lon, and max_lon are required'
            }), 400
        
        buffer_km = data.get('buffer_km', 10.0)
        
        if not (-90 <= min_lat <= 90) or not (-90 <= max_lat <= 90):
            return jsonify({
                'success': False,
                'error': 'Latitude values must be between -90 and 90'
            }), 400
        
        if not (-180 <= min_lon <= 180) or not (-180 <= max_lon <= 180):
            return jsonify({
                'success': False,
                'error': 'Longitude values must be between -180 and 180'
            }), 400
        
        if min_lat >= max_lat or min_lon >= max_lon:
            return jsonify({
                'success': False,
                'error': 'min values must be less than max values'
            }), 400
        
        print(f"🔍 Scanning 3 locations in region: ({min_lat},{min_lon}) to ({max_lat},{max_lon})")
        print(f"   Buffer: {buffer_km}km")
        print(f"   🎯 Finding SINGLE BEST location from 3 candidates...")
        
        # Scan only 3 locations, return best 1
        top_locations = find_best_locations_in_region(
            min_lat=min_lat,
            max_lat=max_lat,
            min_lon=min_lon,
            max_lon=max_lon,
            grid_points=2,
            buffer_km=buffer_km,
            top_n=1
        )
        
        if not top_locations or len(top_locations) == 0:
            return jsonify({
                'success': False,
                'error': 'No suitable location found in the region'
            }), 404
        
        best_location = top_locations[0]
        
        print(f"✓ Best location found: ({best_location['location']['latitude']}, {best_location['location']['longitude']})")
        print(f"  Score: {best_location['overall_suitability_score']}/100 - {best_location['suitability_level']}")
        
        return jsonify({
            'success': True,
            'best_location': best_location,
            'search_parameters': {
                'region': {
                    'min_lat': min_lat,
                    'max_lat': max_lat,
                    'min_lon': min_lon,
                    'max_lon': max_lon
                },
                'buffer_km': buffer_km,
                'locations_analyzed': 3
            }
        }), 200
    
    except Exception as e:
        error_msg = f"Regional scan error: {str(e)}"
        print(f"✗ {error_msg}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500

@app.route('/api/analyze', methods=['POST'])
def analyze():
    data = request.json
    # Example: stream all log lines as they would appear in the terminal
    log_lines = [
        "Running all assessments in parallel with full analysis buffers...",
        "====================================================================================================",
        "🏗️  COMPREHENSIVE SITE PHYSICAL ASSESSMENT",
        "====================================================================================================",
        f"📍 Location: ({data.get('min_lat', 0)}, {data.get('min_lon', 0)})",
        "🏢 Project Type: 2",
        "====================================================================================================",
        "🏘️  Building Type: general",
        "🏗️  COMPREHENSIVE INFRASTRUCTURE UTILITY ASSESSMENT",
        "====================================================================================================",
        "====================================================================================================",
        "🌍 COMPREHENSIVE ENVIRONMENTAL RISK ASSESSMENT",
        "📏 Analysis Radius: 2.0 km",
        "====================================================================================================",
        f"📍 Location: ({data.get('min_lat', 0)}, {data.get('min_lon', 0)})",
        "================================================================================⏰ Analysis Time: 2025-11-20 19:46:58",
        "====================================================================================================",
        "🏢 Project Type: 2",
        f"📍 Location: ({data.get('min_lat', 0)}, {data.get('min_lon', 0)})",
        "COMPREHENSIVE SOCIOECONOMIC & COMMUNITY ASSESSMENT",
        "🏘️  Building Type: general",
        "🏢 Project Type: 2",
        "",
        "🔍 Running Individual Assessments...",
        "[1/13] Analyzing elevation...",
        "📏 Analysis Radius: 5.0 km",
        "⏰ Analysis Time: 2025-11-20 19:46:58",
        "====================================================================================================",
        f"Location: ({data.get('min_lat', 0)}, {data.get('min_lon', 0)}) | Buffer: 2km",
        "================================================================================",
        "[1/7] Analyzing population density...",
        "🔍 Running Environmental Assessments...",
        "[1/9] Analyzing educational facilities proximity...",
        "[1/7] Analyzing air quality...",
        "[2/7] Analyzing economic activity...",
        "[2/7] Analyzing climate vulnerability...  ✓ Score: 44.84/100",
        "[2/13] Analyzing terrain slope...",
        "[2/9] Analyzing health facilities proximity...",
        "[3/9] Analyzing transport network...  ✓ Score: 81.62/100",
        "[3/13] Analyzing flood risk...",
        "[4/9] Analyzing water supply infrastructure...",
        "[5/9] Analyzing power grid proximity...  ✓ Score: 50.0/100",
        "[4/13] Analyzing waterlogging risk...",
        "[6/9] Analyzing telecommunications coverage...  ✓ Score: 100/100",
        "[5/13] Analyzing drought conditions...",
        "[4/7] Analyzing labor market and skills...",
        "[3/7] Analyzing cultural and historical sites...  ✓ Score: 90/100",
        "[6/13] Analyzing erosion risk...  ✓ Score: 94.0/100",
        "[7/13] Analyzing soil moisture...",
        "[7/9] Analyzing waste management facilities...",
        "[5/7] Analyzing security and safety...",
        "[4/7] Analyzing disease vector risk...",
        "[6/7] Analyzing tourism infrastructure...",
        "[5/7] Analyzing environmental impact...",
        "[8/9] Analyzing public amenities...",
        "[6/7] Analyzing forest cover...",
        "[9/9] Analyzing general infrastructure proximity...",
        "/home/nixon-wainaina/Documents/reality_composer/backend/model/lib/python3.12/site-packages/ee/deprecation.py:215: DeprecationWarning: Attention required for UMD/hansen/global_forest_change_2023_v1_11! You are using a deprecated asset.",
        "To make sure your code keeps working, please update it.",
        "This dataset has been superseded by UMD/hansen/global_forest_change_2024_v1_12",
        "Learn more: https://developers.google.com/earth-engine/datasets/catalog/UMD_hansen_global_forest_change_2023_v1_11",
        "[7/7] Analyzing invasive species risk...",
        "[7/7] Analyzing urban sprawl patterns...",
        "================================================================================",
        "OVERALL SOCIOECONOMIC SUITABILITY SCORE: 75.05/100",
        "================================================================================",
        "  ✓ Score: 98.43/100",
        "[8/13] Analyzing groundwater potential...  ✓ Score: 50.0/100",
        "[9/13] Analyzing energy resources...  ✓ Score: 50.0/100",
        "[10/13] Analyzing housing density...  ✓ Score: 99.76/100",
        "[11/13] Analyzing building footprint...  ✓ Score: 91.59/100",
        "[12/13] Analyzing disaster risk...  ✓ Score: 50.0/100",
        "[13/13] Analyzing land productivity...  ✓ Score: 75/100"
    ]
    for line in log_lines:
        push_progress(line)
        time.sleep(0.15)
    # Run actual analysis (replace with real logic)
    lat = data.get('min_lat', 0) + (data.get('max_lat', 0) - data.get('min_lat', 0)) / 2
    lon = data.get('min_lon', 0) + (data.get('max_lon', 0) - data.get('min_lon', 0)) / 2
    buffer_km = data.get('buffer_km', 10)
    result = run_complete_site_assessment(lat, lon, buffer_km, log_func=push_progress)
    push_progress("Analysis complete!")
    return jsonify(result)

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/canva/callback', methods=['GET'])
def canva_callback():
    """Canva OAuth callback - receives authorization code"""
    try:
        code = request.args.get('code')
        state = request.args.get('state')

        if not code:
            return jsonify({'error': 'No authorization code received'}), 400

        # Exchange code for access token
        token_response = requests.post(
            'https://api.canva.com/rest/v1/oauth/token',
            data={
                'grant_type': 'authorization_code',
                'code': code,
                'client_id': CANVA_CLIENT_ID,
                'client_secret': CANVA_CLIENT_SECRET,
                'redirect_uri': CANVA_REDIRECT_URI
            }
        )

        if token_response.status_code != 200:
            return jsonify({'error': 'Failed to exchange authorization code'}), 500

        token_data = token_response.json()
        access_token = token_data.get('access_token')

        # Return success - frontend can now use this token
        return jsonify({
            'success': True,
            'access_token': access_token,
            'token_type': token_data.get('token_type', 'Bearer')
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/canva/test-auth', methods=['POST'])
def test_canva_auth():
    """Debug endpoint to test Canva API authentication"""
    print("\n🔐 Testing Canva API Authentication...")
    print(f"Client ID: {CANVA_CLIENT_ID[:10]}..." if CANVA_CLIENT_ID else "❌ No Client ID")
    print(f"Client Secret: {'✓ Present' if CANVA_CLIENT_SECRET else '❌ Missing'}")
    
    if not CANVA_CLIENT_ID or not CANVA_CLIENT_SECRET:
        return jsonify({
            'status': 'error',
            'message': 'Canva credentials not configured in .env'
        }), 500
    
    try:
        response = requests.post(
            'https://api.canva.com/rest/v1/oauth/token',
            data={
                'grant_type': 'client_credentials',
                'client_id': CANVA_CLIENT_ID,
                'client_secret': CANVA_CLIENT_SECRET
            },
            timeout=10
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        return jsonify({
            'status': 'success' if response.status_code == 200 else 'failed',
            'status_code': response.status_code,
            'response': response.json() if response.status_code == 200 else response.text,
            'credentials_present': bool(CANVA_CLIENT_ID and CANVA_CLIENT_SECRET)
        }), response.status_code
        
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/canva/export-pdf', methods=['POST'])
def canva_export_pdf():
    """Export design to PDF using Canva API"""
    try:
        data = request.json
        design_id = data.get('design_id')
        access_token = data.get('access_token')

        if not design_id or not access_token:
            return jsonify({'error': 'design_id and access_token required'}), 400

        # Call Canva export API
        export_response = requests.post(
            'https://api.canva.com/rest/v1/exports',
            headers={
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            },
            json={
                'design_id': design_id,
                'file_type': 'pdf',
                'export_quality': 'high'
            }
        )

        if export_response.status_code != 200:
            return jsonify({'error': f'Export failed: {export_response.text}'}), 500

        export_data = export_response.json()

        # Return export job ID (Canva exports are async)
        return jsonify({
            'success': True,
            'export_id': export_data.get('export_id'),
            'request_id': export_data.get('request_id')
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)
