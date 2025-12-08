"""
Local run for testing
Usage:
1. Create .env file with your iLovePDF keys
2. Install dependencies: pip install -r requirements.txt
3. Run: python run_local.py
"""
import os
from dotenv import load_dotenv

# Load variables from .env
load_dotenv()

# Check for keys
if not os.getenv('ILOVEPDF_PUBLIC_KEY') or not os.getenv('ILOVEPDF_SECRET_KEY'):
    print("⚠️  ERROR: API keys not found!")
    print("Create .env file based on .env.example")
    exit(1)

print("✅ API keys loaded")
print("🚀 Starting server at http://localhost:8000")

from app import app
app.run(host='0.0.0.0', port=8000, debug=True)

