#!/usr/bin/env bash
# ==============================================================================
# Tally MCP Server Setup Script
# Automates the creation of a virtual environment and installs dependencies.
# ==============================================================================

set -e # Exit immediately if a command exits with a non-zero status

# Text formatting helper
info() { echo -e "\033[1;34m[INFO]\033[0m $1"; }
success() { echo -e "\033[1;32m[SUCCESS]\033[0m $1"; }
error() { echo -e "\033[1;31m[ERROR]\033[0m $1"; exit 1; }

info "Starting Tally Prime MCP Server Setup..."
info "--------------------------------------------------"

# 1. Verify Python 3 is installed
if ! command -v python3 &> /dev/null; then
    error "Python 3 is not installed. Please install Python 3 and try again."
fi

PYTHON_VERSION=$(python3 --version)
info "Using $PYTHON_VERSION"

# 2. Create Virtual Environment
if [ ! -d "venv" ]; then
    info "Creating Python virtual environment ('venv')..."
    python3 -m venv venv
    success "Virtual environment created successfully."
else
    info "Virtual environment ('venv') already exists. Skipping creation."
fi

# 3. Install the package and all dependencies from pyproject.toml
info "Installing the Tally integration package and all dependencies from pyproject.toml..."
# We use editable mode (-e) and include development extras [dev] along with the mcp SDK.
# The relative path "../../" points to the project root (where pyproject.toml is).
venv/bin/pip install -e "../../[dev]" mcp --index-url https://pypi.org/simple

info "--------------------------------------------------"
success "Setup completed successfully!"
info "You can now run the Tally MCP Server using: ./run_mcp.sh"
