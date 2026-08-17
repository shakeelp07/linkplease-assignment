#!/usr/bin/env bash

# Start the background worker in the background
python tasks.py &

# Start the FastAPI server in the foreground
uvicorn main:app --host 0.0.0.0 --port $PORT
