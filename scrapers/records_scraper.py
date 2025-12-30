"""Records data scraper."""
import time
from typing import List, Dict, Optional
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from pages.detail_page import DetailPage
from utils.download_manager import DownloadManager
from utils.logger import setup_logger

logger = setup_logger()


class RecordsScraper:
    """Scraper for records data."""
    
    def __init__(self, driver: WebDriver, service_id: str = None):
        self.driver = driver
        self.detail_page = DetailPage(driver)
        self.service_id = service_id or "unknown"
        self.download_manager = None
        if service_id:
            self.download_manager = DownloadManager(driver, service_id)
    
    def scrape_records_data(self, max_downloads: Optional[int] = None) -> List[Dict]:
        """Scrape all records from the records section and extract document content as JSON.
        
        Args:
            max_downloads: Maximum number of records to extract content from (None = extract all)
        
        Returns:
            List of dictionaries containing record data with extracted content
        """
        logger.info("Starting records data scraping")
        
        # Select records section
        if not self.detail_page.select_section("records"):
            logger.error("Failed to select records section")
            return []
        
        # Extract all records data (catalog everything)
        records_data = self.detail_page.extract_records_data()
        logger.info(f"Cataloged {len(records_data)} records")
        
        # Always extract content from records (click, open iframe, extract data)
        # Use max_downloads to limit if specified, otherwise extract all
        extract_count = 0
        if records_data:
            extract_count = min(max_downloads, len(records_data)) if max_downloads is not None else len(records_data)
            logger.info(f"Extracting content from {extract_count} out of {len(records_data)} records")
            
            # Get the DataGrid again to access row elements
            try:
                from pages.detail_page import DetailPage
                datagrid = self.detail_page.wait_helper.wait_for_element(
                    DetailPage.RECORDS_DATAGRID, timeout=10
                )
                rows = datagrid.find_elements(*DetailPage.RECORDS_ROW)
                
                for i in range(extract_count):
                    record_data = records_data[i]
                    record_title = record_data.get("title", f"record_{i}")
                    row_id = record_data.get("row_id")
                    
                    try:
                        # Open and extract content from the record document
                        if row_id and i < len(rows):
                            row_element = rows[i]
                            success, iframe_url, content = self.detail_page.open_record_document(
                                row_element, record_title, row_id
                            )
                            
                            if success and iframe_url:
                                record_data["iframe_url"] = iframe_url
                                
                                if content:
                                    # Store extracted content as JSON string
                                    # The content is expected to be in JSON format
                                    try:
                                        import json
                                        # Try to parse as JSON to validate
                                        parsed_content = json.loads(content) if content.strip().startswith(('{', '[')) else content
                                        record_data["document_content"] = parsed_content if isinstance(parsed_content, (dict, list)) else {"raw_content": content}
                                        record_data["extraction_status"] = "success"
                                        logger.info(f"Successfully extracted content from record: {record_title}")
                                    except json.JSONDecodeError:
                                        # If not valid JSON, store as text/structured data
                                        record_data["document_content"] = {"text_content": content}
                                        record_data["extraction_status"] = "success"
                                        logger.info(f"Extracted text content from record: {record_title}")
                                else:
                                    record_data["document_content"] = None
                                    record_data["extraction_status"] = "no_content"
                                    logger.warning(f"No content extracted from record: {record_title} (iframe URL saved)")
                            else:
                                record_data["iframe_url"] = None
                                record_data["document_content"] = None
                                record_data["extraction_status"] = "failed"
                                logger.warning(f"Failed to open record document: {record_title}")
                        else:
                            record_data["iframe_url"] = None
                            record_data["document_content"] = None
                            record_data["extraction_status"] = "skipped"
                            logger.warning(f"Could not extract record {i}: row_id or element not found")
                        
                        # Add delay between extractions
                        if i < extract_count - 1:
                            time.sleep(1)
                            
                    except Exception as e:
                        logger.error(f"Error extracting record {i} ({record_title}): {str(e)}")
                        record_data["extraction_status"] = "error"
                        record_data["extraction_error"] = str(e)
                        continue
                
                # Mark remaining records as "cataloged_only"
                for i in range(extract_count, len(records_data)):
                    records_data[i]["extraction_status"] = "cataloged_only"
                    records_data[i]["iframe_url"] = None
                    records_data[i]["document_content"] = None
                    logger.debug(f"Record {i} ({records_data[i].get('title')}) cataloged but not extracted (limit reached)")
                
            except Exception as e:
                logger.error(f"Error during record extraction process: {str(e)}")
                # Mark all as cataloged_only if extraction process fails
                for record in records_data:
                    record["extraction_status"] = "cataloged_only"
                    record["iframe_url"] = None
                    record["document_content"] = None
        
        extracted_count = sum(1 for r in records_data if r.get("extraction_status") in ["success", "no_content"])
        logger.info(f"Completed records scraping: {len(records_data)} records cataloged, {extracted_count} extracted")
        return records_data





