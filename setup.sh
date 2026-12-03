#!/bin/bash
set -e

if ! command -v ollama >/dev/null; then
    echo "Ollama not found. Install it from https://ollama.com and make sure it is running."
    exit 1
fi

echo "Pulling the qwen2.5:1.5b model..."
ollama pull qwen2.5:1.5b

echo "Setting up the backend..."
cd backend
[ -d venv ] || python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
cd ..

echo "Setting up the frontend..."
(cd frontend && npm install)

echo
echo "Done. Add your Supabase keys to backend/.env, run backend/schema.sql in Supabase, then:"
echo "  cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo "  cd frontend && npm run dev"
