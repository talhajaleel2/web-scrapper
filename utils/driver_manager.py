"""WebDriver management utility."""
import os
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from config.settings import (
    HEADLESS, IMPLICIT_WAIT, PAGE_LOAD_TIMEOUT,
    WINDOW_WIDTH, WINDOW_HEIGHT, BROWSER, PROXY, PROXY_TYPE
)
from utils.logger import setup_logger

logger = setup_logger()


def _find_cached_chromedriver() -> str:
    """Find cached ChromeDriver in webdriver_manager cache directory.
    
    Returns:
        Path to cached chromedriver if found, None otherwise
    """
    import os
    from pathlib import Path as P
    
    # Check webdriver_manager cache location
    cache_base = P.home() / ".wdm" / "drivers" / "chromedriver"
    
    if cache_base.exists():
        # Find the most recent chromedriver version
        for version_dir in sorted(cache_base.glob("*"), reverse=True):
            if version_dir.is_dir():
                # Look for chromedriver executable in subdirectories
                for possible_path in version_dir.rglob("chromedriver*"):
                    if possible_path.is_file():
                        # Verify it's actually a binary (not a text file like THIRD_PARTY_NOTICES)
                        if 'third_party' not in possible_path.name.lower() and \
                           'license' not in possible_path.name.lower():
                            try:
                                with open(possible_path, 'rb') as f:
                                    first_bytes = f.read(4)
                                    # ELF binary (Linux) or Mach-O (macOS) or PE (Windows)
                                    if first_bytes.startswith(b'\x7fELF') or \
                                       first_bytes.startswith(b'\xcf\xfa\xed\xfe') or \
                                       first_bytes.startswith(b'MZ'):
                                        # Make sure it's executable
                                        os.chmod(possible_path, 0o755)
                                        return str(possible_path)
                            except Exception:
                                pass
    
    return None


def _get_chromedriver_path() -> str:
    """Get the correct chromedriver executable path.
    
    Tries to use cached driver first, then attempts to download if needed.
    Falls back to system chromedriver if available.
    """
    # First, try to use cached driver if available (works offline)
    try:
        driver_path = ChromeDriverManager().install()
        driver_path_obj = Path(driver_path)
    except Exception as e:
        error_msg = str(e).lower()
        is_network_error = any(term in error_msg for term in [
            'name resolution', 'temporary failure', 'connection', 
            'network', 'could not reach', 'offline', 'resolve'
        ])
        
        if is_network_error:
            logger.warning(f"Network error getting ChromeDriver: {str(e)}")
            logger.info("Attempting to use cached or system ChromeDriver...")
        else:
            logger.warning(f"Error getting ChromeDriver: {str(e)}")
            logger.info("Attempting to use cached or system ChromeDriver...")
        
        # Try to find cached driver
        cached_driver = _find_cached_chromedriver()
        if cached_driver:
            logger.info(f"Using cached ChromeDriver: {cached_driver}")
            return cached_driver
        
        # Try system chromedriver as last resort
        import shutil
        system_chromedriver = shutil.which("chromedriver")
        if system_chromedriver:
            logger.info(f"Using system ChromeDriver: {system_chromedriver}")
            return system_chromedriver
        
        # If all else fails, raise the original error
        if is_network_error:
            raise Exception(
                f"Could not find ChromeDriver. Network connectivity issue: {str(e)}. "
                "Please ensure you have internet connectivity to download ChromeDriver, "
                "or install ChromeDriver manually and ensure it's in your PATH."
            )
        else:
            raise Exception(
                f"Could not find ChromeDriver: {str(e)}. "
                "Please check your ChromeDriver installation."
            )
    
    driver_path_obj = Path(driver_path)
    
    # If the returned path points to a directory, look for chromedriver inside
    if driver_path_obj.is_dir():
        chromedriver_path = driver_path_obj / "chromedriver"
        if chromedriver_path.exists():
            os.chmod(chromedriver_path, 0o755)  # Make executable
            return str(chromedriver_path)
    
    # If it's a file but not the right one (like THIRD_PARTY_NOTICES), find chromedriver in parent dir
    if driver_path_obj.is_file():
        parent_dir = driver_path_obj.parent
        chromedriver_path = parent_dir / "chromedriver"
        if chromedriver_path.exists() and chromedriver_path.is_file():
            os.chmod(chromedriver_path, 0o755)  # Make executable
            return str(chromedriver_path)
    
    # If it's the chromedriver file itself, make sure it's executable
    if driver_path_obj.exists() and driver_path_obj.is_file():
        # Check if filename contains 'chromedriver' and not 'THIRD_PARTY' or 'LICENSE'
        if 'chromedriver' in driver_path_obj.name.lower() and \
           'third_party' not in driver_path_obj.name.lower() and \
           'license' not in driver_path_obj.name.lower():
            os.chmod(driver_path_obj, 0o755)  # Make executable
            return str(driver_path_obj)
    
    # Fallback: search in parent directory
    if driver_path_obj.exists():
        parent_dir = driver_path_obj.parent if driver_path_obj.is_file() else driver_path_obj
        for possible_name in ["chromedriver", "chromedriver.exe"]:
            possible_path = parent_dir / possible_name
            if possible_path.exists() and possible_path.is_file():
                # Make sure it's not a text file (like THIRD_PARTY_NOTICES)
                if 'third_party' not in possible_path.name.lower() and \
                   'license' not in possible_path.name.lower():
                    os.chmod(possible_path, 0o755)  # Make executable
                    return str(possible_path)
    
    return driver_path


