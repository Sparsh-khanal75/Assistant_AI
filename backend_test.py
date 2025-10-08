#!/usr/bin/env python3

import requests
import sys
import json
import time
from datetime import datetime

class MSMEInventoryTester:
    def __init__(self, base_url="https://biztrack-msme.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.created_products = []

    def log_test(self, name, success, details="", response_data=None):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            status = "✅ PASS"
        else:
            status = "❌ FAIL"
        
        result = {
            "test_name": name,
            "status": "PASS" if success else "FAIL",
            "details": details,
            "response_data": response_data
        }
        self.test_results.append(result)
        print(f"{status} - {name}: {details}")

    def make_request(self, method, endpoint, data=None, params=None):
        """Make HTTP request with proper headers"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, params=params, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)
            
            return response
        except requests.exceptions.RequestException as e:
            print(f"Request error: {e}")
            return None

    def test_user_registration(self):
        """Test user registration"""
        test_data = {
            "email": "test@msme.com",
            "name": "Test User",
            "business_name": "Test MSME",
            "password": "testpass123"
        }
        
        response = self.make_request('POST', 'auth/register', test_data)
        
        if response and response.status_code == 200:
            data = response.json()
            self.log_test("User Registration", True, f"User created with ID: {data.get('id')}", data)
            return True
        elif response and response.status_code == 400 and "already registered" in response.text:
            self.log_test("User Registration", True, "User already exists (expected)", {"message": "User exists"})
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("User Registration", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_user_login(self):
        """Test user login and get token"""
        login_data = {
            "email": "test@msme.com",
            "password": "testpass123"
        }
        
        response = self.make_request('POST', 'auth/login', login_data)
        
        if response and response.status_code == 200:
            data = response.json()
            self.token = data.get('access_token')
            self.user_id = data.get('user', {}).get('id')
            self.log_test("User Login", True, f"Login successful, token received", {"user_id": self.user_id})
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("User Login", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_get_profile(self):
        """Test getting user profile"""
        response = self.make_request('GET', 'auth/profile')
        
        if response and response.status_code == 200:
            data = response.json()
            expected_fields = ['id', 'email', 'name', 'business_name']
            has_all_fields = all(field in data for field in expected_fields)
            self.log_test("Get Profile", has_all_fields, f"Profile data: {data}", data)
            return has_all_fields
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Get Profile", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_create_product(self):
        """Test creating a product"""
        product_data = {
            "name": "Test Widget",
            "sku": "TW001",
            "category": "Electronics",
            "quantity": 50,
            "reorder_level": 10,
            "price": 29.99
        }
        
        response = self.make_request('POST', 'inventory', product_data)
        
        if response and response.status_code == 200:
            data = response.json()
            product_id = data.get('id')
            self.created_products.append(product_id)
            self.log_test("Create Product", True, f"Product created with ID: {product_id}", data)
            return product_id
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Create Product", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return None

    def test_get_inventory(self):
        """Test getting inventory list"""
        response = self.make_request('GET', 'inventory')
        
        if response and response.status_code == 200:
            data = response.json()
            self.log_test("Get Inventory", True, f"Retrieved {len(data)} products", {"product_count": len(data)})
            return data
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Get Inventory", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return []

    def test_update_product(self, product_id):
        """Test updating a product"""
        if not product_id:
            self.log_test("Update Product", False, "No product ID provided")
            return False
            
        update_data = {
            "name": "Updated Test Widget",
            "sku": "TW001-UPDATED",
            "category": "Electronics",
            "quantity": 75,
            "reorder_level": 15,
            "price": 34.99
        }
        
        response = self.make_request('PUT', f'inventory/{product_id}', update_data)
        
        if response and response.status_code == 200:
            data = response.json()
            self.log_test("Update Product", True, f"Product updated successfully", data)
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Update Product", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_low_stock_alerts(self):
        """Test low stock alerts"""
        response = self.make_request('GET', 'inventory/alerts')
        
        if response and response.status_code == 200:
            data = response.json()
            alert_count = data.get('count', 0)
            self.log_test("Low Stock Alerts", True, f"Found {alert_count} low stock alerts", data)
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Low Stock Alerts", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_create_transaction(self, product_id):
        """Test creating a transaction"""
        if not product_id:
            self.log_test("Create Transaction", False, "No product ID provided")
            return False
            
        transaction_data = {
            "product_id": product_id,
            "type": "sale",
            "quantity": 5
        }
        
        response = self.make_request('POST', 'transactions', transaction_data)
        
        if response and response.status_code == 200:
            data = response.json()
            self.log_test("Create Transaction", True, f"Transaction created: {data.get('type')} of {data.get('quantity')} units", data)
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Create Transaction", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_get_transactions(self):
        """Test getting transactions"""
        response = self.make_request('GET', 'transactions')
        
        if response and response.status_code == 200:
            data = response.json()
            self.log_test("Get Transactions", True, f"Retrieved {len(data)} transactions", {"transaction_count": len(data)})
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Get Transactions", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        response = self.make_request('GET', 'dashboard/stats')
        
        if response and response.status_code == 200:
            data = response.json()
            expected_fields = ['total_products', 'inventory_value', 'low_stock_alerts', 'total_sales']
            has_all_fields = all(field in data for field in expected_fields)
            self.log_test("Dashboard Stats", has_all_fields, f"Stats: {data}", data)
            return has_all_fields
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Dashboard Stats", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_create_review(self, product_id):
        """Test creating a product review"""
        if not product_id:
            self.log_test("Create Review", False, "No product ID provided")
            return False
            
        review_data = {
            "product_id": product_id,
            "rating": 4,
            "comment": "Great product, works as expected!"
        }
        
        response = self.make_request('POST', 'reviews', review_data)
        
        if response and response.status_code == 200:
            data = response.json()
            self.log_test("Create Review", True, f"Review created with rating {data.get('rating')}/5", data)
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Create Review", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_get_reviews(self, product_id):
        """Test getting product reviews"""
        if not product_id:
            self.log_test("Get Reviews", False, "No product ID provided")
            return False
            
        response = self.make_request('GET', f'reviews/{product_id}')
        
        if response and response.status_code == 200:
            data = response.json()
            self.log_test("Get Reviews", True, f"Retrieved {len(data)} reviews", {"review_count": len(data)})
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Get Reviews", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_risk_assessment(self, product_id):
        """Test AI-powered risk assessment"""
        if not product_id:
            self.log_test("Risk Assessment", False, "No product ID provided")
            return False
            
        response = self.make_request('POST', 'risk/assess', params={'product_id': product_id})
        
        if response and response.status_code == 200:
            data = response.json()
            risk_score = data.get('risk_score')
            if risk_score is not None and 0 <= risk_score <= 10:
                self.log_test("Risk Assessment", True, f"Risk score: {risk_score}/10, Analysis: {data.get('analysis', '')[:50]}...", data)
                return True
            else:
                self.log_test("Risk Assessment", False, f"Invalid risk score: {risk_score}")
                return False
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Risk Assessment", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_sales_forecast(self, product_id):
        """Test AI-powered sales forecast"""
        if not product_id:
            self.log_test("Sales Forecast", False, "No product ID provided")
            return False
            
        print("⏳ Generating AI sales forecast (this may take a few seconds)...")
        response = self.make_request('POST', 'sales/forecast', params={'product_id': product_id})
        
        if response and response.status_code == 200:
            data = response.json()
            predicted_sales = data.get('predicted_sales')
            insights = data.get('insights', '')
            if predicted_sales is not None:
                self.log_test("Sales Forecast", True, f"Predicted sales: {predicted_sales} units, Insights: {insights[:50]}...", data)
                return True
            else:
                self.log_test("Sales Forecast", False, f"No predicted sales in response")
                return False
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Sales Forecast", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_recommendations(self):
        """Test AI-powered recommendations"""
        print("⏳ Generating AI recommendations (this may take a few seconds)...")
        response = self.make_request('GET', 'recommendations')
        
        if response and response.status_code == 200:
            data = response.json()
            recommendations = data.get('recommendations', [])
            if recommendations:
                self.log_test("AI Recommendations", True, f"Received {len(recommendations)} recommendations", data)
                return True
            else:
                self.log_test("AI Recommendations", False, "No recommendations received")
                return False
        else:
            error_msg = response.text if response else "No response"
            self.log_test("AI Recommendations", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_delete_product(self, product_id):
        """Test deleting a product"""
        if not product_id:
            self.log_test("Delete Product", False, "No product ID provided")
            return False
            
        response = self.make_request('DELETE', f'inventory/{product_id}')
        
        if response and response.status_code == 200:
            self.log_test("Delete Product", True, "Product deleted successfully")
            return True
        else:
            error_msg = response.text if response else "No response"
            self.log_test("Delete Product", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def run_all_tests(self):
        """Run comprehensive test suite"""
        print("🚀 Starting MSME Inventory Management System API Tests")
        print(f"🔗 Testing API at: {self.api_url}")
        print("=" * 60)
        
        # Authentication Tests
        print("\n📋 AUTHENTICATION TESTS")
        if not self.test_user_registration():
            print("❌ Registration failed, stopping tests")
            return False
            
        if not self.test_user_login():
            print("❌ Login failed, stopping tests")
            return False
            
        self.test_get_profile()
        
        # Inventory Management Tests
        print("\n📦 INVENTORY MANAGEMENT TESTS")
        product_id = self.test_create_product()
        self.test_get_inventory()
        
        if product_id:
            self.test_update_product(product_id)
            self.test_create_transaction(product_id)
        
        self.test_get_transactions()
        self.test_low_stock_alerts()
        
        # Dashboard Tests
        print("\n📊 DASHBOARD TESTS")
        self.test_dashboard_stats()
        
        # Review System Tests
        print("\n⭐ REVIEW SYSTEM TESTS")
        if product_id:
            self.test_create_review(product_id)
            self.test_get_reviews(product_id)
        
        # AI-Powered Features Tests
        print("\n🤖 AI-POWERED FEATURES TESTS")
        if product_id:
            self.test_risk_assessment(product_id)
            self.test_sales_forecast(product_id)
        
        self.test_recommendations()
        
        # Cleanup Tests
        print("\n🧹 CLEANUP TESTS")
        for pid in self.created_products:
            self.test_delete_product(pid)
        
        # Print Summary
        print("\n" + "=" * 60)
        print(f"📊 TEST SUMMARY")
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    tester = MSMEInventoryTester()
    
    try:
        success = tester.run_all_tests()
        
        # Save detailed results
        results = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": tester.tests_run,
            "passed_tests": tester.tests_passed,
            "failed_tests": tester.tests_run - tester.tests_passed,
            "success_rate": round((tester.tests_passed/tester.tests_run*100), 1) if tester.tests_run > 0 else 0,
            "test_details": tester.test_results
        }
        
        with open('/app/backend_test_results.json', 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n💾 Detailed results saved to: /app/backend_test_results.json")
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())