"""
Setup PostgreSQL database for LangGraph checkpointing
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
from dotenv import load_dotenv
env_path = project_root / '.env'
if env_path.exists():
    load_dotenv(env_path)
    print(f"📄 Loaded environment from: {env_path}")
else:
    print(f"⚠️  .env file not found at: {env_path}")
    print("   Using system environment variables only")

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from src.config import Config


def parse_postgres_url(url: str) -> dict:
    """Parse PostgreSQL connection URL into components"""
    # Handle postgresql:// or postgres://
    if url.startswith('postgresql://'):
        url = url.replace('postgresql://', '')
    elif url.startswith('postgres://'):
        url = url.replace('postgres://', '')
    
    # Split into user:pass@host:port/dbname
    if '@' in url:
        auth, rest = url.split('@', 1)
        if ':' in auth:
            user, password = auth.split(':', 1)
        else:
            user = auth
            password = ''
    else:
        user = ''
        password = ''
        rest = url
    
    # Split host:port/dbname
    if '/' in rest:
        host_port, dbname = rest.split('/', 1)
    else:
        host_port = rest
        dbname = ''
    
    # Split host:port
    if ':' in host_port:
        host, port = host_port.split(':', 1)
        try:
            port = int(port)
        except ValueError:
            port = 5432
    else:
        host = host_port
        port = 5432
    
    return {
        'user': user,
        'password': password,
        'host': host,
        'port': port,
        'dbname': dbname
    }


def setup_database():
    """Create database and tables for checkpointing"""
    try:
        # Parse connection string
        conn_str = Config.POSTGRES_URL
        
        # Debug: Show what we got (mask password)
        debug_str = conn_str
        if '@' in conn_str and ':' in conn_str.split('@')[0]:
            user_pass = conn_str.split('@')[0]
            if ':' in user_pass:
                user, _ = user_pass.split(':', 1)
                debug_str = conn_str.replace(user_pass, f"{user}:***")
        print(f"🔍 Checking PostgreSQL URL: {debug_str[:80]}...")
        
        # Check if using default placeholder (more specific checks)
        default_patterns = [
            "postgresql://user:pass@localhost",
            "postgresql://user:password@localhost",
            "postgres://user:pass@localhost",
            "postgres://user:password@localhost"
        ]
        
        # Only skip if it's clearly a placeholder (contains "user:pass" or "user:password" literally)
        is_default = any(pattern in conn_str for pattern in default_patterns) or not conn_str or conn_str.strip() == ""
        
        if is_default:
            print("⚠️  PostgreSQL not configured. Using default connection string.")
            print(f"   Current value: {conn_str}")
            print("\n📝 PostgreSQL is OPTIONAL for development.")
            print("   The analyzer will work without it (just without checkpointing).")
            print("\n💡 To set up PostgreSQL:")
            print("   1. Install PostgreSQL: https://www.postgresql.org/download/")
            print("   2. Update POSTGRES_URL in your .env file:")
            print("      POSTGRES_URL=postgresql://username:password@localhost:5432/langgraph")
            print("   3. Make sure .env file is in the project root directory")
            print("\n✅ Continuing without database setup...")
            return
        
        # Parse the connection URL
        try:
            conn_params = parse_postgres_url(conn_str)
            print(f"🔗 Connecting to PostgreSQL...")
            print(f"   Host: {conn_params['host']}")
            print(f"   Port: {conn_params['port']}")
            print(f"   User: {conn_params['user']}")
            print(f"   Database: {conn_params['dbname'] or 'langgraph (will be created)'}")
        except Exception as e:
            print(f"❌ Error parsing PostgreSQL URL: {e}")
            print(f"   URL received: {conn_str[:50]}..." if len(conn_str) > 50 else f"   URL received: {conn_str}")
            print("   Expected format: postgresql://user:password@host:port/dbname")
            return
        
        # Connect to postgres database to create langgraph database
        try:
            admin_conn = psycopg2.connect(
                host=conn_params['host'],
                port=conn_params['port'],
                user=conn_params['user'],
                password=conn_params['password'],
                database='postgres'
            )
            print("✅ Connected to PostgreSQL server")
        except psycopg2.OperationalError as e:
            print(f"❌ Cannot connect to PostgreSQL: {e}")
            print(f"\n   Connection details:")
            print(f"   - Host: {conn_params['host']}")
            print(f"   - Port: {conn_params['port']}")
            print(f"   - User: {conn_params['user']}")
            print("\n📝 PostgreSQL is OPTIONAL for development.")
            print("   The analyzer will work without it (just without checkpointing).")
            print("\n💡 Troubleshooting:")
            print("   1. Make sure PostgreSQL is installed and running")
            print("   2. Check if PostgreSQL service is started")
            print("   3. Verify the connection details in your .env file")
            print("   4. Check firewall settings")
            print("\n✅ You can continue without database setup.")
            return
        
        admin_conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = admin_conn.cursor()
        
        # Create database if it doesn't exist
        dbname = conn_params['dbname'] or 'langgraph'
        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute(f'CREATE DATABASE "{dbname}"')
            print(f"✅ Database '{dbname}' created successfully")
        else:
            print(f"ℹ️  Database '{dbname}' already exists")
        
        cursor.close()
        admin_conn.close()
        
        # Connect to langgraph database and create tables
        try:
            conn = psycopg2.connect(
                host=conn_params['host'],
                port=conn_params['port'],
                user=conn_params['user'],
                password=conn_params['password'],
                database=dbname
            )
            conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
            cursor = conn.cursor()
            
            # LangGraph checkpointing tables will be created automatically on first use
            # But we can create them manually if needed
            print("✅ Database setup complete. LangGraph will create checkpointing tables on first use.")
            
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"⚠️  Could not connect to database '{dbname}': {e}")
            print("   The database was created, but connection failed.")
            print("   LangGraph will create tables automatically on first use.")
        
    except Exception as e:
        print(f"⚠️  Error setting up database: {e}")
        print("\n📝 PostgreSQL is OPTIONAL for development.")
        print("   The analyzer will work without it (just without checkpointing).")
        print("\n✅ You can continue without database setup.")
        return


if __name__ == "__main__":
    setup_database()

