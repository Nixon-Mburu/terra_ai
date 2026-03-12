#!/usr/bin/env python3
"""Test Canva API authentication"""
import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

CANVA_CLIENT_ID = os.getenv('CANVA_CLIENT_ID')
CANVA_CLIENT_SECRET = os.getenv('CANVA_CLIENT_SECRET')

print("\n" + "="*60)
print("🔐 Canva API Authentication Test")
print("="*60)

# Check credentials
print(f"\nCredentials Check:")
print(f"  ✓ Client ID:     {CANVA_CLIENT_ID[:15]}..." if CANVA_CLIENT_ID else f"  ✗ Client ID:     NOT CONFIGURED")
print(f"  ✓ Client Secret: Present" if CANVA_CLIENT_SECRET else f"  ✗ Client Secret: NOT CONFIGURED")

if not CANVA_CLIENT_ID or not CANVA_CLIENT_SECRET:
    print("\n❌ ERROR: Canva credentials not configured in .env file")
    print("\nTo fix this:")
    print("  1. Go to https://developers.canva.com/")
    print("  2. Create a new app")
    print("  3. Copy the Client ID and Client Secret")
    print("  4. Add them to backend/.env:")
    print("     CANVA_CLIENT_ID=your_client_id")
    print("     CANVA_CLIENT_SECRET=your_client_secret")
    exit(1)

print(f"\n🔗 Attempting authentication with Canva API...")
print(f"  Endpoint: https://api.canva.com/rest/v1/oauth/token")
print(f"  Method:   POST")
print(f"  Grant:    client_credentials")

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
    
    print(f"\n📊 Response:")
    print(f"  Status Code: {response.status_code}")
    
    if response.status_code == 200:
        token_data = response.json()
        access_token = token_data.get('access_token', '')
        token_type = token_data.get('token_type', 'Bearer')
        expires_in = token_data.get('expires_in', 'N/A')
        
        print(f"\n✅ SUCCESS! Authentication successful")
        print(f"  Token Type:   {token_type}")
        print(f"  Token:        {access_token[:20]}...")
        print(f"  Expires In:   {expires_in} seconds")
        print(f"\n🎉 Your Canva credentials are valid and working!")
        
    else:
        error_msg = response.text
        try:
            error_data = response.json()
            error_msg = error_data.get('message', error_data.get('error', error_msg))
        except:
            pass
        
        print(f"\n❌ FAILED! Status: {response.status_code}")
        print(f"  Error: {error_msg}")
        
        if response.status_code == 400:
            print("\n💡 Possible causes:")
            print("  • Invalid Client ID or Client Secret")
            print("  • Credentials have expired")
            print("  • Client credentials flow not enabled for this app")
        elif response.status_code == 401:
            print("\n💡 Possible causes:")
            print("  • Invalid or expired credentials")
            print("  • Check your .env file for correct values")
        elif response.status_code == 403:
            print("\n💡 Possible causes:")
            print("  • Your Canva app doesn't have permission for client_credentials flow")
            print("  • Check Canva Developer Console for app settings")

except requests.exceptions.Timeout:
    print(f"\n❌ ERROR: Request timeout - Canva API took too long to respond")
except requests.exceptions.ConnectionError as e:
    print(f"\n❌ ERROR: Connection failed - {str(e)}")
except Exception as e:
    print(f"\n❌ ERROR: {str(e)}")

print("\n" + "="*60 + "\n")