def create_driver(browser: str = BROWSER):
    """Create and configure WebDriver instance."""
    driver = None
    
    try:
        if browser.lower() == "chrome":
            options = ChromeOptions()
            if HEADLESS:
                options.add_argument("--headless=new")  # Use new headless mode for better download support
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument(f"--window-size={WINDOW_WIDTH},{WINDOW_HEIGHT}")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Configure download preferences
            from config.settings import DOWNLOAD_DIR
            download_prefs = {
                "download.default_directory": str(DOWNLOAD_DIR),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": False,
                "safebrowsing.disable_download_protection": True,
                "profile.default_content_setting_values.automatic_downloads": 1,
            }
            options.add_experimental_option("prefs", download_prefs)
            
            # Configure proxy if provided
            if PROXY:
                logger.info(f"Configuring proxy: {PROXY}")
                options.add_argument(f"--proxy-server={PROXY}")
            
            driver_path = _get_chromedriver_path()
            service = ChromeService(driver_path)
            driver = webdriver.Chrome(service=service, options=options)
            
        elif browser.lower() == "firefox":
            options = FirefoxOptions()
            if HEADLESS:
                options.add_argument("--headless")
            options.set_preference("general.useragent.override", 
                                  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            
            # Configure proxy if provided
            if PROXY:
                logger.info(f"Configuring proxy: {PROXY}")
                # Parse proxy URL to extract host and port
                if PROXY.startswith("http://") or PROXY.startswith("https://"):
                    proxy_parts = PROXY.replace("http://", "").replace("https://", "").split("@")
                    if len(proxy_parts) == 2:  # Has authentication
                        auth, host_port = proxy_parts
                        username, password = auth.split(":")
                        options.set_preference("network.proxy.username", username)
                        options.set_preference("network.proxy.password", password)
                        host, port = host_port.split(":")
                    else:  # No authentication
                        host, port = proxy_parts[0].split(":")
                    options.set_preference("network.proxy.type", 1)  # Manual proxy
                    options.set_preference("network.proxy.http", host)
                    options.set_preference("network.proxy.http_port", int(port))
                    options.set_preference("network.proxy.ssl", host)
                    options.set_preference("network.proxy.ssl_port", int(port))
                elif PROXY.startswith("socks5://"):
                    proxy_parts = PROXY.replace("socks5://", "").split("@")
                    if len(proxy_parts) == 2:  # Has authentication
                        auth, host_port = proxy_parts
                        username, password = auth.split(":")
                        options.set_preference("network.proxy.socks_username", username)
                        options.set_preference("network.proxy.socks_password", password)
                        host, port = host_port.split(":")
                    else:
                        host, port = proxy_parts[0].split(":")
                    options.set_preference("network.proxy.type", 1)
                    options.set_preference("network.proxy.socks", host)
                    options.set_preference("network.proxy.socks_port", int(port))
            
            service = FirefoxService(GeckoDriverManager().install())
            driver = webdriver.Firefox(service=service, options=options)
            driver.set_window_size(WINDOW_WIDTH, WINDOW_HEIGHT)
            
        elif browser.lower() == "edge":
            options = EdgeOptions()
            if HEADLESS:
                options.add_argument("--headless")
            options.add_argument(f"--window-size={WINDOW_WIDTH},{WINDOW_HEIGHT}")
            
            # Configure proxy if provided (Edge uses same proxy syntax as Chrome)
            if PROXY:
                logger.info(f"Configuring proxy: {PROXY}")
                options.add_argument(f"--proxy-server={PROXY}")
            
            service = EdgeService(EdgeChromiumDriverManager().install())
            driver = webdriver.Edge(service=service, options=options)
        else:
            raise ValueError(f"Unsupported browser: {browser}")
        
        # Configure timeouts
        driver.implicitly_wait(IMPLICIT_WAIT)
        driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
        
        logger.info(f"Successfully created {browser} driver")
        return driver
        
    except Exception as e:
        logger.error(f"Error creating driver: {str(e)}")
        raise


def quit_driver(driver) -> None:
    """Safely quit WebDriver instance."""
    try:
        if driver:
            driver.quit()
            logger.info("Driver closed successfully")
    except Exception as e:
        logger.error(f"Error closing driver: {str(e)}")

