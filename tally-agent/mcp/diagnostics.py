#!/usr/bin/env python3
"""
TallyPrime Integration Diagnostics Tool

Performs a comprehensive, non-destructive sweep of all read-only operations
in TallyClient against a live TallyPrime instance. Reports the health of each
individual tool and prints a structured summary.
"""

import os
import sys
from datetime import datetime
from typing import Any, Callable, Dict, List, Tuple

# Add current directory and parent workspace root to path to ensure local import works
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from tally_integration.client import TallyClient
from tally_integration.exceptions import TallyError

# Color helpers for terminal output
BLUE = "\033[1;34m"
GREEN = "\033[1;32m"
YELLOW = "\033[1;33m"
RED = "\033[1;31m"
RESET = "\033[0m"


def print_header(text: str):
    print(f"\n{BLUE}=== {text} ==={RESET}")


def run_diagnostics() -> bool:
    port = int(os.environ.get("TALLY_PORT", 9000))
    url = os.environ.get("TALLY_URL", "http://localhost")
    
    print_header(f"TallyPrime Connection & API Diagnostics (Target: {url}:{port})")
    
    client = TallyClient(tally_url=url, tally_port=port)
    
    # 1. Verify basic connection first
    try:
        if not client.test_connection():
            print(f"{RED}❌ Connection Sanity Check Failed! Tally Prime is not responding on {url}:{port}{RESET}")
            return False
        print(f"{GREEN}✓ Tally Prime is online and responding.{RESET}\n")
    except Exception as e:
        print(f"{RED}❌ Connection failed with error: {str(e)}{RESET}")
        return False

    # Define all read-only tests to run
    # Format: (Test Name, Client Method, Arguments, Keyword Arguments)
    current_date = datetime.today().strftime("%Y%m%d")
    
    tests: List[Tuple[str, Callable, List[Any], Dict[str, Any]]] = [
        ("Get License Info", client.get_license_info, [], {}),
        ("Get Current Active Company", client.get_current_company, [], {}),
        ("List Loaded Companies", client.list_tally_companies, [], {}),
        ("Get Companies List (XML)", client.get_companies_list, [], {"include_simple_companies": False}),
        ("Get Ledgers List", client.get_ledgers_list, [], {}),
        ("Get Stock Items List", client.get_stock_items_list, [], {}),
        ("Get Groups List", client.get_groups_list, [], {}),
        ("Get Sales Report", client.get_sales_report, [], {}),
        ("Get List of Accounts", client.get_list_of_accounts, [current_date, current_date], {}),
    ]
    
    results: List[Dict[str, Any]] = []
    all_passed = True
    
    print("Running API health checks...")
    print("-" * 75)
    
    for name, method, args, kwargs in tests:
        status = "PASSED"
        detail = ""
        color = GREEN
        
        try:
            # Execute the method
            res = method(*args, **kwargs)
            
            # Extract clean details based on response type
            if res is None:
                detail = "Empty/None response (Valid)"
            elif isinstance(res, list):
                detail = f"Returned {len(res)} items"
            elif isinstance(res, str):
                # Snip the XML response to keep it clean
                clean_res = res.strip()
                if not clean_res:
                    detail = "Empty XML response"
                elif "<RECORDS>" in clean_res:
                    # Try extracting first record name for readability
                    import xml.etree.ElementTree as ET
                    try:
                        root = ET.fromstring(clean_res)
                        records = root.findall(".//RECORDS")
                        if records:
                            detail = f"Found {len(records)} records (e.g., '{records[0].text}')"
                        else:
                            detail = "Valid XML, 0 records"
                    except:
                        detail = "Valid XML Response"
                else:
                    detail = f"Valid XML Response ({len(clean_res)} bytes)"
            else:
                detail = f"Valid Response ({type(res).__name__})"
                
        except TallyError as te:
            # Tally-specific exceptions
            status = "FAILED"
            detail = f"Tally API Error: {str(te)}"
            color = RED
            all_passed = False
        except Exception as e:
            # Generic execution exceptions
            status = "FAILED"
            detail = f"Unexpected Error: {str(e)}"
            color = RED
            all_passed = False
            
        results.append({
            "name": name,
            "method": method.__name__,
            "status": status,
            "detail": detail,
            "color": color
        })
        
        print(f"{color}[{status:<6}]{RESET} {name:<30} -> {detail[:35]}")
        
    print("-" * 75)
    
    # Print beautiful summary table
    print_header("Diagnostics Summary Table")
    print(f"{'Test Name':<30} | {'Method Name':<30} | {'Status':<8}")
    print("-" * 75)
    for r in results:
        print(f"{r['name']:<30} | {r['method']:<30} | {r['color']}{r['status']:<8}{RESET}")
    print("-" * 75)
    
    if all_passed:
        print(f"\n{GREEN}🎉 SUCCESS: All read-only Tally APIs are 100% healthy!{RESET}")
    else:
        print(f"\n{YELLOW}⚠️  WARNING: Some API checks failed or returned errors. Please verify your Tally configuration.{RESET}")
        
    return all_passed


if __name__ == "__main__":
    success = run_diagnostics()
    sys.exit(0 if success else 1)
