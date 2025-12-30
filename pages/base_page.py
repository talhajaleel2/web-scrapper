"""Base page class with common functionality."""
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from config.settings import BASE_URL, EXPLICIT_WAIT
from utils.wait_helpers import WaitHelper
from utils.logger import setup_logger

logger = setup_logger()


class BasePage:
    """Base page class for all page objects."""
    
    def __init__(self, driver: WebDriver):
        self.driver = driver
        self.wait_helper = WaitHelper(driver)
        self.base_url = BASE_URL
    
    def navigate_to(self, url: str) -> None:
        """Navigate to a specific URL."""
        # Validate URL
        if not url or not url.startswith(('http://', 'https://')):
            error_msg = (
                f"Invalid URL: '{url}'. URL must start with http:// or https://. "
                f"Please check your BASE_URL configuration in .env file."
            )
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        logger.info(f"Navigating to: {url}")
        self.driver.get(url)
        self.wait_helper.wait_for_page_load()
    
    def get_current_url(self) -> str:
        """Get current page URL."""
        return self.driver.current_url
    
    def get_page_title(self) -> str:
        """Get current page title."""
        return self.driver.title
    
    def wait_for_url_change(self, old_url: str, timeout: int = EXPLICIT_WAIT) -> bool:
        """Wait for URL to change from old URL."""
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda driver: driver.current_url != old_url
            )
            return True
        except:
            return False
    
    def execute_script(self, script: str, *args) -> object:
        """Execute JavaScript on the page."""
        return self.driver.execute_script(script, *args)
    
    def find_element_safe(self, locator: tuple) -> object:
        """Safely find element without raising exception."""
        try:
            return self.driver.find_element(*locator)
        except:
            return None
    
    def is_element_present(self, locator: tuple) -> bool:
        """Check if element is present on page."""
        return self.find_element_safe(locator) is not None





