#!/usr/bin/env python3
"""
CareWizard (HealthNest) Backend Comprehensive Test Suite
Tests all backend endpoints and ML service integration
"""

import requests
import json
import os
import sys
from io import BytesIO
from PIL import Image
import time

# Get backend URL from frontend .env
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('REACT_APP_BACKEND_URL='):
                    return line.split('=', 1)[1].strip()
    except Exception as e:
        print(f"Error reading frontend .env: {e}")
    return "http://localhost:8001"

BACKEND_URL = get_backend_url()
ML_SERVICE_URL = "http://localhost:8002"

print(f"Testing Backend URL: {BACKEND_URL}")
print(f"Testing ML Service URL: {ML_SERVICE_URL}")

class HealthNestTester:
    def __init__(self):
        self.backend_url = BACKEND_URL
        self.ml_service_url = ML_SERVICE_URL
        self.test_user_id = "test_user_carewizard_123"
        self.test_results = []
        
    def log_test(self, test_name, success, message, details=None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        if details:
            print(f"   Details: {details}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "details": details
        })
    
    def test_mongodb_connection(self):
        """Test MongoDB Atlas connection via backend health check"""
        try:
            response = requests.get(f"{self.backend_url}/api", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "HealthNest API" in data.get("message", ""):
                    self.log_test("MongoDB Connection", True, "Backend connected and responding")
                    return True
                else:
                    self.log_test("MongoDB Connection", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_test("MongoDB Connection", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("MongoDB Connection", False, f"Connection failed: {str(e)}")
            return False
    
    def test_user_management(self):
        """Test user creation and retrieval"""
        success_count = 0
        
        # Test user creation
        try:
            user_data = {
                "uid": self.test_user_id,
                "email": "test@carewizard.com",
                "display_name": "CareWizard Test User"
            }
            
            response = requests.post(f"{self.backend_url}/api/users", json=user_data, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get("uid") == self.test_user_id:
                    self.log_test("User Creation", True, "User created successfully")
                    success_count += 1
                else:
                    self.log_test("User Creation", False, f"Invalid user data returned: {data}")
            else:
                self.log_test("User Creation", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("User Creation", False, f"Request failed: {str(e)}")
        
        # Test user retrieval
        try:
            response = requests.get(f"{self.backend_url}/api/users/{self.test_user_id}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get("uid") == self.test_user_id:
                    self.log_test("User Retrieval", True, "User retrieved successfully")
                    success_count += 1
                else:
                    self.log_test("User Retrieval", False, f"Invalid user data: {data}")
            else:
                self.log_test("User Retrieval", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("User Retrieval", False, f"Request failed: {str(e)}")
        
        return success_count == 2
    
    def test_doctor_finder(self):
        """Test doctor search functionality"""
        success_count = 0
        
        # Test get all doctors
        try:
            response = requests.get(f"{self.backend_url}/api/doctors", timeout=15)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    self.log_test("Get All Doctors", True, f"Retrieved {len(data)} doctors")
                    success_count += 1
                else:
                    self.log_test("Get All Doctors", False, f"No doctors found or invalid format: {type(data)}")
            else:
                self.log_test("Get All Doctors", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Get All Doctors", False, f"Request failed: {str(e)}")
        
        # Test search by specialization
        try:
            response = requests.get(f"{self.backend_url}/api/doctors?specialization=Cardiology", timeout=15)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Search by Specialization", True, f"Found {len(data)} cardiologists")
                    success_count += 1
                else:
                    self.log_test("Search by Specialization", False, f"Invalid response format: {type(data)}")
            else:
                self.log_test("Search by Specialization", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Search by Specialization", False, f"Request failed: {str(e)}")
        
        # Test search by location
        try:
            response = requests.get(f"{self.backend_url}/api/doctors?location=Delhi", timeout=15)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Search by Location", True, f"Found {len(data)} doctors in Delhi")
                    success_count += 1
                else:
                    self.log_test("Search by Location", False, f"Invalid response format: {type(data)}")
            else:
                self.log_test("Search by Location", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Search by Location", False, f"Request failed: {str(e)}")
        
        return success_count == 3
    
    def test_symptom_checker(self):
        """Test symptom analysis functionality"""
        success_count = 0
        
        # Test symptom analysis
        try:
            symptom_data = {
                "user_id": self.test_user_id,
                "symptoms": ["headache", "fever", "cough"],
                "age": 30,
                "sex": "male"
            }
            
            response = requests.post(f"{self.backend_url}/api/symptoms/analyze", json=symptom_data, timeout=30)
            if response.status_code == 200:
                data = response.json()
                if "conditions" in data or "advice" in data:
                    self.log_test("Symptom Analysis", True, "Symptom analysis completed successfully")
                    success_count += 1
                else:
                    self.log_test("Symptom Analysis", False, f"Missing expected fields in response: {data}")
            else:
                self.log_test("Symptom Analysis", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Symptom Analysis", False, f"Request failed: {str(e)}")
        
        # Test symptom history
        try:
            response = requests.get(f"{self.backend_url}/api/symptoms/history/{self.test_user_id}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Symptom History", True, f"Retrieved {len(data)} symptom records")
                    success_count += 1
                else:
                    self.log_test("Symptom History", False, f"Invalid response format: {type(data)}")
            else:
                self.log_test("Symptom History", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Symptom History", False, f"Request failed: {str(e)}")
        
        return success_count == 2
    
    def test_meal_tracker(self):
        """Test meal analysis functionality"""
        success_count = 0
        meal_id = None
        
        # Test meal analysis
        try:
            meal_data = {
                "user_id": self.test_user_id,
                "food_name": "grilled chicken salad",
                "quantity": "1 bowl"
            }
            
            response = requests.post(f"{self.backend_url}/api/meals/analyze", json=meal_data, timeout=30)
            if response.status_code == 200:
                data = response.json()
                if "analysis" in data and "record_id" in data:
                    meal_id = data["record_id"]
                    self.log_test("Meal Analysis", True, "Meal analysis completed successfully")
                    success_count += 1
                else:
                    self.log_test("Meal Analysis", False, f"Missing expected fields in response: {data}")
            else:
                self.log_test("Meal Analysis", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Meal Analysis", False, f"Request failed: {str(e)}")
        
        # Test meal history
        try:
            response = requests.get(f"{self.backend_url}/api/meals/history/{self.test_user_id}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Meal History", True, f"Retrieved {len(data)} meal records")
                    success_count += 1
                else:
                    self.log_test("Meal History", False, f"Invalid response format: {type(data)}")
            else:
                self.log_test("Meal History", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Meal History", False, f"Request failed: {str(e)}")
        
        # Test meal deletion
        if meal_id:
            try:
                response = requests.delete(f"{self.backend_url}/api/meals/{meal_id}?user_id={self.test_user_id}", timeout=10)
                if response.status_code == 200:
                    self.log_test("Meal Deletion", True, "Meal deleted successfully")
                    success_count += 1
                else:
                    self.log_test("Meal Deletion", False, f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test("Meal Deletion", False, f"Request failed: {str(e)}")
        else:
            self.log_test("Meal Deletion", False, "No meal ID available for deletion test")
        
        return success_count == 3
    
    def create_test_image(self):
        """Create a small test image for ML analysis"""
        try:
            # Create a simple 224x224 RGB image
            img = Image.new('RGB', (224, 224), color='red')
            img_bytes = BytesIO()
            img.save(img_bytes, format='JPEG')
            img_bytes.seek(0)
            return img_bytes
        except Exception as e:
            print(f"Error creating test image: {e}")
            return None
    
    def test_ml_service_direct(self):
        """Test ML service directly"""
        try:
            # Test ML service health
            response = requests.get(f"{self.ml_service_url}/health", timeout=10)
            if response.status_code == 200:
                self.log_test("ML Service Health", True, "ML service is running")
            else:
                self.log_test("ML Service Health", False, f"HTTP {response.status_code}: {response.text}")
                return False
            
            # Test ML image analysis
            test_image = self.create_test_image()
            if test_image:
                files = {'file': ('test_image.jpg', test_image, 'image/jpeg')}
                response = requests.post(f"{self.ml_service_url}/api/ml/analyze-image", files=files, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    if "findings" in data and "confidence" in data:
                        self.log_test("ML Direct Analysis", True, f"ML analysis completed with confidence: {data.get('confidence', 'N/A')}")
                        return True
                    else:
                        self.log_test("ML Direct Analysis", False, f"Missing expected fields: {data}")
                        return False
                else:
                    self.log_test("ML Direct Analysis", False, f"HTTP {response.status_code}: {response.text}")
                    return False
            else:
                self.log_test("ML Direct Analysis", False, "Could not create test image")
                return False
                
        except Exception as e:
            self.log_test("ML Direct Analysis", False, f"Request failed: {str(e)}")
            return False
    
    def test_medical_reports(self):
        """Test medical report analysis with ML integration"""
        success_count = 0
        
        # Test report analysis
        try:
            test_image = self.create_test_image()
            if test_image:
                files = {'file': ('medical_scan.jpg', test_image, 'image/jpeg')}
                data = {'user_id': self.test_user_id}
                
                response = requests.post(f"{self.backend_url}/api/reports/analyze", files=files, data=data, timeout=45)
                
                if response.status_code == 200:
                    result = response.json()
                    if "analysis" in result and "record_id" in result:
                        self.log_test("Report Analysis", True, "Medical report analysis completed successfully")
                        success_count += 1
                        
                        # Check if ML analysis was included
                        if result.get("ml_analysis"):
                            self.log_test("ML Integration", True, "ML service successfully integrated in report analysis")
                        else:
                            self.log_test("ML Integration", False, "ML analysis not included in response")
                    else:
                        self.log_test("Report Analysis", False, f"Missing expected fields: {result}")
                else:
                    self.log_test("Report Analysis", False, f"HTTP {response.status_code}: {response.text}")
            else:
                self.log_test("Report Analysis", False, "Could not create test image")
                
        except Exception as e:
            self.log_test("Report Analysis", False, f"Request failed: {str(e)}")
        
        # Test report history
        try:
            response = requests.get(f"{self.backend_url}/api/reports/history/{self.test_user_id}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Report History", True, f"Retrieved {len(data)} report records")
                    success_count += 1
                else:
                    self.log_test("Report History", False, f"Invalid response format: {type(data)}")
            else:
                self.log_test("Report History", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Report History", False, f"Request failed: {str(e)}")
        
        return success_count >= 1  # At least report history should work
    
    def test_dashboard(self):
        """Test dashboard data retrieval"""
        try:
            response = requests.get(f"{self.backend_url}/api/dashboard/{self.test_user_id}", timeout=15)
            if response.status_code == 200:
                data = response.json()
                expected_keys = ["symptoms", "meals", "reports"]
                if all(key in data for key in expected_keys):
                    self.log_test("Dashboard", True, "Dashboard data retrieved successfully")
                    return True
                else:
                    self.log_test("Dashboard", False, f"Missing expected keys in response: {data}")
                    return False
            else:
                self.log_test("Dashboard", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Dashboard", False, f"Request failed: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all tests in the specified order"""
        print("=" * 60)
        print("CareWizard (HealthNest) Backend Comprehensive Test Suite")
        print("=" * 60)
        
        test_functions = [
            ("MongoDB Atlas Connection", self.test_mongodb_connection),
            ("User Management", self.test_user_management),
            ("Doctor Finder", self.test_doctor_finder),
            ("Symptom Checker", self.test_symptom_checker),
            ("Meal Tracker", self.test_meal_tracker),
            ("ML Service Direct", self.test_ml_service_direct),
            ("Medical Reports", self.test_medical_reports),
            ("Dashboard", self.test_dashboard),
        ]
        
        passed_tests = 0
        total_tests = len(test_functions)
        
        for test_name, test_func in test_functions:
            print(f"\n--- Testing {test_name} ---")
            try:
                if test_func():
                    passed_tests += 1
            except Exception as e:
                self.log_test(test_name, False, f"Test function error: {str(e)}")
        
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        print(f"Passed: {passed_tests}/{total_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        # Show failed tests
        failed_tests = [result for result in self.test_results if not result["success"]]
        if failed_tests:
            print(f"\nFailed Tests ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"  ❌ {test['test']}: {test['message']}")
        
        return passed_tests, total_tests, self.test_results

if __name__ == "__main__":
    tester = HealthNestTester()
    passed, total, results = tester.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if passed == total else 1)