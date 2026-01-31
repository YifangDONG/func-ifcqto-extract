#!/usr/bin/env python3
"""
Example script to run IFC Qto extraction with pre-configured inputs.

IFC File: example/PCERT_PRA-bSI-E-CES-01.ifc
Element Type: IfcPile
Output: example/output.json

Usage:
    python run_example.py
"""

import json
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ifc_qto_extract import extract_ifc_qto

# ============ Configuration ============
# Use relative path from this script's location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
IFC_FILE_PATH = os.path.join(SCRIPT_DIR, "PCERT_PRA-bSI-E-CES-01.ifc")
OUTPUT_FILE_PATH = os.path.join(SCRIPT_DIR, "output.json")
ELEMENT_TYPES = ["IfcPile"]

# ============ Run Extraction ============
if __name__ == "__main__":
    print(f"IFC File: {IFC_FILE_PATH}")
    print(f"Element Types: {ELEMENT_TYPES}")
    print(f"Output File: {OUTPUT_FILE_PATH}")
    print("-" * 50)
    
    try:
        result = extract_ifc_qto(IFC_FILE_PATH, ELEMENT_TYPES)
        
        # Save to output file
        json_output = json.dumps(result, indent=2, ensure_ascii=False)
        with open(OUTPUT_FILE_PATH, "w", encoding="utf-8") as f:
            f.write(json_output)
        
        # Print summary
        print(f"Total elements found: {result['metadata']['count']}")
        print(f"Results saved to: {OUTPUT_FILE_PATH}")
        
        # Print preview (first 3 elements)
        print("-" * 50)
        print("Preview (first 3 elements):")
        for elem in result["elements"][:3]:
            print(f"  - {elem['guid']}: {elem['name']}")
            print(f"    Length: {elem['length']}, Volume: {elem['volume']}")
        
    except FileNotFoundError:
        print(f"Error: IFC file not found at: {IFC_FILE_PATH}")
        print("Please verify the file path is correct.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
