#!/usr/bin/env python3
# backend/migrations/init_db.py
"""
Database initialization and migration script for La Máquina de Ganar Casos.
Creates all necessary tables and sets up initial configuration.
"""

import sys
import os
from pathlib import Path

# Add backend modules to path
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from modules.database import db_manager, Base
from modules.config import config

def create_database_schema():
    """Create all database tables."""
    try:
        print("Creating database schema...")
        db_manager.create_tables()
        print("✓ Database schema created successfully")
        return True
    except Exception as e:
        print(f"✗ Error creating database schema: {e}")
        return False

def verify_database_connection():
    """Verify database connectivity."""
    try:
        print("Verifying database connection...")
        if db_manager.health_check():
            print("✓ Database connection successful")
            return True
        else:
            print("✗ PostgreSQL connection failed, using SQLite fallback")
            print("  Note: For production use, configure PostgreSQL in .env file")
            return True  # SQLite fallback is acceptable for development
    except Exception as e:
        print(f"✗ Database connection error: {e}")
        print("  Using SQLite fallback for development")
        return True  # Allow SQLite fallback

def display_configuration():
    """Display current database configuration."""
    print("\n=== Database Configuration ===")
    db_config = config.db_config
    
    if db_config.postgresql_url:
        # Mask password in URL for display
        masked_url = db_config.postgresql_url
        if "@" in masked_url:
            parts = masked_url.split("@")
            if ":" in parts[0]:
                user_pass = parts[0].split(":")
                if len(user_pass) >= 3:  # postgresql://user:pass
                    masked_url = f"{user_pass[0]}:{user_pass[1]}:***@{parts[1]}"
        print(f"PostgreSQL URL: {masked_url}")
    else:
        print("PostgreSQL URL: Not configured (using SQLite fallback)")
    
    print(f"ChromaDB Path: {db_config.chroma_persist_directory}")
    print(f"Vector Collection Prefix: {db_config.vector_collection_prefix}")

def main():
    """Main migration function."""
    print("=== La Máquina de Ganar Casos - Database Setup ===\n")
    
    # Display configuration
    display_configuration()
    
    # Verify connection
    if not verify_database_connection():
        print("\nDatabase setup failed. Please check your configuration.")
        sys.exit(1)
    
    # Create schema
    if not create_database_schema():
        print("\nDatabase setup failed. Please check the error messages above.")
        sys.exit(1)
    
    print("\n✓ Database setup completed successfully!")
    print("\nNext steps:")
    print("1. Start the FastAPI server: python -m backend.api.server")
    print("2. Run the Electron application")
    print("3. Begin analyzing legal documents")

if __name__ == "__main__":
    main()