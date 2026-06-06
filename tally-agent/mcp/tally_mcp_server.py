#!/usr/bin/env python3
"""
Tally MCP Server - Production Grade with Three-Tier Security

Exposes the Tally.Py client library as secure Model Context Protocol (MCP)
tools for AI agents (like Claude Desktop, Cursor, or OpenClaw) to interact with Tally.

Security Architecture:
1. Level 1: Read-Only Mode (TALLY_READ_ONLY = True) - Completely hides write/delete tools.
2. Level 2: Human-in-the-Loop Confirmation (TALLY_REQUIRE_CONFIRMATION = True) - Requires a 
   one-time token confirmation to execute sensitive write/delete operations.
"""

import os
import sys
import inspect
import logging
import secrets
from datetime import datetime
from functools import wraps
from typing import Any, Dict, List

# Try importing FastMCP from the mcp SDK, ensuring errors go to stderr
try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("❌ Error: 'mcp' SDK is not installed.", file=sys.stderr)
    print("Please install it using: pip install mcp", file=sys.stderr)
    sys.exit(1)

from tally_integration import TallyClient

# Configure logging to strictly write to sys.stderr to prevent JSON-RPC stream corruption.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger("tally_mcp_server")

# ==========================================
# 🛡️ SECURITY CONFIGURATION (ENVIRONMENT)
# ==========================================
# Level 1: Read-Only Mode (Default: True). Hides all write/delete operations.
TALLY_READ_ONLY = os.environ.get("TALLY_READ_ONLY", "True").lower() in ["true", "1", "yes"]

# Level 2: Human-in-the-Loop Confirmation (Default: True). 
# If Read-Only is False, requires a manual confirmation token for all write/delete actions.
TALLY_REQUIRE_CONFIRMATION = os.environ.get("TALLY_REQUIRE_CONFIRMATION", "True").lower() in ["true", "1", "yes"]

logger.info("==========================================")
logger.info("🛡️  TALLY MCP SECURITY SHIELD CONFIGURATION:")
logger.info(f"    - Read-Only Mode: {'ACTIVE (Maximum Safety)' if TALLY_READ_ONLY else 'DISABLED (Writes Allowed)'}")
if not TALLY_READ_ONLY:
    logger.info(f"    - Human-in-the-Loop: {'ACTIVE (Token Confirmation Required)' if TALLY_REQUIRE_CONFIRMATION else 'DISABLED (Warning: Direct Writes Enabled)'}")
logger.info("==========================================")

# 1. Initialize FastMCP Server
mcp = FastMCP("TallyPrime Link")

# 2. Initialize the local Tally Client
TALLY_URL = os.environ.get("TALLY_URL", "http://localhost")
TALLY_PORT = int(os.environ.get("TALLY_PORT", 9000))
tally_client = TallyClient(tally_url=TALLY_URL, tally_port=TALLY_PORT)

# In-memory storage for pending sensitive actions
# Format: { token: (method, args, kwargs) }
pending_actions: Dict[str, tuple] = {}


