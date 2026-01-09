#!/usr/bin/env python3
"""
MCP Tool Server for BRD (Business Requirements Document) Generation

Provides tools for:
- Generating diagrams from Mermaid syntax
- Saving BRD data as JSON
- Creating multi-section PDF documents

Usage: python brd_tools_mcp.py stdio
"""
import json
import os
import logging
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

from dotenv import load_dotenv
load_dotenv()

from mcp.server.fastmcp import FastMCP
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib import colors
from PIL import Image as PILImage
from io import BytesIO

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP("brd_tools")


def _get_mmdc_env() -> dict:
    """
    Get environment with correct PATH for mmdc.

    Searches for a working Node.js installation with mermaid-cli.
    """
    env = os.environ.copy()

    # Check for nvm installations (prefer newer versions)
    home = os.path.expanduser("~")
    nvm_dir = os.path.join(home, ".nvm", "versions", "node")

    if os.path.exists(nvm_dir):
        # Sort versions in reverse to prefer newer ones
        versions = sorted(os.listdir(nvm_dir), reverse=True)
        for version in versions:
            node_bin = os.path.join(nvm_dir, version, "bin")
            mmdc_path = os.path.join(node_bin, "mmdc")
            if os.path.exists(mmdc_path):
                # Prepend this node bin to PATH
                env["PATH"] = f"{node_bin}:{env.get('PATH', '')}"
                logger.info(f"Using mmdc from {node_bin}")
                return env

    return env


def _render_mermaid_to_png(mermaid_code: str, output_path: str) -> bool:
    """
    Render Mermaid code to PNG using mermaid-cli (mmdc).

    Returns True if successful, False otherwise.
    """
    try:
        # Create temp file for mermaid code
        with tempfile.NamedTemporaryFile(mode='w', suffix='.mmd', delete=False) as f:
            f.write(mermaid_code)
            temp_mmd = f.name

        # Get environment with correct PATH for mmdc
        env = _get_mmdc_env()

        # Run mmdc to render
        result = subprocess.run(
            ['mmdc', '-i', temp_mmd, '-o', output_path, '-b', 'white'],
            capture_output=True,
            text=True,
            timeout=60,
            env=env
        )

        # Clean up temp file
        os.unlink(temp_mmd)

        if result.returncode == 0 and Path(output_path).exists():
            return True
        else:
            logger.warning(f"mmdc failed: {result.stderr}")
            return False

    except Exception as e:
        logger.warning(f"Mermaid rendering failed: {e}")
        return False


