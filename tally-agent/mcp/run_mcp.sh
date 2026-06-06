#!/usr/bin/env bash
# ==============================================================================
# Tally MCP Server Run Script
# Performs sanity checks, runs tests, and launches the MCP server.
# ==============================================================================

# Text formatting helpers
info() { echo -e "\033[1;34m[INFO]\033[0m $1"; }
success() { echo -e "\033[1;32m[SUCCESS]\033[0m $1"; }
warning() { echo -e "\033[1;33m[WARNING]\033[0m $1"; }
error() { echo -e "\033[1;31m[ERROR]\033[0m $1"; exit 1; }

info "Starting Tally Prime MCP Server Runner..."
info "--------------------------------------------------"

# 1. Verify Virtual Environment exists
if [ ! -d "venv" ] || [ ! -f "venv/bin/python3" ]; then
    error "Virtual environment ('venv') not found. Please run './setup_mcp.sh' first."
fi

# 2. Run Unit Tests for Sanity Check (Path points to root tests directory)
info "1. Running unit tests to ensure backward compatibility..."
if venv/bin/pytest ../../tests/test_client.py; then
    success "✓ All unit tests passed successfully!"
else
    error "✗ Unit tests failed! Please check your tally_integration/client.py changes."
fi

# 3. Check if Tally Prime is running & run live read-only diagnostics
TALLY_PORT=${TALLY_PORT:-9000}
info "2. Performing connection sanity check against Tally Prime on port $TALLY_PORT..."

# Run a quick python snippet using TallyClient to test connection (pointing path to root)
if venv/bin/python3 -c "
import sys
sys.path.insert(0, '../..')
from tally_integration import TallyClient
client = TallyClient(tally_port=$TALLY_PORT)
sys.exit(0 if client.test_connection() else 1)
" &> /dev/null; then
    success "✓ Tally Prime is running and accessible on port $TALLY_PORT."
    
    # Execute the comprehensive diagnostics suite
    export TALLY_PORT
    if venv/bin/python3 diagnostics.py; then
        success "✓ Live read-only diagnostics passed successfully! Tally is fully responsive."
    else
        warning "⚠️ Live diagnostics failed. Tally is online but some API endpoints returned errors."
    fi
else
    warning "⚠️ Tally Prime is NOT running on port $TALLY_PORT."
    warning "   The MCP server will still start, but tools will fail until Tally Prime is started."
    warning "   Please start Tally Prime and enable the XML API on port $TALLY_PORT."
fi

info "--------------------------------------------------"

# 4. Launch Tally MCP Server
info "3. Launching Tally Prime MCP Server..."
info "   - To stop the server, press Ctrl + C"
info "   - Logging output is routed to stderr to protect stdio JSON-RPC streams"
info "--------------------------------------------------"

# Execute the MCP server using the venv Python
exec venv/bin/python3 tally_mcp_server.py
