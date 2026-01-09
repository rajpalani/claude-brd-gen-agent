# Claude BRD Generation Agent

An autonomous agent that transforms high-level requirements into comprehensive Business Requirements Documents (BRDs) with professional diagrams and PDF output.

## What It Does

- Takes a brief requirements description as input
- Generates complete BRD with all standard sections
- Creates architecture, process flow, and stakeholder diagrams using Mermaid
- Outputs professional PDF with table of contents
- Saves structured JSON for programmatic access

## How It Works

```
Requirements Brief → Claude Agent → MCP Tools → Diagrams + JSON + PDF
```

## Quick Start

```bash
# Python 3.10+ required
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Install Mermaid CLI for diagram rendering (requires Node.js 18+)
npm install -g @mermaid-js/mermaid-cli

# Configure environment
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Generate a BRD
python create_brd.py "modernize customer portal with self-service features"
```

## Usage

### CLI

```bash
# Simple requirements
python create_brd.py "add payment processing to mobile app"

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
# Visit http://localhost:8001
```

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

## Output

```
brds/customer-portal-modernization/
├── brd_data.json           # Complete structured BRD data
├── brd_document.pdf        # Professional PDF with TOC
└── diagrams/
    ├── architecture.png    # System architecture diagram
    ├── architecture.mmd    # Mermaid source
    ├── process_flow.png    # Business process flow
    └── stakeholder_map.png # Influence/interest quadrant
```

## BRD Sections Generated

- **Executive Summary** - Problem statement, proposed solution, business value
- **Scope** - In-scope, out-of-scope, assumptions, dependencies
- **Stakeholders** - Roles, influence, interest, responsibilities
- **Functional Requirements** - Prioritized with acceptance criteria
- **Non-Functional Requirements** - Performance, security, scalability metrics
- **Constraints** - Technical, business, regulatory
- **Timeline** - Phases, milestones, dependencies
- **Risks** - Probability, impact, mitigation strategies

## Requirements

- Python 3.10+
- Node.js 18+ (for Mermaid CLI)
- Anthropic API key

## Project Structure

```
├── agent_launcher.py       # Main agent orchestrator
├── create_brd.py           # CLI entry point
├── system_prompt.txt       # Agent workflow instructions
├── mcp_servers/
│   └── brd_tools_mcp.py    # MCP tools for diagrams/PDF
├── frontend/
│   └── brd_app.py          # FastAPI web interface
└── brds/                   # Generated BRDs output
```

---

Built with Claude Agent SDK + MCP Tools
