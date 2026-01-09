#!/usr/bin/env python3
"""
FastAPI Backend for BRD Generation

Provides REST API endpoints for:
- Creating BRDs from requirements
- Listing generated BRDs
- Serving BRD files (JSON, PDF, diagrams)

Usage:
    uvicorn frontend.brd_app:app --reload --port 8001
"""

import asyncio
import json
import os
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent_launcher import AutonomousBRDCreator

app = FastAPI(
    title="BRD Generation API",
    description="Generate Business Requirements Documents from high-level requirements",
    version="1.0.0"
)

# Track generation status
generation_status = {
    "running": False,
    "current_project": None,
    "started_at": None,
    "completed_at": None,
    "result": None
}


class BRDRequest(BaseModel):
    """Request model for BRD generation"""
    requirements: str
    timeout_minutes: int = 15


class BRDResponse(BaseModel):
    """Response model for BRD generation"""
    message: str
    status: str
    project_slug: Optional[str] = None


def slugify(text: str) -> str:
    """Convert text to URL-friendly slug"""
    import re
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[-\s]+', '-', text)
    return text[:50].strip('-')


def run_brd_generation(requirements: str, timeout_minutes: int):
    """Run BRD generation in background thread"""
    global generation_status

    async def generate():
        global generation_status
        try:
            os.environ["TIMEOUT_MINUTES"] = str(timeout_minutes)
            creator = AutonomousBRDCreator()
            result = await creator.create_brd(requirements)
            generation_status["result"] = result
            generation_status["completed_at"] = datetime.now().isoformat()
        except Exception as e:
            generation_status["result"] = {"success": False, "error": str(e)}
            generation_status["completed_at"] = datetime.now().isoformat()
        finally:
            generation_status["running"] = False

    asyncio.run(generate())


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the main HTML interface"""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>BRD Generation Agent</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 900px;
            margin: 50px auto;
            padding: 20px;
            background: #f5f5f5;
        }
        h1 { color: #333; }
        .container {
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        textarea {
            width: 100%;
            height: 200px;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
            resize: vertical;
        }
        button {
            background: #007bff;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
            margin-top: 15px;
        }
        button:hover { background: #0056b3; }
        button:disabled { background: #ccc; cursor: not-allowed; }
        #status {
            margin-top: 20px;
            padding: 15px;
            border-radius: 4px;
            display: none;
        }
        .success { background: #d4edda; color: #155724; }
        .error { background: #f8d7da; color: #721c24; }
        .pending { background: #fff3cd; color: #856404; }
        #brds-list {
            margin-top: 30px;
        }
        .brd-item {
            background: #f8f9fa;
            padding: 15px;
            margin: 10px 0;
            border-radius: 4px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .brd-item a {
            color: #007bff;
            text-decoration: none;
            margin-left: 15px;
        }
        .brd-item a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <h1>BRD Generation Agent</h1>
        <p>Enter high-level requirements to generate a complete Business Requirements Document.</p>

        <textarea id="requirements" placeholder="Example: Modernize the customer portal with self-service account management, real-time order tracking, and mobile-responsive design. Must integrate with existing SAP backend."></textarea>

        <button id="generate-btn" onclick="generateBRD()">Generate BRD</button>

        <div id="status"></div>

        <div id="brds-list">
            <h2>Generated BRDs</h2>
            <div id="brds-content">Loading...</div>
        </div>
    </div>

    <script>
        async function generateBRD() {
            const requirements = document.getElementById('requirements').value;
            if (!requirements.trim()) {
                alert('Please enter requirements');
                return;
            }

            const btn = document.getElementById('generate-btn');
            const status = document.getElementById('status');

            btn.disabled = true;
            btn.textContent = 'Generating...';
            status.style.display = 'block';
            status.className = 'pending';
            status.textContent = 'Starting BRD generation... This may take several minutes.';

            try {
                const response = await fetch('/create-brd', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ requirements, timeout_minutes: 15 })
                });
                const data = await response.json();

                if (data.status === 'started') {
                    pollStatus();
                } else {
                    status.className = 'error';
                    status.textContent = data.message;
                    btn.disabled = false;
                    btn.textContent = 'Generate BRD';
                }
            } catch (e) {
                status.className = 'error';
                status.textContent = 'Error: ' + e.message;
                btn.disabled = false;
                btn.textContent = 'Generate BRD';
            }
        }

        async function pollStatus() {
            const status = document.getElementById('status');
            const btn = document.getElementById('generate-btn');

            const response = await fetch('/status');
            const data = await response.json();

            if (data.running) {
                status.textContent = 'Generating BRD... Please wait.';
                setTimeout(pollStatus, 3000);
            } else {
                if (data.result && data.result.success) {
                    status.className = 'success';
                    status.textContent = 'BRD generated successfully!';
                    loadBRDs();
                } else {
                    status.className = 'error';
                    status.textContent = 'Generation failed: ' + (data.result?.error || 'Unknown error');
                }
                btn.disabled = false;
                btn.textContent = 'Generate BRD';
            }
        }

        async function loadBRDs() {
            const container = document.getElementById('brds-content');
            try {
                const response = await fetch('/brds');
                const brds = await response.json();

                if (brds.length === 0) {
                    container.innerHTML = '<p>No BRDs generated yet.</p>';
                    return;
                }

                container.innerHTML = brds.map(brd => `
                    <div class="brd-item">
                        <strong>${brd.title || brd.slug}</strong>
                        <div>
                            ${brd.has_pdf ? `<a href="/brds/${brd.slug}/brd_document.pdf" target="_blank">PDF</a>` : ''}
                            ${brd.has_json ? `<a href="/brds/${brd.slug}/brd_data.json" target="_blank">JSON</a>` : ''}
                        </div>
                    </div>
                `).join('');
            } catch (e) {
                container.innerHTML = '<p>Error loading BRDs</p>';
            }
        }

        // Load BRDs on page load
        loadBRDs();
    </script>
</body>
</html>
    """


