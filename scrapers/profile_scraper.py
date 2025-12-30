"""Profile data scraper."""
from selenium.webdriver.remote.webdriver import WebDriver
from pages.detail_page import DetailPage
from utils.logger import setup_logger

logger = setup_logger()


class ProfileScraper:
    """Scraper for profile section data."""
    
    def __init__(self, driver: WebDriver):
        self.detail_page = DetailPage(driver)
    
    def scrape_profile_data(self) -> dict:
        """Scrape all profile data from the profile section.
        
        Returns:
            Dictionary containing profile data organized by sections
        """
        logger.info("Starting profile data scraping")
        
        # Select profile section
        if not self.detail_page.select_section("profile"):
            logger.error("Failed to select profile section")
            return {}
        
        # Extract profile data
        profile_data = self.detail_page.extract_profile_data()
        
        logger.info(f"Scraped profile data with {len(profile_data)} sections")
        return profile_data





