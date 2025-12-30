"""Configuration settings for the web scraper."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables (override=True ensures .env values override system env vars)
load_dotenv(override=True)

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Website Configuration
BASE_URL = os.getenv("BASE_URL", "")
LOGIN_URL = os.getenv("LOGIN_URL", f"{BASE_URL}/login" if BASE_URL else "")

# Validate required configuration
if not BASE_URL:
    import warnings
    warnings.warn(
        "BASE_URL is not set in environment variables. "
        "Please create a .env file with BASE_URL, LOGIN_EMAIL (or USERNAME), and PASSWORD. "
        "See .env.example for reference.",
        UserWarning
    )

# Credentials
# Use LOGIN_EMAIL first to avoid conflict with system USERNAME env var
# Fallback to USERNAME for backward compatibility
LOGIN_EMAIL = os.getenv("LOGIN_EMAIL", "") or os.getenv("USERNAME", "")
USERNAME = LOGIN_EMAIL  # Keep USERNAME for backward compatibility with existing code
PASSWORD = os.getenv("PASSWORD", "")
MFA_TOKEN = os.getenv("MFA_TOKEN", "")  # For first-time login bypass

# Selenium Configuration
HEADLESS = os.getenv("HEADLESS", "False").lower() == "true"
IMPLICIT_WAIT = int(os.getenv("IMPLICIT_WAIT", "10"))
EXPLICIT_WAIT = int(os.getenv("EXPLICIT_WAIT", "30"))
PAGE_LOAD_TIMEOUT = int(os.getenv("PAGE_LOAD_TIMEOUT", "60"))

# Browser Configuration
BROWSER = os.getenv("BROWSER", "chrome")  # chrome, firefox, edge
WINDOW_WIDTH = int(os.getenv("WINDOW_WIDTH", "1920"))
WINDOW_HEIGHT = int(os.getenv("WINDOW_HEIGHT", "1080"))

# Proxy Configuration (optional)
# Format: http://host:port or http://username:password@host:port
# Examples:
#   PROXY=http://proxy.example.com:8080
#   PROXY=http://user:pass@proxy.example.com:8080
#   PROXY=socks5://proxy.example.com:1080
PROXY = os.getenv("PROXY", "")  # Leave empty if not using proxy
PROXY_TYPE = os.getenv("PROXY_TYPE", "http")  # http, https, socks5

# Scraping Configuration
TABS = ["Awaiting Response", "Booked", "Accepted"]  # Only these 3 tabs to scrape
SECTIONS = ["profile", "messages", "records", "files"]

# Download Configuration
DOWNLOAD_DIR = DATA_DIR / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Data export
EXPORT_FORMAT = os.getenv("EXPORT_FORMAT", "json")  # json, csv, xlsx





