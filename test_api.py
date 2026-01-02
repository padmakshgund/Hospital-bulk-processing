"""
Simple script to test the Hospital Bulk Processing API
"""
import requests
import json

API_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("Testing health endpoint...")
    response = requests.get(f"{API_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_root():
    """Test root endpoint"""
    print("Testing root endpoint...")
    response = requests.get(f"{API_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_bulk_upload():
    """Test bulk upload with sample CSV"""
    print("Testing bulk upload endpoint...")
    
    # Prepare CSV file
    csv_content = """name,address,phone
General Hospital,123 Main Street,555-0100
City Medical Center,456 Oak Avenue,555-0200
Regional Hospital,789 Pine Road,555-0300"""
    
    files = {
        'file': ('hospitals.csv', csv_content.encode('utf-8'), 'text/csv')
    }
    
    try:
        response = requests.post(f"{API_URL}/hospitals/bulk", files=files)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Batch ID: {result['batch_id']}")
            print(f"Total Hospitals: {result['total_hospitals']}")
            print(f"Processed: {result['processed_hospitals']}")
            print(f"Failed: {result['failed_hospitals']}")
            print(f"Processing Time: {result['processing_time_seconds']}s")
            print(f"Batch Activated: {result['batch_activated']}")
            print(f"\nHospitals:")
            for hospital in result['hospitals']:
                print(f"  - Row {hospital['row']}: {hospital['name']} ({hospital['status']})")
        else:
            print(f"Error: {response.json()}")
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API. Make sure the server is running on http://localhost:8000")
    except Exception as e:
        print(f"Error: {str(e)}")
    
    print()

if __name__ == "__main__":
    print("=" * 60)
    print("Hospital Bulk Processing API - Test Script")
    print("=" * 60)
    print()
    
    test_health()
    test_root()
    test_bulk_upload()
    
    print("=" * 60)
    print("Testing complete!")
    print("=" * 60)

