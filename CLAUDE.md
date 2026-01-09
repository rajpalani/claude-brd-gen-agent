# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **BRD Generation Agent** that creates comprehensive Business Requirements Documents from high-level requirements input. The system uses Claude Code SDK for agent orchestration, MCP tools for diagram generation and document export, and produces professional PDF documents with automated diagrams.

## Architecture

```
User Input (requirements brief)
    → agent_launcher.py (AutonomousBRDCreator)
    → Claude Agent with system_prompt.txt (6-step workflow)
    → MCP Tools (generate_diagram, save_brd, create_brd_pdf)
    → Output: brds/{slug}/ with diagrams, JSON, PDF
```

### Core Components

1. **Agent Orchestration** (`agent_launcher.py`): Claude Code SDK client for autonomous BRD generation
2. **MCP Tool Server** (`mcp_servers/brd_tools_mcp.py`): Tools for diagram generation, JSON persistence, PDF export
3. **System Prompt** (`system_prompt.txt`): 6-step autonomous BRD workflow
4. **FastAPI Backend** (`frontend/brd_app.py`): HTTP API for BRD generation
5. **CLI Entry Point** (`create_brd.py`): Command-line interface

## Development Setup

```bash
# Python 3.10+ required
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Install Mermaid CLI for diagram rendering (requires Node.js 18+)
npm install -g @mermaid-js/mermaid-cli

# Configure environment
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY
```

## Running the BRD Agent

### CLI Usage

```bash
# Simple requirements
python create_brd.py "modernize customer portal with self-service features"

# From file
python create_brd.py --file requirements.txt

# With verbose output
python create_brd.py --verbose "migrate legacy system to cloud"

# Custom timeout (default 15 minutes)
python create_brd.py --timeout 20 "complex enterprise modernization"
```

### Web Interface

```bash
uvicorn frontend.brd_app:app --reload --port 8001
# Then visit http://localhost:8001
```

## BRD Workflow (6 Steps)

1. **Intake & Analysis**: Parse requirements, identify stakeholders, create directory structure
2. **Requirements Decomposition**: Break down into BRD sections (scope, FRs, NFRs, timeline, risks)
3. **Content Generation**: Write detailed content for each section
4. **Diagram Generation**: Create architecture, process flow, and stakeholder diagrams using Mermaid
5. **Validation**: Cross-reference requirements, stakeholders, and risks
6. **Assembly & Export**: Generate JSON and PDF outputs

## MCP Tools

- `generate_diagram(diagram_type, mermaid_code, local_path, title)`: Render Mermaid diagrams to PNG
- `save_brd(brd_data, local_path)`: Persist BRD JSON with schema validation
- `create_brd_pdf(sections, local_path, title, include_toc)`: Generate multi-section PDF with TOC

## Output Structure

```
brds/
  {project-slug}/
    brd_data.json           # Complete BRD data
    brd_document.pdf        # Formatted PDF with TOC
    diagrams/
      architecture.png      # System architecture diagram
      architecture.mmd      # Mermaid source
      process_flow.png      # Business process flow
      stakeholder_map.png   # Influence/interest quadrant
```

## File Structure

```
app_mod_agent/
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
├── .mcp_brd.json              # MCP server configuration
├── system_prompt.txt          # Agent system prompt (6-step workflow)
├── agent_launcher.py          # Main agent orchestrator
├── create_brd.py              # CLI entry point
├── mcp_servers/
│   └── brd_tools_mcp.py       # MCP tool server
├── frontend/
│   └── brd_app.py             # FastAPI web interface
└── brds/                      # Generated BRDs output directory
```

## BRD Data Model

BRDs follow a JSON schema with:
- **Metadata**: title, version, status, dates
- **Executive Summary**: problem statement, proposed solution, business value, success criteria
- **Scope**: in-scope, out-of-scope, assumptions, dependencies
- **Stakeholders**: roles, influence, interest, responsibilities
- **Functional Requirements**: ID, description, priority, acceptance criteria
- **Non-Functional Requirements**: performance, security, scalability metrics
- **Constraints**: technical, business, regulatory
- **Timeline**: phases, milestones, dependencies
- **Risks**: probability, impact, mitigation, owner

## Example Input

```
Project: Customer Portal Modernization
Context: Replace legacy customer portal with modern web application
Users: 50,000 active customers, 200 support agents
Key Features:
- Self-service account management
- Real-time order tracking
- Integrated chat support
Constraints:
- Must integrate with existing SAP backend
- Go-live by Q3 2026
- Budget: $2M
Stakeholders: VP Customer Experience, IT Director, Customer Support Manager
```

## External Dependencies

- **Claude Code SDK**: Agent orchestration and tool calling
- **ReportLab**: PDF generation
- **Pillow**: Image processing
- **FastAPI**: Web API framework
- **Mermaid CLI**: Diagram rendering (Node.js)

## Key Development Patterns

### MCP Tool Integration

All document generation operations go through MCP tools:
- `generate_diagram()`: Creates Mermaid diagrams with PNG output
- `save_brd()`: Persists BRD JSON with metadata
- `create_brd_pdf()`: Generates professional PDF with table of contents

### Diagram Generation

Diagrams are defined using Mermaid syntax and rendered to PNG:
- Falls back to placeholder images if mermaid-cli unavailable
- Mermaid source (`.mmd` files) always saved for manual rendering
- Supports flowcharts, sequence diagrams, and quadrant charts

### Quality Mechanisms

- **Requirement Traceability**: All requirements linked to stakeholders
- **Risk Coverage**: Risks mapped to requirements with mitigation strategies
- **Cross-Reference Validation**: Automated checks for ID consistency
- **Professional Formatting**: PDF with TOC, section headers, embedded diagrams
