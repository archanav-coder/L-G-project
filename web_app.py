"""
FastAPI Web Application for Word Document Validation
This bridges your HTML UI with your Python validation logic
"""
import os
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any
import uuid
from datetime import datetime

from fastapi import FastAPI, File, UploadFile, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

# Add src to path
import sys
sys.path.append(str(Path(__file__).parent / "src"))

from src.core.simple_word_validator import SimpleWordValidator
from src.core.word_document_validator import WordDocumentValidator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Word Document Validation System")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="web/static"), name="static")
templates = Jinja2Templates(directory="web/templates")

# Global validators
simple_validator = None
document_validator = None

# Upload directory
UPLOAD_DIR = Path("web/uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@app.on_event("startup")
async def startup_event():
    """Initialize validators on startup"""
    global simple_validator, document_validator
    try:
        simple_validator = SimpleWordValidator()
        logger.info("Simple validator initialized successfully")
        
        try:
            document_validator = WordDocumentValidator()
            logger.info("Document validator initialized successfully")
        except Exception as e:
            logger.warning(f"Document validator failed to initialize: {e}")
            document_validator = None
            
    except Exception as e:
        logger.error(f"Failed to initialize validators: {e}")
        raise

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Serve the main dashboard"""
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.post("/validate")
async def validate_document(file: UploadFile = File(...)):
    """
    This endpoint receives Word documents from your UI and validates them
    """
    try:
        # Validate file type
        if not file.filename.endswith(('.docx', '.doc')):
            raise HTTPException(status_code=400, detail="Only Word documents (.docx, .doc) are supported")
        
        # Save uploaded file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{file.filename}"
        file_path = UPLOAD_DIR / filename
        
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        logger.info(f"File uploaded: {filename}")
        
        # Choose validator (use document validator if available, else simple)
        validator = document_validator if document_validator else simple_validator
        
        # THIS IS WHERE YOUR VALIDATION LOGIC RUNS
        validation_result = validator.validate_document(str(file_path))
        
        # Prepare response for your UI
        response = {
            "type": "validation_result",
            "is_valid": validation_result["is_valid"],
            "filename": file.filename,
            "message": _create_validation_message(validation_result),
            "detailed_result": validation_result
        }
        
        logger.info(f"Validation completed for {filename}: {'VALID' if validation_result['is_valid'] else 'INVALID'}")
        
        return JSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")

def _create_validation_message(validation_result: Dict[str, Any]) -> str:
    """Create a human-readable validation message"""
    if validation_result["is_valid"]:
        checks = len(validation_result.get('checks_performed', []))
        return f"✅ DOCUMENT IS VALID - Passed {checks} validation checks"
    else:
        error_count = len(validation_result.get("errors", []))
        warning_count = len(validation_result.get("warnings", []))
        return f"❌ DOCUMENT IS INVALID - {error_count} error(s), {warning_count} warning(s)"

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "simple_validator": simple_validator is not None,
        "document_validator": document_validator is not None
    }

if __name__ == "__main__":
    print("Starting Word Document Validation Server...")
    print("Dashboard will be available at: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
