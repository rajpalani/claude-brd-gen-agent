#!/usr/bin/env python3
"""
CLI Entry Point for BRD Generation

Usage:
    python create_brd.py "modernize customer portal"
    python create_brd.py --file requirements.txt
    python create_brd.py --verbose "add payment processing to app"
"""

import asyncio
import argparse
import os
import sys
from pathlib import Path

from agent_launcher import AutonomousBRDCreator


def main():
    parser = argparse.ArgumentParser(
        description="Generate a Business Requirements Document from high-level requirements",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python create_brd.py "modernize customer portal"
  python create_brd.py --file requirements.txt
  python create_brd.py --verbose "migrate legacy system to cloud"
  python create_brd.py --timeout 20 "complex enterprise modernization"
        """
    )

    parser.add_argument(
        "requirements",
        nargs="?",
        help="Requirements description (or use --file)"
    )

    parser.add_argument(
        "--file", "-f",
        type=str,
        help="Read requirements from a file"
    )

    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=15,
        help="Timeout in minutes (default: 15)"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print all agent output"
    )

    parser.add_argument(
        "--debug", "-d",
        action="store_true",
        help="Enable debug output"
    )

    args = parser.parse_args()

    # Get requirements from file or argument
    if args.file:
        file_path = Path(args.file)
        if not file_path.exists():
            print(f"Error: File not found: {args.file}")
            sys.exit(1)
        requirements = file_path.read_text(encoding="utf-8")
    elif args.requirements:
        requirements = args.requirements
    else:
        parser.print_help()
        print("\nError: Please provide requirements as an argument or via --file")
        sys.exit(1)

    # Set environment variables
    os.environ["TIMEOUT_MINUTES"] = str(args.timeout)
    if args.verbose:
        os.environ["VERBOSE"] = "1"
    if args.debug:
        os.environ["DEBUG"] = "1"

    # Create and run
    print("=" * 60)
    print("BRD Generation Agent")
    print("=" * 60)
    print()

    try:
        creator = AutonomousBRDCreator()
    except FileNotFoundError as e:
        print(f"Setup error: {e}")
        print("\nMake sure you have:")
        print("  1. system_prompt.txt in the current directory")
        print("  2. .mcp_brd.json configuration file")
        print("  3. mcp_servers/brd_tools_mcp.py")
        sys.exit(1)

    # Display requirements summary
    req_preview = requirements[:200] + "..." if len(requirements) > 200 else requirements
    print(f"Requirements:\n{req_preview}")
    print()
    print(f"Timeout: {args.timeout} minutes")
    print("=" * 60)
    print()

    # Run the agent
    result = asyncio.run(creator.create_brd(requirements))

    # Display results
    print()
    print("=" * 60)
    print("Results")
    print("=" * 60)

    if result["success"]:
        print("Status: SUCCESS")
        print(f"Processing time: {result['processing_time']:.1f}s")

        # Try to find generated files
        brds_dir = Path("brds")
        if brds_dir.exists():
            for project_dir in brds_dir.iterdir():
                if project_dir.is_dir():
                    brd_json = project_dir / "brd_data.json"
                    brd_pdf = project_dir / "brd_document.pdf"
                    if brd_json.exists() or brd_pdf.exists():
                        print(f"\nGenerated files in: {project_dir}")
                        if brd_json.exists():
                            print(f"  - {brd_json}")
                        if brd_pdf.exists():
                            print(f"  - {brd_pdf}")
                        diagrams_dir = project_dir / "diagrams"
                        if diagrams_dir.exists():
                            for diagram in diagrams_dir.glob("*.png"):
                                print(f"  - {diagram}")
    else:
        print("Status: FAILED")
        if "error" in result:
            print(f"Error: {result['error']}")
        print(f"Processing time: {result['processing_time']:.1f}s")

    print()


if __name__ == "__main__":
    main()
