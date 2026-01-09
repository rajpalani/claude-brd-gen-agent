#!/usr/bin/env python3
"""
Autonomous BRD (Business Requirements Document) Generation using Claude Agent SDK

This script creates complete Business Requirements Documents programmatically
using the Claude Agent SDK with MCP tools for diagram generation and PDF export.
"""

import asyncio
import os
import json
import time
import sys
from pathlib import Path
from typing import Dict, Any, Optional

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class AutonomousBRDCreator:
    """
    Autonomous BRD creation using Claude Agent SDK with MCP tools
    """

    def __init__(self):
        self.system_prompt = self._load_system_prompt()
        self.project_root = Path.cwd()

    def _load_system_prompt(self) -> str:
        """Load the system prompt"""
        prompt_path = Path("system_prompt.txt")
        if not prompt_path.exists():
            raise FileNotFoundError(f"System prompt file not found: {prompt_path}")

        return prompt_path.read_text(encoding="utf-8")

    def _verify_mcp_config(self) -> str:
        """Verify MCP configuration file exists and contains required server"""
        mcp_config_path = Path(".mcp_brd.json")
        if not mcp_config_path.exists():
            raise FileNotFoundError("MCP configuration file .mcp_brd.json not found")

        # Verify the MCP server file exists
        mcp_server_path = Path("mcp_servers/brd_tools_mcp.py")
        if not mcp_server_path.exists():
            raise FileNotFoundError(f"MCP server not found at {mcp_server_path}")

        return str(mcp_config_path.resolve())

    def _format_input(self, requirements: str) -> str:
        """Format requirements string into a clear prompt for the agent"""
        return f"""
CREATE COMPLETE BUSINESS REQUIREMENTS DOCUMENT FROM THESE REQUIREMENTS:

{requirements}

EXECUTE THE COMPLETE 6-STEP WORKFLOW AUTONOMOUSLY.
Extract all project elements from this input and expand into full BRD.
Begin with TodoWrite task creation and Step 0 - Intake & Analysis.
"""

    async def create_brd(self, requirements: str) -> Dict[str, Any]:
        """
        Create a complete BRD from a requirements description

        Args:
            requirements: Requirements brief or description

        Returns:
            Dictionary with creation results and file paths
        """
        # Format title for display
        title = requirements[:50] + "..." if len(requirements) > 50 else requirements
        print(f"Creating BRD: '{title}'")

        start_time = time.time()

        # Use file-based MCP config
        mcp_config_path = self._verify_mcp_config()

        # Configure SDK options
        options = ClaudeAgentOptions(
            system_prompt=self.system_prompt,
            allowed_tools=[
                "mcp__brd_tools__generate_diagram",
                "mcp__brd_tools__save_brd",
                "mcp__brd_tools__create_brd_pdf",
                "TodoWrite"  # For progress tracking
            ],
            disallowed_tools=[
                "Read",
                "Grep",
                "Task",
                "Write",
                "Glob",
                "Bash",
            ],
            mcp_servers=mcp_config_path,
            cwd=self.project_root,
            max_turns=100,
            max_thinking_tokens=10000,
            permission_mode="bypassPermissions"
        )

        try:
            result = {
                "success": False,
                "brd_data": None,
                "files_created": {},
                "diagrams_generated": [],
                "processing_time": 0,
                "full_response": ""
            }

            async with ClaudeSDKClient(options=options) as client:
                # Send the formatted requirements
                formatted_input = self._format_input(requirements)
                await client.query(formatted_input)

                # Stream and collect response with timeout
                print("Agent working...")
                response_text = ""
                tool_calls_detected = 0
                timeout_minutes = int(os.getenv('TIMEOUT_MINUTES', '15'))
                TIMEOUT_SECONDS = timeout_minutes * 60
                current_step = "Unknown"

                async for message in client.receive_response():

                    # Check for timeout
                    if time.time() - start_time > TIMEOUT_SECONDS:
                        print(f"Timeout after {TIMEOUT_SECONDS}s - terminating")
                        break

                    # Debug message type and structure
                    if os.getenv("DEBUG") and hasattr(message, 'content'):
                        print(f"DEBUG: {type(message).__name__}")

                    if hasattr(message, 'content'):
                        for content_block in message.content:
                            # Log explicit tool use blocks for visibility
                            if hasattr(content_block, 'name') and hasattr(content_block, 'input') and hasattr(content_block, 'id'):
                                tool_calls_detected += 1
                                tool_name = getattr(content_block, 'name', 'unknown').replace('mcp__brd_tools__', '')
                                print(f"  Tool: {tool_name}")
                                continue
                            # Log tool results
                            if hasattr(content_block, 'tool_use_id') and hasattr(content_block, 'content') and getattr(content_block, 'is_error', None) is not None:
                                if getattr(content_block, 'is_error', False):
                                    print("  Tool error")
                                continue
                            # Regular text chunks
                            if hasattr(content_block, 'text'):
                                chunk = content_block.text
                                response_text += chunk
                                # Track current step for progress
                                if 'STEP' in chunk:
                                    for i in range(6):
                                        if f'STEP {i}' in chunk:
                                            current_step = str(i)
                                            print(f"  Step {current_step}")
                                            break
                                # Print all output if VERBOSE env var is set
                                if os.getenv("VERBOSE"):
                                    print(chunk, end='', flush=True)

                elapsed_time = time.time() - start_time

                result["full_response"] = response_text
                result["processing_time"] = elapsed_time

                # Simple success detection
                timed_out = elapsed_time >= (TIMEOUT_SECONDS - 5)
                completed_all_steps = "STEP 5" in response_text or "COMPLETE" in response_text.upper()

                if timed_out:
                    print(f"Timed out after {int(elapsed_time/60)}m {int(elapsed_time%60)}s")
                    result["success"] = False
                    result["error"] = f"Timed out after {elapsed_time:.1f}s"
                elif tool_calls_detected == 0:
                    print("No tools were called - check MCP configuration")
                    result["success"] = False
                    result["error"] = "Agent failed to call any MCP tools"
                elif completed_all_steps:
                    print(f"BRD complete in {int(elapsed_time/60)}m {int(elapsed_time%60)}s")
                    result["success"] = True
                else:
                    print(f"Partially completed in {int(elapsed_time/60)}m {int(elapsed_time%60)}s")
                    result["success"] = False
                    result["error"] = "Workflow did not complete all steps"

                return result

        except Exception as e:
            print(f"Error during BRD creation: {e}")
            return {
                "success": False,
                "error": str(e),
                "processing_time": time.time() - start_time,
                "full_response": ""
            }


