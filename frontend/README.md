# BRD Generation Frontend

A web interface for generating Business Requirements Documents from high-level requirements.

## Setup

```bash
# Start the frontend server
uvicorn frontend.brd_app:app --reload --port 8001

# Then visit http://localhost:8001
```

## How It Works

1. **Enter Requirements**: Describe your project requirements in plain text
2. **Generate BRD**: Click "Generate BRD" to start the agent
3. **Wait for Processing**: The agent analyzes requirements and generates documentation
4. **Download Outputs**: Access the generated PDF and JSON files

## Features

- **Simple Web UI**: Clean interface for entering requirements
- **Background Processing**: BRD generation runs asynchronously with status polling
- **BRD Library**: Browse all previously generated BRDs
- **Multiple Formats**: Download BRDs as PDF or JSON
- **Diagram Support**: Generated BRDs include architecture and process diagrams

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main web interface |
| `/create-brd` | POST | Start BRD generation |
| `/status` | GET | Check generation status |
| `/brds` | GET | List all generated BRDs |
| `/brds/{slug}/brd_document.pdf` | GET | Download BRD PDF |
| `/brds/{slug}/brd_data.json` | GET | Download BRD JSON |
| `/brds/{slug}/diagrams/{filename}` | GET | Get diagram image |

## Example Request

```bash
curl -X POST http://localhost:8001/create-brd \
  -H "Content-Type: application/json" \
  -d '{"requirements": "Modernize customer portal with self-service features", "timeout_minutes": 15}'
```

## Output

Generated BRDs are saved to `brds/{project-slug}/` with:
- `brd_document.pdf` - Formatted PDF with table of contents
- `brd_data.json` - Structured BRD data
- `diagrams/` - Architecture and process flow diagrams