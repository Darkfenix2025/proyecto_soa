#!/usr/bin/env python3
# setup_database.py
"""
Database setup script for La Máquina de Ganar Casos.
Run this script to initialize the database schema.
"""

import sys
import os
from pathlib import Path

# Ensure we can import backend modules
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def main():
    """Run database setup."""
    try:
        from backend.migrations.init_db import main as init_main
        init_main()
    except ImportError as e:
        print(f"Error importing database modules: {e}")
        print("Please ensure all dependencies are installed:")
        print("pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"Database setup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()