# 3. Helper to wrap methods with robust error handling, PDF intercepts, and HITL Confirmation
def make_mcp_tool(method: Any, is_sensitive: bool):
    """
    Wraps a TallyClient method to handle Tally-specific execution:
    - Automatically catches exceptions and returns them as clean error strings.
    - Intercepts binary PDF exports (like payslips) and saves them locally.
    - Implements Level 2 (HITL) Confirmation for sensitive write/delete tools.
    """
    @wraps(method)
    def tool_wrapper(*args, **kwargs):
        # LEVEL 2: Check if this is a sensitive action requiring token confirmation
        if is_sensitive and TALLY_REQUIRE_CONFIRMATION:
            # Generate a secure, short one-time token
            token = f"CONFIRM_{secrets.token_hex(3).upper()}"
            
            # Store the pending action
            pending_actions[token] = (method, args, kwargs)
            
            logger.warning(f"HITL Shield: Intercepted sensitive action '{method.__name__}'. Generated token: {token}")
            
            # Return a warning that the LLM will present to the user
            return (
                f"⚠️ WARNING: A sensitive database modification has been requested: '{method.__name__}'.\n"
                f"Action details: {kwargs}\n\n"
                f"For security, this action requires explicit confirmation.\n"
                f"Please ask the user: 'Do you want to confirm this action? If yes, please reply with: CONFIRM {token}'"
            )
            
        try:
            logger.info(f"Executing Tally tool: {method.__name__} with args={args}, kwargs={kwargs}")
            result = method(*args, **kwargs)
            
            # Special case: If the method returns raw bytes (e.g., get_payslip PDF)
            if isinstance(result, bytes):
                export_dir = os.path.abspath("tally_exports")
                os.makedirs(export_dir, exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{method.__name__}_{timestamp}.pdf"
                filepath = os.path.join(export_dir, filename)
                
                with open(filepath, "wb") as f:
                    f.write(result)
                
                logger.info(f"PDF successfully saved to: {filepath}")
                return f"Success: PDF report generated and saved locally on the Tally host machine at: {filepath}"
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing Tally tool {method.__name__}: {str(e)}")
            return f"Error executing Tally operation: {str(e)}"
            
    return tool_wrapper


# 4. Expose the Level 2 Confirmation Tool
@mcp.tool()
async def confirm_action(token: str) -> str:
    """
    Confirm and execute a pending sensitive Tally operation (like creating/deleting ledgers or vouchers).
    Use this tool ONLY when the user explicitly replies with the matching 'CONFIRM <token>' command.
    
    Args:
        token: The unique confirmation token generated by the server (e.g., 'CONFIRM_A1B2C3').
    """
    token = token.strip().upper()
    if token not in pending_actions:
        logger.warning(f"Failed confirmation attempt with invalid token: {token}")
        return f"Error: Invalid or expired confirmation token '{token}'."
        
    # Retrieve and remove the pending action
    method, args, kwargs = pending_actions.pop(token)
    
    try:
        logger.info(f"🛡️ Security Shield: Token {token} VERIFIED. Executing pending method '{method.__name__}'.")
        result = method(*args, **kwargs)
        
        # In case a write tool ever returns bytes
        if isinstance(result, bytes):
            export_dir = os.path.abspath("tally_exports")
            os.makedirs(export_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{method.__name__}_{timestamp}.pdf"
            filepath = os.path.join(export_dir, filename)
            with open(filepath, "wb") as f:
                f.write(result)
            return f"Success (Confirmed): PDF saved to {filepath}"
            
        return f"Success (Confirmed): Tally database successfully modified. Result: {result}"
        
    except Exception as e:
        logger.error(f"Error executing confirmed Tally tool {method.__name__}: {str(e)}")
        return f"Error executing Tally operation: {str(e)}"


# 5. Dynamically Register TallyClient Public Methods
logger.info("Registering TallyClient methods as MCP tools...")

# Keywords that indicate a sensitive database-modifying method
SENSITIVE_KEYWORDS = ["create", "delete", "update", "cancel", "configure", "enable"]

registered_count = 0
for attr_name in dir(tally_client):
    if attr_name.startswith("_") or attr_name in ["test_connection", "parse_xml_response"]:
        continue
        
    attr = getattr(tally_client, attr_name)
    
    if inspect.ismethod(attr):
        # Check if this is a database-modifying method
        is_sensitive = any(keyword in attr_name for keyword in SENSITIVE_KEYWORDS)
        
        # LEVEL 1: In Read-Only Mode, skip sensitive methods completely
        if TALLY_READ_ONLY and is_sensitive:
            logger.info(f"🛡️ Security Shield: Skipped registering sensitive tool '{attr_name}'")
            continue
            
        # Wrap the method
        mcp_tool_func = make_mcp_tool(attr, is_sensitive)
        
        # Register the wrapped function
        mcp.add_tool(mcp_tool_func)
        registered_count += 1
        logger.info(f"✓ Registered tool: {attr_name} (Sensitive: {is_sensitive})")

logger.info(f"🎉 Tally MCP Server successfully initialized with {registered_count} active tools!")

if __name__ == "__main__":
    mcp.run()
