#!/bin/bash
# ============================================================
#  OpsLens AI — Setup & Run Script
#  Works on macOS and Linux
# ============================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

print_step() { echo -e "\n${BLUE}${BOLD}▶ $1${NC}"; }
print_ok()   { echo -e "${GREEN}✓ $1${NC}"; }
print_warn() { echo -e "${YELLOW}⚠ $1${NC}"; }
print_err()  { echo -e "${RED}✗ $1${NC}"; }

echo -e "${BOLD}"
echo "  ╔══════════════════════════════════════╗"
echo "  ║       OpsLens AI  v2  —  Setup       ║"
echo "  ╚══════════════════════════════════════╝"
echo -e "${NC}"

# ── Check Python ──────────────────────────────────────────────
print_step "Checking Python"
if ! command -v python3 &>/dev/null; then
  print_err "Python 3 not found. Install from https://python.org"
  exit 1
fi
PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
print_ok "Python $PY_VER found"

# ── Check Node ────────────────────────────────────────────────
print_step "Checking Node.js"
if ! command -v node &>/dev/null; then
  print_err "Node.js not found. Install from https://nodejs.org"
  exit 1
fi
NODE_VER=$(node --version)
print_ok "Node $NODE_VER found"

# ── .env setup ────────────────────────────────────────────────
print_step "Checking backend .env"
if [ ! -f "backend/.env" ]; then
  cp backend/.env.example backend/.env
  print_warn "Created backend/.env from .env.example"
fi

# Check if GROQ_API_KEY is actually set
GROQ_KEY=$(grep "^GROQ_API_KEY=" backend/.env | cut -d'=' -f2 | tr -d ' ')
if [ -z "$GROQ_KEY" ] || [ "$GROQ_KEY" = "gsk_your_key_here" ]; then
  echo ""
  echo -e "${YELLOW}  ┌─────────────────────────────────────────────┐${NC}"
  echo -e "${YELLOW}  │  GROQ API KEY REQUIRED                      │${NC}"
  echo -e "${YELLOW}  │  Get a free key at: console.groq.com        │${NC}"
  echo -e "${YELLOW}  └─────────────────────────────────────────────┘${NC}"
  echo ""
  read -p "  Paste your Groq API key (gsk_...): " INPUT_KEY
  if [ -z "$INPUT_KEY" ]; then
    print_err "No key provided. Edit backend/.env manually and re-run."
    exit 1
  fi
  # Replace the placeholder line
  if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s|^GROQ_API_KEY=.*|GROQ_API_KEY=$INPUT_KEY|" backend/.env
  else
    sed -i "s|^GROQ_API_KEY=.*|GROQ_API_KEY=$INPUT_KEY|" backend/.env
  fi
  print_ok "Groq API key saved to backend/.env"
else
  print_ok "Groq API key already set"
fi

# ── Backend virtualenv + deps ─────────────────────────────────
print_step "Setting up Python virtual environment"
if [ ! -d "backend/venv" ]; then
  python3 -m venv backend/venv
  print_ok "Created backend/venv"
else
  print_ok "backend/venv already exists"
fi

print_step "Installing Python dependencies"
backend/venv/bin/pip install --quiet --upgrade pip
backend/venv/bin/pip install --quiet -r backend/requirements.txt
print_ok "Python dependencies installed"

# ── Frontend deps ─────────────────────────────────────────────
print_step "Installing frontend dependencies"
cd frontend
npm install --silent
cd ..
print_ok "Node dependencies installed"

# ── Launch both servers ───────────────────────────────────────
print_step "Starting servers"
echo ""
echo -e "  ${GREEN}Backend${NC}  →  http://localhost:8000"
echo -e "  ${GREEN}Frontend${NC} →  http://localhost:5173"
echo -e "  ${GREEN}API Docs${NC} →  http://localhost:8000/docs"
echo ""
echo -e "  Press ${BOLD}Ctrl+C${NC} to stop both servers"
echo ""

# Trap Ctrl+C to kill both processes
cleanup() {
  echo ""
  print_warn "Shutting down..."
  kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
  exit 0
}
trap cleanup INT

# Start backend
cd backend
../backend/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# Give backend a second to start
sleep 2

# Start frontend
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

# Wait for either to exit
wait $BACKEND_PID $FRONTEND_PID
