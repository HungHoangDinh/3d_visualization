#!/bin/bash
set -e

# Start virtual framebuffer
Xvfb :99 -screen 0 1024x768x24 &

# Small delay để đảm bảo Xvfb khởi động xong
sleep 2

# Run uvicorn via uv
exec uv run uvicorn main:app --host 0.0.0.0 --port 8111 --reload
