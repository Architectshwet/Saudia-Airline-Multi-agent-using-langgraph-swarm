import os

from dotenv import load_dotenv

load_dotenv()

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.1")
OPENAI_TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0.1"))

# Database Configuration
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "saudia_tc_db")
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")

# Saudia API Configuration
SAUDIA_BASE_URL = os.getenv("SAUDIA_BASE_URL", "https://dapi-uat.dcloud.saudia.com")
SAUDIA_REDIRECTION_BASE_URL = os.getenv("SAUDIA_REDIRECTION_BASE_URL", "https://checkin-develop.dcloud.saudia.com")
SAUDIA_CLIENT_ID = os.getenv("SAUDIA_CLIENT_ID", "")
SAUDIA_CLIENT_SECRET = os.getenv("SAUDIA_CLIENT_SECRET", "")
SAUDIA_SCOPE = os.getenv("SAUDIA_SCOPE", "")

# SerpAPI Configuration
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")

# Sitecore API Configuration
SITECORE_API_KEY = os.getenv("SITECORE_API_KEY", "")

# CORS Configuration
CORS_ALLOWED_ORIGINS = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000")

# AccuWeather API Configuration
ACCUWEATHER_API_KEY = os.getenv("ACCUWEATHER_API_KEY", "")
ACCUWEATHER_BASE_URL = os.getenv("ACCUWEATHER_BASE_URL", "https://dataservice.accuweather.com")

# RAG API Configuration
RAG_API_URL = os.getenv("RAG_API_URL", "")

# SMTP Email Configuration
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "")

# Langfuse Configuration (Optional)
LANGFUSE_ENABLED = os.getenv("LANGFUSE_ENABLED", "false").lower() == "true"
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
