#!/usr/bin/env python3
"""
Simple test script to verify the Django API endpoints
Run this after starting the Django server
"""

import requests
import json

# Base URL for the API
BASE_URL = "http://localhost:8000/api/users"

def test_registration():
    """Test user registration endpoint"""
    print("Testing user registration...")
    
    # Test data for registration
    registration_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123",
        "password2": "testpass123",
        "first_name": "Test",
        "last_name": "User",
        "role": "student",
        "faculty": "engineering",
        "mobile_no": "+1234567890"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/register/", json=registration_data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 201:
            print("✅ Registration successful!")
            return response.json()
        else:
            print("❌ Registration failed!")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed! Make sure Django server is running on localhost:8000")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def test_login():
    """Test user login endpoint"""
    print("\nTesting user login...")
    
    # Test data for login
    login_data = {
        "email": "test@example.com",
        "password": "testpass123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/login/", json=login_data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            print("✅ Login successful!")
            return response.json()
        else:
            print("❌ Login failed!")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed! Make sure Django server is running on localhost:8000")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def test_invalid_registration():
    """Test registration with invalid data"""
    print("\nTesting invalid registration...")
    
    # Test data with missing required fields
    invalid_data = {
        "username": "testuser2",
        "email": "invalid-email",  # Invalid email
        "password": "123",  # Too short password
        "password2": "456"  # Mismatched password
    }
    
    try:
        response = requests.post(f"{BASE_URL}/register/", json=invalid_data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 400:
            print("✅ Invalid registration properly rejected!")
        else:
            print("❌ Invalid registration should have been rejected!")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed! Make sure Django server is running on localhost:8000")
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Run all tests"""
    print("🚀 Starting API Tests...")
    print("=" * 50)
    
    # Test registration
    registration_result = test_registration()
    
    # Test login (only if registration was successful)
    if registration_result:
        test_login()
    
    # Test invalid registration
    test_invalid_registration()
    
    print("\n" + "=" * 50)
    print("🏁 API Tests completed!")

if __name__ == "__main__":
    main()
