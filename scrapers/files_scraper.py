"""Files data scraper."""
import time
from typing import List, Dict, Optional
from selenium.webdriver.remote.webdriver import WebDriver
from pages.detail_page import DetailPage
from utils.download_manager import DownloadManager
from utils.logger import setup_logger

logger = setup_logger()


class FilesScraper:
    """Scraper for files section data."""
    
    def __init__(self, driver: WebDriver, service_id: str = None):
        self.driver = driver
        self.detail_page = DetailPage(driver)
        self.service_id = service_id or "unknown"
        self.download_manager = None
        if service_id:
            self.download_manager = DownloadManager(driver, service_id)
    
    def scrape_files_data(self, max_downloads: Optional[int] = None) -> List[Dict]:
        """Scrape all files data and extract iframe URLs (no local downloads).
        
        Args:
            max_downloads: Maximum number of files to extract URLs from (None = extract all)
        
        Returns:
            List of dictionaries containing file data with iframe URLs
        """
        logger.info("Starting files data scraping")
        
        # Select files section
        if not self.detail_page.select_section("files"):
            logger.warning("Failed to select files section (Files tab may not be available)")
            return []
        
        # Extract all files data with iframe URLs (catalog everything)
        files_data = self.detail_page.extract_files_data()
        logger.info(f"Cataloged {len(files_data)} files with iframe URLs")
        
        # All files should already have iframe_url extracted by extract_files_data()
        # Just mark status based on whether iframe_url exists
        for file_data in files_data:
            if file_data.get("iframe_url"):
                file_data["extraction_status"] = "success"
            else:
                file_data["extraction_status"] = "no_url"
        
        logger.info(f"Completed files scraping: {len(files_data)} files cataloged")
        return files_data





