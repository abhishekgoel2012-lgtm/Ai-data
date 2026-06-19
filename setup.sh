#!/bin/bash
# One-time setup script for Resume Job Alert Bot
set -e

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Resume Job Alert Bot — Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check Python version
PYTHON=$(python3 --version 2>&1)
echo "✔ Python: $PYTHON"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "→ Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate
echo "✔ Virtual environment activated."

# Install dependencies
echo "→ Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✔ Dependencies installed."

# Copy .env if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✔ Created .env from .env.example"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and fill in your API keys before running!"
else
    echo "✔ .env already exists."
fi

# Create directories
mkdir -p resume data logs
echo "✔ Directories ready."

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Next steps:"
echo ""
echo "  1. Place your resume at: resume/resume.pdf"
echo "  2. Edit .env and fill in API keys"
echo "  3. Run the setup guide:   python main.py --setup"
echo "  4. Test once:             python main.py --run-once"
echo "  5. Start scheduler:       python main.py --now"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