@app.post("/create-brd", response_model=BRDResponse)
async def create_brd(request: BRDRequest):
    """Start BRD generation"""
    global generation_status

    if generation_status["running"]:
        return BRDResponse(
            message="A BRD is already being generated. Please wait.",
            status="busy"
        )

    # Start generation in background thread
    generation_status["running"] = True
    generation_status["current_project"] = slugify(request.requirements[:50])
    generation_status["started_at"] = datetime.now().isoformat()
    generation_status["completed_at"] = None
    generation_status["result"] = None

    thread = threading.Thread(
        target=run_brd_generation,
        args=(request.requirements, request.timeout_minutes)
    )
    thread.daemon = True
    thread.start()

    return BRDResponse(
        message="BRD generation started",
        status="started",
        project_slug=generation_status["current_project"]
    )


@app.get("/status")
async def get_status():
    """Get current generation status"""
    return generation_status


@app.get("/brds")
async def list_brds():
    """List all generated BRDs"""
    brds_dir = Path(__file__).parent.parent / "brds"
    if not brds_dir.exists():
        return []

    brds = []
    for project_dir in sorted(brds_dir.iterdir(), reverse=True):
        if project_dir.is_dir():
            brd_json = project_dir / "brd_data.json"
            brd_pdf = project_dir / "brd_document.pdf"

            title = project_dir.name
            if brd_json.exists():
                try:
                    data = json.loads(brd_json.read_text())
                    title = data.get("metadata", {}).get("title", project_dir.name)
                except:
                    pass

            brds.append({
                "slug": project_dir.name,
                "title": title,
                "has_json": brd_json.exists(),
                "has_pdf": brd_pdf.exists()
            })

    return brds


@app.get("/brds/{slug}/brd_data.json")
async def get_brd_json(slug: str):
    """Get BRD JSON data"""
    json_path = Path(__file__).parent.parent / "brds" / slug / "brd_data.json"
    if not json_path.exists():
        raise HTTPException(status_code=404, detail="BRD not found")
    return FileResponse(json_path, media_type="application/json")


@app.get("/brds/{slug}/brd_document.pdf")
async def get_brd_pdf(slug: str):
    """Get BRD PDF document"""
    pdf_path = Path(__file__).parent.parent / "brds" / slug / "brd_document.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(pdf_path, media_type="application/pdf")


@app.get("/brds/{slug}/diagrams/{filename}")
async def get_diagram(slug: str, filename: str):
    """Get diagram image"""
    diagram_path = Path(__file__).parent.parent / "brds" / slug / "diagrams" / filename
    if not diagram_path.exists():
        raise HTTPException(status_code=404, detail="Diagram not found")
    return FileResponse(diagram_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
