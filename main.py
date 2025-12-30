"""Main script to run the web scraper."""
import json
import time
import argparse
from pathlib import Path
from datetime import datetime
from utils.driver_manager import create_driver, quit_driver
from pages.login_page import LoginPage
from pages.dashboard_page import DashboardPage
from scrapers.profile_scraper import ProfileScraper
from scrapers.messages_scraper import MessagesScraper
from scrapers.records_scraper import RecordsScraper
from scrapers.files_scraper import FilesScraper
from config.settings import DATA_DIR, TABS
from utils.logger import setup_logger

logger = setup_logger()


class WebScraper:
    """Main scraper class that orchestrates the scraping process."""
    
    def __init__(self, max_documents_per_report: int = None, max_files_to_download: int = None):
        self.driver = None
        self.login_page = None
        self.dashboard_page = None
        self.max_documents_per_report = max_documents_per_report
        self.max_files_to_download = max_files_to_download
    
    def initialize(self):
        """Initialize driver and page objects."""
        logger.info("Initializing scraper")
        self.driver = create_driver()
        self.login_page = LoginPage(self.driver)
        self.dashboard_page = DashboardPage(self.driver)
    
    def login(self):
        """Perform login."""
        logger.info("Starting login process")
        self.login_page.login()
        logger.info("Login successful")
    
    def scrape_tab_data(self, tab_name: str, max_items: int = None) -> dict:
        """Scrape data for a specific tab, including detail data for each service request."""
        logger.info(f"Scraping data for tab: {tab_name}")
        
        # Select the tab (includes 2-second wait for data to load)
        if not self.dashboard_page.select_tab(tab_name):
            logger.error(f"Failed to select tab: {tab_name}")
            return {}
        
        # Extract all service request items from the list
        logger.info(f"Extracting service request items from {tab_name} tab")
        service_requests_data = self.dashboard_page.get_all_service_requests_data()
        
        # Limit to max_items if specified (for testing)
        if max_items and max_items > 0:
            original_count = len(service_requests_data)
            service_requests_data = service_requests_data[:max_items]
            logger.info(f"Limited scraping to first {len(service_requests_data)} out of {original_count} items for testing")
        
        # Initialize scrapers for detail data (create new instances per service request for download manager)
        profile_scraper = ProfileScraper(self.driver)
        messages_scraper = MessagesScraper(self.driver)
        
        # For each service request, extract profile, messages, records, and files
        for i, service_request in enumerate(service_requests_data):
            service_id = service_request.get("service_id")
            logger.info(f"Processing service request {i+1}/{len(service_requests_data)}: ID {service_id}")
            
            try:
                # Select this service request item
                if not self.dashboard_page.select_service_request_by_index(i):
                    logger.error(f"Failed to select service request at index {i}")
                    service_request["profile"] = {}
                    service_request["messages"] = []
                    service_request["records"] = []
                    service_request["files"] = []
                    continue
                
                # Wait for detail view to load
                logger.info("Waiting for detail view to load...")
                time.sleep(2)
                
                # Extract profile data
                logger.info(f"Extracting profile data for service ID {service_id}")
                service_request["profile"] = profile_scraper.scrape_profile_data()
                
                # Extract messages data
                logger.info(f"Extracting messages data for service ID {service_id}")
                service_request["messages"] = messages_scraper.scrape_messages_data()
                
                # Initialize records and files scrapers with service_id for download management
                records_scraper = RecordsScraper(self.driver, service_id=service_id)
                files_scraper = FilesScraper(self.driver, service_id=service_id)
                
                # Extract records data (extract all by default, limit if max_documents_per_report is set)
                logger.info(f"Extracting records data for service ID {service_id}")
                logger.info(f"  - Max documents to extract: {self.max_documents_per_report if self.max_documents_per_report else 'All (no limit)'}")
                service_request["records"] = records_scraper.scrape_records_data(
                    max_downloads=self.max_documents_per_report  # None = extract all, number = limit
                )
                
                # Extract files data (catalog all, download up to limit)
                logger.info(f"Extracting files data for service ID {service_id}")
                logger.info(f"  - Max files to download: {self.max_files_to_download}")
                service_request["files"] = files_scraper.scrape_files_data(
                    max_downloads=self.max_files_to_download
                )
                
                logger.info(f"Successfully extracted all data for service ID {service_id}")
                
            except Exception as e:
                logger.error(f"Error extracting detail data for service request {i}: {str(e)}")
                service_request["profile"] = {}
                service_request["messages"] = []
                service_request["records"] = []
                service_request["files"] = []
                # Continue to next service request
                continue
        
        # Prepare tab data structure
        tab_data = {
            "tab_name": tab_name,
            "scraped_at": datetime.now().isoformat(),
            "total_items": len(service_requests_data),
            "service_requests": service_requests_data
        }
        
        logger.info(f"Completed scraping {tab_name} tab: {len(service_requests_data)} service requests")
        
        return tab_data
    
    def scrape_all_tabs(self, max_items_per_tab: int = None) -> dict:
        """Scrape data from all tabs.
        
        Args:
            max_items_per_tab: Maximum number of service requests to scrape per tab (for testing)
        """
        logger.info("Starting to scrape all tabs")
        all_data = {}
        
        for i, tab in enumerate(TABS):
            try:
                logger.info(f"Processing tab {i+1}/{len(TABS)}: {tab}")
                tab_data = self.scrape_tab_data(tab, max_items=max_items_per_tab)
                all_data[tab] = tab_data
                
                # Wait 2 seconds before moving to next tab (except for last tab)
                if i < len(TABS) - 1:
                    logger.info("Waiting 2 seconds before moving to next tab...")
                    time.sleep(2)
                    
            except Exception as e:
                logger.error(f"Error scraping tab {tab}: {str(e)}")
                all_data[tab] = {"error": str(e)}
                # Still wait before next tab
                if i < len(TABS) - 1:
                    logger.info("Waiting 2 seconds before moving to next tab...")
                    time.sleep(2)
        
        return all_data
    
    def save_data(self, data: dict, filename: str = None):
        """Save scraped data to file."""
        if not filename:
            filename = f"scraped_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        filepath = DATA_DIR / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Data saved to: {filepath}")
        
        # Also create a file catalog with all available files (records + files)
        self.save_file_catalog(data, filename)
        
        return filepath
    
    def save_file_catalog(self, data: dict, base_filename: str = None):
        """Save a catalog file listing all available files (records and files) with their metadata.
        
        This catalog includes all files that CAN be scraped, regardless of download limits.
        """
        try:
            catalog_filename = base_filename.replace('.json', '_file_catalog.json') if base_filename else f"file_catalog_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            catalog_filepath = DATA_DIR / catalog_filename
            
            catalog = {
                "catalog_created_at": datetime.now().isoformat(),
                "description": "Complete catalog of all files (records and files) available for download",
                "download_limits_applied": {
                    "max_documents_per_report": self.max_documents_per_report,
                    "max_files_to_download": self.max_files_to_download
                },
                "files": {
                    "records": [],
                    "files": []
                }
            }
            
            # Extract all records and files from the data structure
            for tab_name, tab_data in data.items():
                if isinstance(tab_data, dict) and "service_requests" in tab_data:
                    for service_request in tab_data["service_requests"]:
                        service_id = service_request.get("service_id", "unknown")
                        
                        # Catalog all records
                        records = service_request.get("records", [])
                        for record in records:
                            catalog["files"]["records"].append({
                                "service_id": service_id,
                                "tab_name": tab_name,
                                "record_index": record.get("record_index"),
                                "row_id": record.get("row_id"),
                                "title": record.get("title"),
                                "iframe_url": record.get("iframe_url"),
                                "extraction_status": record.get("extraction_status", "cataloged_only"),
                                "has_content": record.get("document_content") is not None
                            })
                        
                        # Catalog all files
                        files = service_request.get("files", [])
                        for file_item in files:
                            catalog["files"]["files"].append({
                                "service_id": service_id,
                                "tab_name": tab_name,
                                "file_index": file_item.get("file_index"),
                                "name": file_item.get("name"),
                                "url": file_item.get("url"),
                                "iframe_url": file_item.get("iframe_url"),
                                "size": file_item.get("size"),
                                "upload_date": file_item.get("upload_date"),
                                "extraction_status": file_item.get("extraction_status", "cataloged_only")
                            })
            
            # Add summary statistics
            catalog["summary"] = {
                "total_records_cataloged": len(catalog["files"]["records"]),
                "total_files_cataloged": len(catalog["files"]["files"]),
                "records_extracted": sum(1 for r in catalog["files"]["records"] if r.get("extraction_status") == "success"),
                "files_extracted": sum(1 for f in catalog["files"]["files"] if f.get("extraction_status") == "success" and f.get("iframe_url")),
                "records_with_content": sum(1 for r in catalog["files"]["records"] if r.get("has_content")),
                "records_cataloged_only": sum(1 for r in catalog["files"]["records"] if r.get("extraction_status") == "cataloged_only"),
                "files_cataloged_only": sum(1 for f in catalog["files"]["files"] if f.get("extraction_status") == "cataloged_only")
            }
            
            # Save catalog
            with open(catalog_filepath, 'w', encoding='utf-8') as f:
                json.dump(catalog, f, indent=2, ensure_ascii=False)
            
            logger.info(f"File catalog saved to: {catalog_filepath}")
            logger.info(f"Catalog summary: {catalog['summary']['total_records_cataloged']} records, "
                       f"{catalog['summary']['total_files_cataloged']} files cataloged | "
                       f"{catalog['summary']['records_extracted']} records extracted, "
                       f"{catalog['summary']['files_extracted']} files with URLs extracted")
            
            return catalog_filepath
            
        except Exception as e:
            logger.error(f"Error saving file catalog: {str(e)}")
            return None
    
    def cleanup(self):
        """Cleanup resources."""
        logger.info("Cleaning up resources")
        if self.driver:
            quit_driver(self.driver)
    
    def run(self, scrape_all: bool = True, tab_name: str = None, max_items: int = None):
        """Run the scraper."""
        try:
            self.initialize()
            self.login()
            
            if scrape_all:
                data = self.scrape_all_tabs(max_items_per_tab=max_items)
            elif tab_name:
                data = {tab_name: self.scrape_tab_data(tab_name, max_items=max_items)}
            else:
                data = self.scrape_all_tabs(max_items_per_tab=max_items)
            
            self.save_data(data)
            logger.info("Scraping completed successfully")
            
        except Exception as e:
            logger.error(f"Error during scraping: {str(e)}")
            raise
        finally:
            self.cleanup()


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Web scraper for AIDA service requests",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape all tabs, catalog all files but don't download any
  python main.py

  # Download max 5 records per service request, max 3 files per service request
  python main.py --max-documents-per-report 5 --max-files-to-download 3

  # Scrape only "Awaiting Response" tab with download limits
  python main.py --tab "Awaiting Response" --max-documents-per-report 10 --max-files-to-download 5

  # Test mode: scrape only first 2 items from "Awaiting Response" tab
  python main.py --tab "Awaiting Response" --test 2
        """
    )
    
    parser.add_argument(
        "--tab",
        type=str,
        help="Specific tab to scrape (e.g., 'Awaiting Response', 'Booked', 'Accepted'). If not specified, all tabs will be scraped."
    )
    
    parser.add_argument(
        "--max-documents-per-report",
        type=int,
        default=None,
        help="Maximum number of documents (records) to download per service request. All records will still be cataloged. If not specified, no documents will be downloaded."
    )
    
    parser.add_argument(
        "--max-files-to-download",
        type=int,
        default=None,
        help="Maximum number of files to download per service request (from Files tab). All files will still be cataloged. If not specified, no files will be downloaded."
    )
    
    parser.add_argument(
        "--test",
        type=int,
        metavar="N",
        default=None,
        help="Test mode: scrape only first N service requests per tab (e.g., --test 2 for first 2 items). Useful for quick testing."
    )
    
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_arguments()
    
    # Create scraper with download limits
    scraper = WebScraper(
        max_documents_per_report=args.max_documents_per_report,
        max_files_to_download=args.max_files_to_download
    )
    
    # Log download limits
    if args.max_documents_per_report is not None:
        logger.info(f"Max documents per report: {args.max_documents_per_report}")
    else:
        logger.info("Max documents per report: None (catalog only, no downloads)")
    
    if args.max_files_to_download is not None:
        logger.info(f"Max files to download: {args.max_files_to_download}")
    else:
        logger.info("Max files to download: None (catalog only, no downloads)")
    
    # Test mode: limit items for faster testing
    max_items = args.test if args.test else None
    if max_items:
        logger.info(f"TEST MODE: Scraping only first {max_items} service request(s) per tab")
    
    # Run scraper
    if args.tab:
        scraper.run(scrape_all=False, tab_name=args.tab, max_items=max_items)
    else:
        scraper.run(scrape_all=True, max_items=max_items)





