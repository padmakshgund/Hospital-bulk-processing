"""
Unit tests for Hospital Bulk Processing System
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock, MagicMock
import json
import csv
import io
from main import app

client = TestClient(app)


def create_test_csv(data):
    """Helper function to create CSV string from data"""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=['name', 'address', 'phone'])
    writer.writeheader()
    for row in data:
        writer.writerow(row)
    return output.getvalue().encode('utf-8')


@pytest.fixture
def mock_hospital_response():
    """Mock successful hospital creation response"""
    return {
        "id": 101,
        "name": "Test Hospital",
        "address": "123 Test St",
        "phone": "555-1234",
        "creation_batch_id": "test-batch-id",
        "active": False,
        "created_at": "2025-01-19T10:30:00Z"
    }


def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["version"] == "1.0.0"


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_bulk_upload_invalid_file_type():
    """Test bulk upload with non-CSV file"""
    files = {"file": ("test.txt", b"not a csv", "text/plain")}
    response = client.post("/hospitals/bulk", files=files)
    assert response.status_code == 400
    assert "CSV file" in response.json()["detail"]


def test_bulk_upload_invalid_csv_format():
    """Test bulk upload with invalid CSV format"""
    csv_content = b"invalid,csv,format\nrow1,row2"
    files = {"file": ("test.csv", csv_content, "text/csv")}
    response = client.post("/hospitals/bulk", files=files)
    assert response.status_code == 400


def test_bulk_upload_missing_columns():
    """Test bulk upload with missing required columns"""
    csv_content = b"wrong,columns\nvalue1,value2"
    files = {"file": ("test.csv", csv_content, "text/csv")}
    response = client.post("/hospitals/bulk", files=files)
    assert response.status_code == 400


def test_bulk_upload_empty_csv():
    """Test bulk upload with empty CSV"""
    csv_content = b"name,address,phone\n"
    files = {"file": ("test.csv", csv_content, "text/csv")}
    response = client.post("/hospitals/bulk", files=files)
    assert response.status_code == 400


def test_bulk_upload_too_many_hospitals():
    """Test bulk upload exceeding 20 hospitals limit"""
    data = [
        {"name": f"Hospital {i}", "address": f"Address {i}", "phone": f"555-{i:04d}"}
        for i in range(21)
    ]
    csv_content = create_test_csv(data)
    files = {"file": ("test.csv", csv_content, "text/csv")}
    response = client.post("/hospitals/bulk", files=files)
    assert response.status_code == 400
    assert "20" in response.json()["detail"]


@patch('main.activate_batch', new_callable=AsyncMock)
@patch('main.create_hospital', new_callable=AsyncMock)
def test_bulk_upload_success(mock_create, mock_activate, mock_hospital_response):
    """Test successful bulk upload"""
    # Setup mocks
    mock_create.return_value = mock_hospital_response
    mock_activate.return_value = True
    
    # Create test CSV
    data = [
        {"name": "Hospital 1", "address": "Address 1", "phone": "555-0001"},
        {"name": "Hospital 2", "address": "Address 2", "phone": "555-0002"}
    ]
    csv_content = create_test_csv(data)
    files = {"file": ("test.csv", csv_content, "text/csv")}
    
    # Make request
    response = client.post("/hospitals/bulk", files=files)
    
    # Verify response
    assert response.status_code == 200
    result = response.json()
    assert "batch_id" in result
    assert result["total_hospitals"] == 2
    assert result["processed_hospitals"] == 2
    assert result["failed_hospitals"] == 0
    assert result["batch_activated"] is True
    assert len(result["hospitals"]) == 2
    assert all(h["status"] == "created_and_activated" for h in result["hospitals"])


@patch('main.activate_batch', new_callable=AsyncMock)
@patch('main.create_hospital', new_callable=AsyncMock)
def test_bulk_upload_with_optional_phone(mock_create, mock_activate, mock_hospital_response):
    """Test bulk upload with optional phone field"""
    mock_create.return_value = mock_hospital_response
    mock_activate.return_value = True
    
    # CSV with missing phone
    data = [
        {"name": "Hospital 1", "address": "Address 1", "phone": ""},
        {"name": "Hospital 2", "address": "Address 2"}
    ]
    csv_content = create_test_csv(data)
    files = {"file": ("test.csv", csv_content, "text/csv")}
    
    response = client.post("/hospitals/bulk", files=files)
    
    assert response.status_code == 200
    result = response.json()
    assert result["total_hospitals"] == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

