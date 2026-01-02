"""
Hospital Bulk Processing System
A FastAPI application for bulk processing hospital records from CSV files.
"""
import uuid
import csv
import io
import time
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import httpx

app = FastAPI(
    title="Hospital Bulk Processing System",
    description="Bulk processing API for hospital records from CSV files",
    version="1.0.0"
)

# Hospital Directory API base URL
HOSPITAL_API_BASE_URL = "https://hospital-directory.onrender.com"


class HospitalRequest(BaseModel):
    """Model for creating a hospital via API"""
    name: str
    address: str
    phone: Optional[str] = None
    creation_batch_id: str


class HospitalResponse(BaseModel):
    """Model for hospital in processing result"""
    row: int
    hospital_id: Optional[int] = None
    name: str
    status: str
    error: Optional[str] = None


class BulkProcessingResponse(BaseModel):
    """Model for bulk processing response"""
    batch_id: str
    total_hospitals: int
    processed_hospitals: int
    failed_hospitals: int
    processing_time_seconds: float
    batch_activated: bool
    hospitals: List[HospitalResponse]


async def create_hospital(hospital_data: HospitalRequest) -> dict:
    """
    Create a single hospital via the Hospital Directory API.
    
    Args:
        hospital_data: Hospital request data with batch ID
        
    Returns:
        Response data from the API
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{HOSPITAL_API_BASE_URL}/hospitals/",
            json=hospital_data.dict()
        )
        response.raise_for_status()
        return response.json()


async def activate_batch(batch_id: str) -> bool:
    """
    Activate all hospitals in a batch.
    
    Args:
        batch_id: UUID of the batch to activate
        
    Returns:
        True if activation was successful
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.patch(
            f"{HOSPITAL_API_BASE_URL}/hospitals/batch/{batch_id}/activate"
        )
        return response.status_code == 200


def parse_csv(csv_content: bytes) -> List[dict]:
    """
    Parse CSV content and validate format.
    
    Args:
        csv_content: Raw CSV file bytes
        
    Returns:
        List of dictionaries with hospital data
        
    Raises:
        HTTPException: If CSV format is invalid
    """
    try:
        # Decode bytes to string
        csv_string = csv_content.decode('utf-8')
        
        # Parse CSV
        csv_reader = csv.DictReader(io.StringIO(csv_string))
        
        hospitals = []
        for row_num, row in enumerate(csv_reader, start=1):
            # Validate required columns
            if 'name' not in row or 'address' not in row:
                raise HTTPException(
                    status_code=400,
                    detail=f"Row {row_num}: Missing required columns. Expected: name, address, phone (optional)"
                )
            
            # Skip empty rows
            if not row.get('name', '').strip() or not row.get('address', '').strip():
                continue
            
            hospitals.append({
                'row': row_num,
                'name': row['name'].strip(),
                'address': row['address'].strip(),
                'phone': row.get('phone', '').strip() if row.get('phone') else None
            })
        
        if not hospitals:
            raise HTTPException(
                status_code=400,
                detail="CSV file contains no valid hospital records"
            )
        
        return hospitals
        
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid file encoding. Please use UTF-8 encoded CSV file"
        )
    except csv.Error as e:
        raise HTTPException(
            status_code=400,
            detail=f"CSV parsing error: {str(e)}"
        )


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Hospital Bulk Processing System API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.post("/hospitals/bulk", response_model=BulkProcessingResponse)
async def bulk_create_hospitals(file: UploadFile = File(...)):
    """
    Bulk create hospitals from a CSV file.
    
    Args:
        file: CSV file with hospital data (name, address, phone)
        
    Returns:
        BulkProcessingResponse with processing results
    """
    start_time = time.time()
    
    # Generate unique batch ID
    batch_id = str(uuid.uuid4())
    
    # Read and validate file
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="File must be a CSV file"
        )
    
    try:
        csv_content = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error reading file: {str(e)}"
        )
    
    # Parse CSV
    hospitals_data = parse_csv(csv_content)
    
    # Validate maximum size constraint
    if len(hospitals_data) > 20:
        raise HTTPException(
            status_code=400,
            detail=f"CSV contains {len(hospitals_data)} hospitals. Maximum allowed is 20."
        )
    
    # Process hospitals
    processed_hospitals = []
    failed_hospitals = 0
    
    for hospital_data in hospitals_data:
        hospital_response = HospitalResponse(
            row=hospital_data['row'],
            name=hospital_data['name'],
            status="failed"
        )
        
        try:
            # Create hospital via API
            hospital_request = HospitalRequest(
                name=hospital_data['name'],
                address=hospital_data['address'],
                phone=hospital_data['phone'],
                creation_batch_id=batch_id
            )
            
            created_hospital = await create_hospital(hospital_request)
            hospital_response.hospital_id = created_hospital.get('id')
            hospital_response.status = "created"
            
        except httpx.HTTPStatusError as e:
            failed_hospitals += 1
            hospital_response.status = "failed"
            hospital_response.error = f"HTTP {e.response.status_code}: {str(e)}"
        except Exception as e:
            failed_hospitals += 1
            hospital_response.status = "failed"
            hospital_response.error = str(e)
        
        processed_hospitals.append(hospital_response)
    
    # Activate batch if all hospitals were created successfully
    batch_activated = False
    if failed_hospitals == 0:
        try:
            batch_activated = await activate_batch(batch_id)
            if batch_activated:
                # Update status for all successfully created hospitals
                for hospital in processed_hospitals:
                    if hospital.status == "created":
                        hospital.status = "created_and_activated"
        except Exception as e:
            # Log error but don't fail the request
            print(f"Warning: Failed to activate batch {batch_id}: {str(e)}")
    
    # Calculate processing time
    processing_time = time.time() - start_time
    
    # Prepare response
    response = BulkProcessingResponse(
        batch_id=batch_id,
        total_hospitals=len(hospitals_data),
        processed_hospitals=len(processed_hospitals) - failed_hospitals,
        failed_hospitals=failed_hospitals,
        processing_time_seconds=round(processing_time, 2),
        batch_activated=batch_activated,
        hospitals=processed_hospitals
    )
    
    return response


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

