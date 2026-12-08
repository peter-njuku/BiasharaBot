import os

from dotenv import load_dotenv

load_dotenv()
from supabase import Client, create_client

DATABASE_URL = os.getenv("DATABASE_URL")
SERVICE_ROLE_KEY = os.getenv("SERVICE_ROLE_KEY")

supabase: Client = create_client(DATABASE_URL, SERVICE_ROLE_KEY)
