"""Messages data scraper."""
from selenium.webdriver.remote.webdriver import WebDriver
from pages.detail_page import DetailPage
from utils.logger import setup_logger

logger = setup_logger()


class MessagesScraper:
    """Scraper for messages stream data."""
    
    def __init__(self, driver: WebDriver):
        self.detail_page = DetailPage(driver)
    
    def scrape_messages_data(self) -> list:
        """Scrape all messages from the messages section.
        
        Returns:
            List of dictionaries containing message data (sender, text, timestamp)
        """
        logger.info("Starting messages data scraping")
        
        # Select messages section
        if not self.detail_page.select_section("messages"):
            logger.error("Failed to select messages section")
            return []
        
        # Extract messages data
        messages_data = self.detail_page.extract_messages_data()
        
        logger.info(f"Scraped {len(messages_data)} messages")
        return messages_data





