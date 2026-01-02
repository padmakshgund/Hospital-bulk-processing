# Hospital Bulk Processing System

A FastAPI-based bulk processing system that integrates with the Hospital Directory API to handle CSV uploads and process hospital records in batches.

## Features

- **Bulk CSV Upload**: Accept CSV files with hospital data (name, address, phone)
- **Batch Processing**: Process multiple hospitals with unique batch IDs
- **API Integration**: Seamless integration with Hospital Directory API
- **Automatic Activation**: Automatically activates batches after successful creation
- **Error Handling**: Comprehensive error handling and reporting
- **Validation**: CSV format validation and size constraints (max 20 hospitals)

## API Endpoints

### POST `/hospitals/bulk`

Bulk create hospitals from a CSV file.

**Request:**
- Content-Type: `multipart/form-data`
- Body: CSV file with columns: `name`, `address`, `phone` (optional)

**CSV Format:**
```csv
name,address,phone
General Hospital,123 Main St,555-1234
City Hospital,456 Oak Ave,555-5678
```

**Response:**
```json
{
  "batch_id": "550e8400-e29b-41d4-a716-446655440000",
  "total_hospitals": 2,
  "processed_hospitals": 2,
  "failed_hospitals": 0,
  "processing_time_seconds": 2.5,
  "batch_activated": true,
  "hospitals": [
    {
      "row": 1,
      "hospital_id": 101,
      "name": "General Hospital",
      "status": "created_and_activated"
    }
  ]
}
```

### GET `/health`

Health check endpoint.

### GET `/`

Root endpoint with API information.

## Installation

1. Clone the repository or navigate to the project directory.

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

### Development Server

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/docs
- Alternative Docs: http://localhost:8000/redoc

## Testing

### Using cURL

```bash
curl -X POST "http://localhost:8000/hospitals/bulk" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@hospitals.csv"
```

### Using Python requests

```python
import requests

url = "http://localhost:8000/hospitals/bulk"
files = {"file": open("hospitals.csv", "rb")}
response = requests.post(url, files=files)
print(response.json())
```

### Sample CSV File

Create a file named `hospitals.csv`:

```csv
name,address,phone
General Hospital,123 Main Street,555-0100
City Medical Center,456 Oak Avenue,555-0200
Regional Hospital,789 Pine Road,555-0300
Community Clinic,321 Elm Street,
```

## Deployment

### Using Docker

Build and run with Docker Compose:

```bash
docker-compose up --build
```

Or build and run with Docker directly:

```bash
docker build -t hospital-bulk-api .
docker run -p 8000:8000 hospital-bulk-api
```

### Deploying to Render

1. Create a new Web Service on Render
2. Connect your Git repository
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Deploy!

Alternatively, if you have `render.yaml` configured, Render will automatically use those settings.

### Environment Variables

No environment variables are required for basic functionality. The Hospital Directory API URL is hardcoded but can be made configurable if needed.

## Project Structure

```
.
├── main.py                 # Main FastAPI application
├── requirements.txt        # Python dependencies
├── test_main.py           # Unit tests
├── README.md              # This file
├── Dockerfile             # Docker configuration
├── docker-compose.yml     # Docker Compose configuration
├── render.yaml            # Render deployment configuration
├── sample_hospitals.csv   # Sample CSV file for testing
└── .gitignore            # Git ignore file
```

## Error Handling

The API handles various error scenarios:

- Invalid CSV format
- Missing required columns
- File size exceeding 20 hospitals
- Network errors when calling Hospital Directory API
- Invalid file encoding

All errors are returned with appropriate HTTP status codes and error messages.

## Technical Details

- **Framework**: FastAPI
- **Python Version**: 3.8+
- **HTTP Client**: httpx (async)
- **Data Validation**: Pydantic
- **Storage**: In-memory (no database required)

## Integration with Hospital Directory API

The system integrates with the Hospital Directory API at:
`https://hospital-directory.onrender.com`

### Endpoints Used:

- `POST /hospitals/` - Create individual hospital
- `PATCH /hospitals/batch/{batch_id}/activate` - Activate batch

## License

This project is created as part of a technical assignment.

