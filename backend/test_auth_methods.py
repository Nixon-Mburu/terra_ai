#!/usr/bin/env python3
"""
Test different Canva authentication methods
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

CANVA_CLIENT_ID = os.getenv('CANVA_CLIENT_ID')
CANVA_CLIENT_SECRET = os.getenv('CANVA_CLIENT_SECRET')

print("\n" + "="*70)
print("🔐 Testing Alternative Canva Authentication Methods")
print("="*70)

methods = [
    {
        'name': 'Client Credentials',
        'endpoint': 'https://api.canva.com/rest/v1/oauth/token',
        'data': {
            'grant_type': 'client_credentials',
            'client_id': CANVA_CLIENT_ID,
            'client_secret': CANVA_CLIENT_SECRET
        }
    },
    {
        'name': 'Authorization Code (Test)',
        'endpoint': 'https://api.canva.com/rest/v1/oauth/token',
        'data': {
            'grant_type': 'authorization_code',
            'code': 'test_code',
            'client_id': CANVA_CLIENT_ID,
            'client_secret': CANVA_CLIENT_SECRET,
            'redirect_uri': 'http://127.0.0.1:5000/api/canva/callback'
        }
    }
]

for method in methods:
    print(f"\n🔗 Testing: {method['name']}")
    print(f"   Endpoint: {method['endpoint']}")
    
    try:
        response = requests.post(
            method['endpoint'],
            data=method['data'],
            timeout=5
        )
        
        print(f"   Status: {response.status_code}")
        
        try:
            data = response.json()
            if 'error' in data:
                print(f"   Error: {data['error']}")
                if 'error_description' in data:
                    print(f"   Details: {data['error_description']}")
            elif 'access_token' in data:
                print(f"   ✅ SUCCESS!")
                print(f"   Token Type: {data.get('token_type')}")
            else:
                print(f"   Response: {data}")
        except:
            print(f"   Response: {response.text[:200]}")
            
    except Exception as e:
        print(f"   Error: {str(e)}")

print("\n" + "="*70)
print("\n💡 Canva Authentication Recommendation:")
print("\nBased on your setup, you likely need to use the Authorization Code flow")
print("(OAuth 2.0 User Authentication) instead of Client Credentials flow.")
print("\nSteps:")
print("  1. User clicks 'Generate PDF'")
print("  2. Redirect to: https://www.canva.com/api/oauth/authorize")
print("     with params: client_id, redirect_uri, response_type=code, scope")
print("  3. User authorizes")
print("  4. Canva redirects to callback with authorization code")
print("  5. Exchange code for access token using your credentials")
print("  6. Use token to create designs and export PDFs")
print("\n" + "="*70 + "\n")
