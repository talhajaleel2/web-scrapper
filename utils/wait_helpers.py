"""Wait and interaction helper utilities."""
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from config.settings import EXPLICIT_WAIT
from utils.logger import setup_logger

logger = setup_logger()


class WaitHelper:
    """Helper class for Selenium waits and interactions."""
    
    def __init__(self, driver: WebDriver, timeout: int = EXPLICIT_WAIT):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)
    
    def wait_for_element(self, locator: tuple, timeout: int = None) -> object:
        """Wait for element to be present."""
        wait_time = timeout or EXPLICIT_WAIT
        wait = WebDriverWait(self.driver, wait_time)
        try:
            return wait.until(EC.presence_of_element_located(locator))
        except TimeoutException:
            logger.error(f"Element not found: {locator}")
            raise
    
    def wait_for_clickable(self, locator: tuple, timeout: int = None) -> object:
        """Wait for element to be clickable."""
        wait_time = timeout or EXPLICIT_WAIT
        wait = WebDriverWait(self.driver, wait_time)
        try:
            return wait.until(EC.element_to_be_clickable(locator))
        except TimeoutException:
            logger.error(f"Element not clickable: {locator}")
            raise
    
    def wait_for_visible(self, locator: tuple, timeout: int = None) -> object:
        """Wait for element to be visible."""
        wait_time = timeout or EXPLICIT_WAIT
        wait = WebDriverWait(self.driver, wait_time)
        try:
            return wait.until(EC.visibility_of_element_located(locator))
        except TimeoutException:
            logger.error(f"Element not visible: {locator}")
            raise
    
    def scroll_into_view(self, element) -> None:
        """Scroll element into view."""
        self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
    
    def scroll_container(self, container_element, pixels: int = 300) -> None:
        """Scroll within a specific container element."""
        self.driver.execute_script(
            f"arguments[0].scrollTop += {pixels};",
            container_element
        )
    
    def scroll_to_bottom_of_container(self, container_element) -> None:
        """Scroll to bottom of a scrollable container."""
        self.driver.execute_script(
            "arguments[0].scrollTop = arguments[0].scrollHeight;",
            container_element
        )
    
    def wait_for_page_load(self) -> None:
        """Wait for page to fully load."""
        self.wait.until(
            lambda driver: driver.execute_script("return document.readyState") == "complete"
        )
    
    def safe_click(self, locator: tuple, timeout: int = None) -> bool:
        """Safely click an element with retries."""
        try:
            element = self.wait_for_clickable(locator, timeout)
            self.scroll_into_view(element)
            element.click()
            return True
        except (TimeoutException, NoSuchElementException) as e:
            logger.warning(f"Failed to click element {locator}: {str(e)}")
            return False