# Example requirements for testing
EXAMPLE_REQUIREMENTS = [
    # Simple modernization requests
    "modernize customer portal with self-service features",
    "add payment processing to mobile app",
    "migrate legacy inventory system to cloud",

    # More detailed requests
    """
    Project: Customer Portal Modernization
    Context: Replace legacy customer portal with modern web application
    Users: 50,000 active customers, 200 support agents
    Key Features:
    - Self-service account management
    - Real-time order tracking
    - Integrated chat support
    - Mobile-responsive design
    Constraints:
    - Must integrate with existing SAP backend
    - Go-live by Q3 2026
    - Budget: $2M
    Stakeholders: VP Customer Experience, IT Director, Customer Support Manager
    """,

    # Technical modernization
    """
    Migrate monolithic e-commerce platform to microservices architecture.
    Current state: Single Java application handling all functions.
    Target: Independent services for catalog, cart, checkout, user management.
    Requirements: Zero downtime migration, data consistency, API versioning.
    Timeline: 18 months.
    """
]


async def main():
    """
    Example usage of autonomous BRD generation
    """
    print("BRD Generation Agent Demo")
    print("=" * 30)

    try:
        creator = AutonomousBRDCreator()
    except Exception as e:
        print(f"Setup error: {e}")
        return

    # Demo requirements
    requirements = "Modernize customer portal with self-service account management and real-time order tracking"
    print(f"Requirements: '{requirements}'")

    # Create the BRD
    result = await creator.create_brd(requirements)

    # Show final result
    if not result["success"] and "error" in result:
        print(f"Error: {result['error']}")

    print(f"\nTry: python create_brd.py 'your requirements here'")


if __name__ == "__main__":
    asyncio.run(main())
