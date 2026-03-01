#!/bin/bash

# LinkedIn Job Automation Tool - Run Script

# Activate virtual environment
source venv/bin/activate

# Run the tool
cd src
python main.py "$@"