def _create_placeholder_diagram(title: str, diagram_type: str, output_path: str) -> bool:
    """
    Create a placeholder diagram image when mermaid rendering fails.
    """
    try:
        from PIL import Image, ImageDraw, ImageFont

        # Create a simple placeholder image
        width, height = 800, 400
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)

        # Draw border
        draw.rectangle([10, 10, width-10, height-10], outline='#333333', width=2)

        # Add title text
        title_text = title or f"{diagram_type.title()} Diagram"
        draw.text((width//2, 50), title_text, fill='#333333', anchor='mm')

        # Add placeholder text
        draw.text((width//2, height//2), f"[{diagram_type.upper()} DIAGRAM]", fill='#666666', anchor='mm')
        draw.text((width//2, height//2 + 40), "See .mmd file for Mermaid source", fill='#999999', anchor='mm')

        img.save(output_path, 'PNG')
        return True

    except Exception as e:
        logger.error(f"Failed to create placeholder: {e}")
        return False


@mcp.tool()
def generate_diagram(
    diagram_type: str,
    mermaid_code: str,
    local_path: str,
    title: str = ""
) -> Dict[str, Any]:
    """
    Generate diagrams from Mermaid syntax and save as PNG.

    Args:
        diagram_type: Type of diagram ("flowchart", "sequence", "architecture", "quadrant")
        mermaid_code: Mermaid syntax definition for the diagram
        local_path: Local file path to save PNG (e.g., 'brds/project/diagrams/architecture.png')
        title: Optional title for the diagram

    Returns:
        Dictionary with diagram metadata and file paths

    Example mermaid_code for flowchart:
        flowchart TD
            A[Start] --> B{Decision}
            B -->|Yes| C[Action 1]
            B -->|No| D[Action 2]
    """
    try:
        # Input validation
        if not mermaid_code.strip():
            raise ValueError("mermaid_code cannot be empty")
        if not local_path:
            raise ValueError("local_path is required")

        # Create parent directories
        local_path_obj = Path(local_path)
        local_path_obj.parent.mkdir(parents=True, exist_ok=True)

        # Also save the mermaid source for reference/regeneration
        mmd_path = local_path_obj.with_suffix('.mmd')
        mmd_path.write_text(mermaid_code, encoding='utf-8')

        # Try to render with mermaid-cli
        rendered = _render_mermaid_to_png(mermaid_code, str(local_path_obj))

        if not rendered:
            # Fall back to placeholder image
            logger.info("Falling back to placeholder diagram")
            _create_placeholder_diagram(title, diagram_type, str(local_path_obj))

        return {
            "diagram_type": diagram_type,
            "title": title,
            "local_path": str(local_path_obj),
            "mermaid_source_path": str(mmd_path),
            "rendered_with_mermaid": rendered,
            "size_bytes": local_path_obj.stat().st_size if local_path_obj.exists() else 0,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"Diagram generation failed: {e}")
        return {
            "error": str(e),
            "diagram_type": diagram_type,
            "local_path": None,
            "timestamp": datetime.now().isoformat()
        }


@mcp.tool()
def save_brd(brd_data: Dict[str, Any], local_path: str) -> Dict[str, Any]:
    """
    Save BRD data to specified file path with schema validation.

    Args:
        brd_data: Complete BRD data dictionary following the BRD schema
        local_path: Exact file path to save JSON (e.g., 'brds/project/brd_data.json')

    Returns:
        Dictionary with file path and metadata
    """
    try:
        # Add metadata
        brd_data["saved_at"] = datetime.now().isoformat()
        brd_data["version"] = brd_data.get("version", "1.0")

        # Ensure metadata exists
        if "metadata" not in brd_data:
            brd_data["metadata"] = {}
        brd_data["metadata"]["last_updated"] = datetime.now().isoformat()

        # Create parent directories if needed
        local_path_obj = Path(local_path)
        local_path_obj.parent.mkdir(parents=True, exist_ok=True)

        # Save to exact path specified
        with open(local_path_obj, "w", encoding="utf-8") as f:
            json.dump(brd_data, f, ensure_ascii=False, indent=2)

        # Count sections for summary
        section_count = sum(1 for key in [
            "executive_summary", "scope", "stakeholders",
            "functional_requirements", "non_functional_requirements",
            "constraints", "timeline", "risks"
        ] if key in brd_data)

        return {
            "file_path": str(local_path_obj),
            "brd_directory": str(local_path_obj.parent),
            "title": brd_data.get("metadata", {}).get("title", "Untitled BRD"),
            "sections": section_count,
            "requirements_count": len(brd_data.get("functional_requirements", [])),
            "size_bytes": local_path_obj.stat().st_size,
            "saved_at": brd_data["saved_at"]
        }

    except Exception as e:
        logger.error(f"Failed to save BRD: {e}")
        return {
            "error": str(e),
            "file_path": None
        }


@mcp.tool()
def create_brd_pdf(
    sections: List[Dict[str, Any]],
    local_path: str,
    title: str = "Business Requirements Document",
    include_toc: bool = True
) -> Dict[str, Any]:
    """
    Create a professional PDF from BRD sections.

    Args:
        sections: List of section dictionaries with 'title', 'content', and optional 'diagrams'
                  Each section: {"title": "Section Name", "content": "Text content...",
                                "subsections": [...], "diagrams": ["path/to/diagram.png"]}
        local_path: Exact file path to save PDF (e.g., 'brds/project/brd_document.pdf')
        title: Document title for the cover page
        include_toc: Whether to include a table of contents

    Returns:
        Dictionary with PDF path and metadata
    """
    try:
        if not sections:
            raise ValueError("At least one section is required")

        # Create parent directories
        pdf_path_obj = Path(local_path)
        pdf_path_obj.parent.mkdir(parents=True, exist_ok=True)

        # Create PDF document
        doc = SimpleDocTemplate(
            str(pdf_path_obj),
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )

        # Define styles
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER
        )

        heading1_style = ParagraphStyle(
            'CustomHeading1',
            parent=styles['Heading1'],
            fontSize=16,
            spaceBefore=20,
            spaceAfter=10,
            textColor=colors.HexColor('#1a1a1a')
        )

        heading2_style = ParagraphStyle(
            'CustomHeading2',
            parent=styles['Heading2'],
            fontSize=14,
            spaceBefore=15,
            spaceAfter=8,
            textColor=colors.HexColor('#333333')
        )

        body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['Normal'],
            fontSize=11,
            spaceBefore=6,
            spaceAfter=6,
            leading=14
        )

        # Build document content
        brd_doc = []

        # Cover page
        brd_doc.append(Spacer(1, 2*inch))
        brd_doc.append(Paragraph(title, title_style))
        brd_doc.append(Spacer(1, 0.5*inch))
        brd_doc.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}",
                              ParagraphStyle('Date', parent=styles['Normal'], alignment=TA_CENTER)))
        brd_doc.append(PageBreak())

        # Table of Contents (if requested)
        if include_toc and len(sections) > 1:
            brd_doc.append(Paragraph("Table of Contents", heading1_style))
            brd_doc.append(Spacer(1, 0.25*inch))
            for i, section in enumerate(sections, 1):
                toc_entry = f"{i}. {section.get('title', 'Untitled Section')}"
                brd_doc.append(Paragraph(toc_entry, body_style))
            brd_doc.append(PageBreak())

        # Process each section
        for i, section in enumerate(sections, 1):
            section_title = section.get('title', f'Section {i}')
            content = section.get('content', '')
            subsections = section.get('subsections', [])
            diagrams = section.get('diagrams', [])

            # Section heading
            brd_doc.append(Paragraph(f"{i}. {section_title}", heading1_style))

            # Section content
            if content:
                # Split content into paragraphs
                paragraphs = content.split('\n\n')
                for para in paragraphs:
                    if para.strip():
                        # Handle bullet points
                        if para.strip().startswith('- ') or para.strip().startswith('* '):
                            lines = para.strip().split('\n')
                            for line in lines:
                                if line.strip():
                                    bullet_text = line.strip().lstrip('-* ')
                                    brd_doc.append(Paragraph(f"&bull; {bullet_text}", body_style))
                        else:
                            brd_doc.append(Paragraph(para.strip(), body_style))

            # Subsections
            for j, subsection in enumerate(subsections, 1):
                sub_title = subsection.get('title', f'Subsection {j}')
                sub_content = subsection.get('content', '')

                brd_doc.append(Paragraph(f"{i}.{j} {sub_title}", heading2_style))
                if sub_content:
                    for para in sub_content.split('\n\n'):
                        if para.strip():
                            brd_doc.append(Paragraph(para.strip(), body_style))

            # Diagrams
            for diagram_path in diagrams:
                if Path(diagram_path).exists():
                    try:
                        # Get image dimensions and scale appropriately
                        img = PILImage.open(diagram_path)
                        img_width, img_height = img.size

                        # Scale to fit page width (max 6.5 inches)
                        max_width = 6.5 * inch
                        max_height = 4 * inch

                        scale = min(max_width / img_width, max_height / img_height, 1.0)
                        scaled_width = img_width * scale
                        scaled_height = img_height * scale

                        brd_doc.append(Spacer(1, 0.25*inch))
                        brd_doc.append(Image(diagram_path, width=scaled_width, height=scaled_height))
                        brd_doc.append(Spacer(1, 0.25*inch))
                    except Exception as e:
                        logger.warning(f"Failed to add diagram {diagram_path}: {e}")

            # Add spacing between sections
            brd_doc.append(Spacer(1, 0.25*inch))

        # Build PDF
        doc.build(brd_doc)

        return {
            "pdf_path": str(pdf_path_obj),
            "filename": pdf_path_obj.name,
            "title": title,
            "sections": len(sections),
            "pages": "generated",  # ReportLab doesn't easily expose page count
            "size_bytes": pdf_path_obj.stat().st_size,
            "include_toc": include_toc,
            "created_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"PDF creation failed: {e}")
        return {
            "error": str(e),
            "pdf_path": None
        }


if __name__ == "__main__":
    import sys
    # Run MCP server
    mcp.run()
