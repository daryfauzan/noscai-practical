#!/bin/bash

set -e

echo "Installing dependencies..."
uv sync

echo "Generating .env file..."
if [ ! -f .env ]; then
cp .env.example .env
echo ".env file created successfully."
else
echo ".env file already exists. Skipping."
fi

echo "Setup completed!"