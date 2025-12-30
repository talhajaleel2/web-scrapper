"""Detail page object for user details sections."""
import time
from typing import List, Dict, Optional, Tuple
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pages.base_page import BasePage
from utils.logger import setup_logger

logger = setup_logger()


class DetailPage(BasePage):
    """Page object for detail view sections (profile, messages, records)."""
    
    # MUI Tab locators for detail sections
    SECTION_TABS_CONTAINER = (By.XPATH, "//div[contains(@class, 'MuiTabs-root')]//div[@role='tablist']")
    PROFILE_TAB = (By.XPATH, "//button[@role='tab' and contains(text(), 'Profile')]")
    MESSAGES_TAB = (By.XPATH, "//button[@role='tab' and (.//div[contains(@class, 'MuiBox-root') and contains(text(), 'Messages')] or contains(text(), 'Messages'))]")
    RECORDS_TAB = (By.XPATH, "//button[@role='tab' and .//div[contains(@class, 'MuiBox-root') and contains(text(), 'Records')]]")
    FILES_TAB = (By.XPATH, "//button[@role='tab' and (.//div[contains(@class, 'MuiBox-root') and contains(text(), 'Files')] or contains(text(), 'Files'))]")
    
    # Profile section locators
    PROFILE_INFO_ITEMS = (By.XPATH, "//div[contains(@class, 'profile-info-item')]")
    PROFILE_SECTION_TITLE = (By.XPATH, ".//h6[contains(@class, 'MuiTypography-h6')]")
    PROFILE_KEY_VALUE_PAIRS = (By.XPATH, ".//p[contains(@class, 'MuiTypography-body2')]")
    PROFILE_INFO_KEY = (By.CLASS_NAME, "profile-info-item-key")
    PROFILE_INFO_VALUE = (By.CLASS_NAME, "profile-info-item-value")
    
    # Messages section locators
    MESSAGES_CONTAINER = (By.XPATH, "//div[contains(@class, 'css-8uj602')]")
    MESSAGE_ITEM = (By.XPATH, ".//div[contains(@class, 'css-14276la')]")
    MESSAGE_SENDER = (By.XPATH, ".//span[contains(@class, 'MuiTypography-overline')]")
    MESSAGE_TEXT = (By.XPATH, ".//span[contains(@class, 'MuiTypography-caption')]")
    MESSAGE_TIME = (By.XPATH, ".//div[contains(@class, 'css-11fz4h')]//span[contains(@class, 'MuiTypography-overline')]")
    
    # Records section locators - MUI DataGrid structure
    RECORDS_DATAGRID = (By.XPATH, "//div[contains(@class, 'MuiDataGrid-root')]")
    RECORDS_ROW = (By.XPATH, ".//div[@role='row' and @data-id]")
    RECORD_CELL_TITLE = (By.XPATH, ".//div[@role='cell' and @data-field='title']")
    RECORD_TITLE_LINK = (By.XPATH, ".//span[contains(@class, 'MuiLink-root')]")
    RECORD_DETAILS_IFRAME = (By.ID, "record-details-iframe")  # Iframe that appears when record is clicked
    RECORD_CLOSE_BUTTON = (By.XPATH, "//button[contains(text(), 'Close') and contains(@class, 'MuiButton-outlined')]")  # Close button in record modal
    
    # Files section locators
    FILES_CONTAINER = (By.XPATH, "//div[contains(@class, 'files-container')]")  # Update based on actual structure
    FILE_ITEM = (By.XPATH, ".//div[contains(@class, 'file-item')]")  # Update based on actual structure
    FILE_LINK = (By.XPATH, ".//a[contains(@class, 'file-link')]")  # Update based on actual structure
    FILE_IFRAME = (By.ID, "file-details-iframe")  # Iframe containing PDF viewer
    
    def __init__(self, driver: WebDriver):
        super().__init__(driver)
    
    def select_section(self, section_name: str) -> bool:
        """Select a section tab (profile, messages, records).
        
        Args:
            section_name: Name of section to select ("profile", "messages", "records")
        
        Returns:
            True if section was selected successfully, False otherwise
        """
        logger.info(f"Selecting section: {section_name}")
        section_name_lower = section_name.lower()
        
        try:
            if section_name_lower == "profile":
                tab_locator = self.PROFILE_TAB
            elif section_name_lower == "messages":
                tab_locator = self.MESSAGES_TAB
            elif section_name_lower == "records":
                tab_locator = self.RECORDS_TAB
            elif section_name_lower == "files":
                tab_locator = self.FILES_TAB
            else:
                logger.error(f"Unknown section: {section_name}")
                return False
            
            # For Files tab, check if it exists and if it's disabled (use same approach as other tabs but with disabled check)
            if section_name_lower == "files":
                try:
                    # First try to find the element (even if disabled)
                    tab = self.wait_helper.wait_for_element(tab_locator, timeout=5)
                    if not tab:
                        logger.warning("Files tab not found on page")
                        return False
                    
                    # Check if tab is disabled
                    disabled_attr = tab.get_attribute("disabled")
                    class_attr = tab.get_attribute("class") or ""
                    is_disabled = disabled_attr is not None or "Mui-disabled" in class_attr
                    
                    if is_disabled:
                        logger.info("Files tab is disabled, skipping files extraction")
                        return False
                    
                    # Tab exists and is not disabled, proceed with click
                    self.wait_helper.scroll_into_view(tab)
                    self.driver.execute_script("arguments[0].click();", tab)
                except Exception as e:
                    logger.warning(f"Files tab not available or not clickable: {str(e)}")
                    return False
            elif section_name_lower == "messages":
                # For Messages tab, use multiple strategies to ensure it's clicked
                try:
                    # First try standard clickable wait
                    tab = self.wait_helper.wait_for_clickable(tab_locator, timeout=10)
                    self.wait_helper.scroll_into_view(tab)
                    self.driver.execute_script("arguments[0].click();", tab)
                except Exception as e:
                    logger.warning(f"Messages tab clickable wait failed: {str(e)}, trying alternative approach...")
                    try:
                        # Fallback: find element directly and use JS click
                        tab = self.wait_helper.wait_for_element(tab_locator, timeout=10)
                        self.wait_helper.scroll_into_view(tab)
                        self.driver.execute_script("arguments[0].click();", tab)
                    except Exception as e2:
                        logger.error(f"Failed to click Messages tab: {str(e2)}")
                        return False
            else:
                # For other tabs, use standard clickable wait
                tab = self.wait_helper.wait_for_clickable(tab_locator, timeout=10)
                self.wait_helper.scroll_into_view(tab)
                self.driver.execute_script("arguments[0].click();", tab)
            
            # Wait for section content to load (longer wait for Messages, Records, and Files)
            if section_name_lower == "messages":
                logger.info("Waiting 5 seconds for messages to load...")
                time.sleep(5)  # Increased wait time for messages
            elif section_name_lower == "records":
                logger.info("Waiting 2 seconds for records to load...")
                time.sleep(2)
            elif section_name_lower == "files":
                logger.info("Waiting 2 seconds for files to load...")
                time.sleep(2)
            else:
                time.sleep(1)  # Default wait for other sections
            
            self.wait_helper.wait_for_page_load()
            
            logger.info(f"Successfully selected section: {section_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to select section {section_name}: {str(e)}")
            return False
    
    def extract_profile_data(self) -> Dict:
        """Extract all profile data organized by sections.
        
        Returns:
            Dictionary with profile sections and their key-value pairs
        """
        logger.info("Extracting profile data")
        logger.info("Waiting 1.5 seconds for profile data to load...")
        time.sleep(1.5)  # Wait for profile data to load completely
        profile_data = {}
        
        try:
            # Find all profile info items (Demographics, Encounter, Payers, etc.)
            profile_items = self.driver.find_elements(*self.PROFILE_INFO_ITEMS)
            
            logger.info(f"Found {len(profile_items)} profile info sections")
            
            for item in profile_items:
                try:
                    # Get section title (e.g., "Demographics", "Encounter", "Payers")
                    title_element = item.find_element(*self.PROFILE_SECTION_TITLE)
                    section_title = title_element.text.strip()
                    
                    # Get all key-value pairs in this section
                    kv_pairs = item.find_elements(*self.PROFILE_KEY_VALUE_PAIRS)
                    section_data = {}
                    
                    for kv_pair in kv_pairs:
                        try:
                            key_element = kv_pair.find_element(*self.PROFILE_INFO_KEY)
                            value_element = kv_pair.find_element(*self.PROFILE_INFO_VALUE)
                            key = key_element.text.strip()
                            value = value_element.text.strip()
                            section_data[key] = value
                        except Exception as e:
                            logger.debug(f"Could not extract key-value pair: {str(e)}")
                            continue
                    
                    profile_data[section_title] = section_data
                    logger.info(f"Extracted {len(section_data)} items from {section_title} section")
                    
                except Exception as e:
                    logger.warning(f"Error extracting profile section: {str(e)}")
                    continue
            
            logger.info(f"Successfully extracted profile data with {len(profile_data)} sections")
            return profile_data
            
        except Exception as e:
            logger.error(f"Failed to extract profile data: {str(e)}")
            return {}
    
    def extract_messages_data(self) -> List[Dict]:
        """Extract all messages from the messages section.
        
        Returns:
            List of dictionaries containing message data (sender, text, timestamp)
        """
        logger.info("Extracting messages data")
        messages_data = []
        
        try:
            # Try multiple selectors for messages container (CSS class names may vary)
            messages_container = None
            container_selectors = [
                self.MESSAGES_CONTAINER,
                (By.XPATH, "//div[contains(@class, 'messages-container')]"),
                (By.XPATH, "//div[contains(@class, 'message-list')]"),
                (By.XPATH, "//div[@role='tabpanel' and contains(@aria-labelledby, 'messages')]"),
                (By.XPATH, "//div[contains(@class, 'MuiBox-root') and .//div[contains(@class, 'css-14276la')]]"),
            ]
            
            for selector in container_selectors:
                try:
                    messages_container = self.wait_helper.wait_for_element(selector, timeout=3)
                    if messages_container:
                        logger.info(f"Found messages container using selector: {selector}")
                        break
                except Exception as e:
                    logger.debug(f"Messages container selector {selector} not found: {str(e)}")
                    continue
            
            # Find all message items (either from container or directly from driver)
            message_items = []
            if not messages_container:
                logger.warning("Could not find messages container with any selector, trying to find message items directly...")
                # Try to find message items directly without container
                message_items = self.driver.find_elements(*self.MESSAGE_ITEM)
                if message_items:
                    logger.info(f"Found {len(message_items)} message items directly")
                else:
                    logger.error("No messages container or message items found")
                    return []
            else:
                # Find all message items within container
                message_items = messages_container.find_elements(*self.MESSAGE_ITEM)
                logger.info(f"Found {len(message_items)} message items in container")
            
            # If more than 10 messages, wait 3 seconds for all to load
            if len(message_items) > 10:
                logger.info(f"Found {len(message_items)} messages (>10), waiting 3 seconds for all messages to load...")
                time.sleep(3)
                # Re-fetch messages after wait to get all loaded messages
                if messages_container:
                    message_items = messages_container.find_elements(*self.MESSAGE_ITEM)
                else:
                    message_items = self.driver.find_elements(*self.MESSAGE_ITEM)
                logger.info(f"After wait, found {len(message_items)} message items")
            
            for i, msg_item in enumerate(message_items):
                try:
                    message_data = {
                        "message_index": i,
                        "sender": None,
                        "text": None,
                        "timestamp": None
                    }
                    
                    # Extract sender name
                    try:
                        sender_element = msg_item.find_element(*self.MESSAGE_SENDER)
                        message_data["sender"] = sender_element.text.strip()
                    except Exception as e:
                        logger.debug(f"Could not extract sender for message {i}: {str(e)}")
                    
                    # Extract message text
                    try:
                        text_element = msg_item.find_element(*self.MESSAGE_TEXT)
                        message_data["text"] = text_element.text.strip()
                    except Exception as e:
                        logger.debug(f"Could not extract text for message {i}: {str(e)}")
                    
                    # Extract timestamp
                    try:
                        time_element = msg_item.find_element(*self.MESSAGE_TIME)
                        message_data["timestamp"] = time_element.text.strip()
                    except Exception as e:
                        logger.debug(f"Could not extract timestamp for message {i}: {str(e)}")
                    
                    messages_data.append(message_data)
                    
                except Exception as e:
                    logger.warning(f"Error extracting message {i}: {str(e)}")
                    continue
            
            logger.info(f"Successfully extracted {len(messages_data)} messages")
            return messages_data
            
        except Exception as e:
            logger.error(f"Failed to extract messages data: {str(e)}")
            return []
    
    def extract_records_data(self) -> List[Dict]:
        """Extract records data from MUI DataGrid.
        
        Returns:
            List of dictionaries containing record data
        """
        logger.info("Extracting records data")
        records_data = []
        
        try:
            # Wait for DataGrid to load (already waited 2 seconds in select_section)
            # Find the DataGrid container
            datagrid = self.wait_helper.wait_for_element(self.RECORDS_DATAGRID, timeout=10)
            
            # Find all rows in the DataGrid (excluding header row)
            # Rows have role='row' and data-id attribute
            rows = datagrid.find_elements(*self.RECORDS_ROW)
            logger.info(f"Found {len(rows)} record rows in DataGrid")
            
            for i, row in enumerate(rows):
                try:
                    record_data = {
                        "record_index": i,
                        "title": None,
                        "row_id": None
                    }
                    
                    # Get row ID if available
                    row_id = row.get_attribute("data-id")
                    if row_id:
                        record_data["row_id"] = row_id
                    
                    # Extract title from the title cell (no URL here, just clickable text)
                    try:
                        title_cell = row.find_element(*self.RECORD_CELL_TITLE)
                        # Get the title link/text (MuiLink-root span - clickable but no href)
                        try:
                            title_link = title_cell.find_element(*self.RECORD_TITLE_LINK)
                            record_data["title"] = title_link.text.strip()
                            # Note: No href attribute on these links - they trigger a click event
                        except:
                            # Fallback: get text directly from cell
                            record_data["title"] = title_cell.text.strip()
                    except Exception as e:
                        logger.debug(f"Could not extract title for record {i}: {str(e)}")
                    
                    # TODO: Extract other fields from the row if needed
                    # Additional cells can be found using data-field attribute
                    # e.g., date, type, etc.
                    
                    records_data.append(record_data)
                    
                except Exception as e:
                    logger.warning(f"Error extracting record {i}: {str(e)}")
                    continue
            
            logger.info(f"Successfully extracted {len(records_data)} records")
            return records_data
            
        except Exception as e:
            logger.error(f"Failed to extract records data: {str(e)}")
            return []
    
    def get_record_link_element(self, record_element):
        """Get the clickable link element from a record row.
        
        Args:
            record_element: Selenium WebElement for the record row
            
        Returns:
            WebElement for the title link, or None if not found
        """
        try:
            title_cell = record_element.find_element(*self.RECORD_CELL_TITLE)
            title_link = title_cell.find_element(*self.RECORD_TITLE_LINK)
            return title_link
        except Exception as e:
            logger.debug(f"Could not get record link element: {str(e)}")
            return None
    
    def open_record_document(self, record_element, record_title: str, row_id: str = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Open a record document by clicking it and extract iframe URL and content.
        
        Args:
            record_element: Selenium WebElement for the record row
            record_title: Title of the record
            row_id: Optional row ID for identification
            
        Returns:
            Tuple of (success: bool, iframe_url: Optional[str], content: Optional[str])
            iframe_url is the src of the record-details-iframe
            content will be extracted JSON data from the iframe
        """
        try:
            logger.info(f"Opening record document: {record_title}")
            
            # Get the clickable link element (no href, just clickable span)
            title_link = self.get_record_link_element(record_element)
            if not title_link:
                logger.warning(f"Could not find clickable link for record: {record_title}")
                return False, None, None
            
            # Scroll into view and click to open the record
            self.wait_helper.scroll_into_view(title_link)
            time.sleep(0.5)
            
            # Click to open document (opens iframe in same page)
            self.driver.execute_script("arguments[0].click();", title_link)
            time.sleep(2)  # Wait for iframe to load
            
            # Find the iframe that appeared
            iframe_url = None
            content = None
            
            try:
                iframe = self.wait_helper.wait_for_element(self.RECORD_DETAILS_IFRAME, timeout=5)
                iframe_url = iframe.get_attribute("src")
                logger.info(f"Found record iframe with URL: {iframe_url[:80]}...")
                
                # Extract content from inside the iframe
                try:
                    # Switch to iframe
                    self.driver.switch_to.frame(iframe)
                    time.sleep(1)  # Wait for iframe content to load
                    
                    # Try to extract JSON data from iframe content
                    try:
                        json_scripts = self.driver.find_elements(By.XPATH, "//script[@type='application/json' or contains(text(), '{')]")
                        for script in json_scripts:
                            script_text = script.get_attribute("innerHTML") or script.get_attribute("textContent")
                            if script_text and ('{' in script_text or '[' in script_text):
                                content = script_text.strip()
                                break
                    except:
                        pass
                    
                    # If no JSON found, try to extract structured data from iframe body
                    if not content:
                        try:
                            body_text = self.driver.find_element(By.TAG_NAME, "body").text
                            if body_text and len(body_text) > 50:  # Only if substantial content
                                content = body_text
                        except:
                            pass
                    
                    # Switch back to default content
                    self.driver.switch_to.default_content()
                    
                except Exception as e:
                    logger.debug(f"Could not extract content from iframe: {str(e)}")
                    # Make sure we're back to default content
                    try:
                        self.driver.switch_to.default_content()
                    except:
                        pass
                
            except Exception as e:
                logger.warning(f"Could not find record iframe after clicking: {str(e)}")
                return False, None, None
            
            # Close the record modal by clicking Close button (after extracting iframe URL)
            try:
                close_button = self.wait_helper.wait_for_clickable(self.RECORD_CLOSE_BUTTON, timeout=3)
                self.driver.execute_script("arguments[0].click();", close_button)
                time.sleep(0.5)  # Wait for modal to close
                logger.debug(f"Closed record modal for: {record_title}")
            except Exception as e:
                logger.debug(f"Could not find/click Close button for record modal: {str(e)}")
                # Try pressing Escape as fallback
                try:
                    from selenium.webdriver.common.keys import Keys
                    self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                    time.sleep(0.5)
                except:
                    pass
                
            except Exception as e:
                logger.warning(f"Could not find record iframe after clicking: {str(e)}")
                return False, None, None
            
            logger.info(f"Extracted iframe URL and content from record document: {record_title}")
            return True, iframe_url, content
            
        except Exception as e:
            logger.error(f"Failed to open record document {record_title}: {str(e)}")
            # Make sure we're back to default content
            try:
                self.driver.switch_to.default_content()
            except:
                pass
            return False, None, None
    
    def download_record(self, record_element, record_title: str, row_id: str = None) -> Tuple[bool, Optional[str]]:
        """Get download URL for a record (deprecated - use open_record_document instead).
        
        Args:
            record_element: Selenium WebElement for the record row
            record_title: Title of the record (for filename)
            row_id: Optional row ID for identification
            
        Returns:
            Tuple of (success: bool, url: Optional[str])
        """
        try:
            url = self.get_record_download_url(record_element)
            if not url:
                return False, None
            return True, url
        except Exception as e:
            logger.error(f"Failed to get download URL for record {record_title}: {str(e)}")
            return False, None
    
    def extract_files_data(self) -> List[Dict]:
        """Extract files list from the Files tab by clicking each file and extracting iframe URL.
        
        Returns:
            List of dictionaries containing file metadata with iframe URLs
        """
        logger.info("Extracting files data")
        files_data = []
        
        try:
            # Try to find file items (links or buttons that open files)
            try:
                files_container = self.wait_helper.wait_for_element(self.FILES_CONTAINER, timeout=5)
                file_items = files_container.find_elements(*self.FILE_ITEM)
            except:
                # If container not found, try to find file links directly
                file_items = self.driver.find_elements(*self.FILE_LINK)
                if not file_items:
                    # Try alternative selectors for file items
                    file_items = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/pdf-view/') or contains(@href, '/file/')]")
            
            logger.info(f"Found {len(file_items)} file items")
            
            for i, file_item in enumerate(file_items):
                try:
                    file_data = {
                        "file_index": i,
                        "name": None,
                        "url": None,
                        "iframe_url": None,
                        "size": None,
                        "upload_date": None
                    }
                    
                    # Extract file name/link
                    try:
                        if file_item.tag_name == 'a':
                            file_data["name"] = file_item.text.strip() or file_item.get_attribute("title") or f"file_{i}"
                            file_data["url"] = file_item.get_attribute("href")
                        else:
                            # Try to find link within the element
                            link = file_item.find_element(*self.FILE_LINK)
                            file_data["name"] = link.text.strip() or link.get_attribute("title") or f"file_{i}"
                            file_data["url"] = link.get_attribute("href")
                    except Exception as e:
                        logger.debug(f"Could not extract file link for file {i}: {str(e)}")
                        file_data["name"] = f"file_{i}"
                    
                    # Click the file item to open it in iframe
                    try:
                        self.wait_helper.scroll_into_view(file_item)
                        time.sleep(0.5)
                        
                        # Click to open file (this should load it in the iframe)
                        if file_item.tag_name == 'a':
                            # For links, we can get href directly or click
                            if not file_data.get("url"):
                                file_data["url"] = file_item.get_attribute("href")
                        else:
                            # Click the element to open file
                            self.driver.execute_script("arguments[0].click();", file_item)
                            time.sleep(1)  # Wait for iframe to load
                        
                        # Try to find the iframe with file content
                        try:
                            iframe = self.wait_helper.wait_for_element(self.FILE_IFRAME, timeout=3)
                            iframe_url = iframe.get_attribute("src")
                            if iframe_url:
                                file_data["iframe_url"] = iframe_url
                                logger.info(f"Extracted iframe URL for file {i}: {iframe_url[:50]}...")
                        except Exception as e:
                            logger.debug(f"Could not find iframe for file {i}: {str(e)}")
                            # If iframe not found, use the href URL if available
                            if file_data.get("url"):
                                file_data["iframe_url"] = file_data["url"]
                    
                    except Exception as e:
                        logger.debug(f"Error clicking file item {i}: {str(e)}")
                    
                    files_data.append(file_data)
                    
                except Exception as e:
                    logger.warning(f"Error extracting file {i}: {str(e)}")
                    continue
            
            logger.info(f"Successfully extracted {len(files_data)} files")
            return files_data
            
        except Exception as e:
            logger.warning(f"Failed to extract files data (Files tab may not be available or structure differs): {str(e)}")
            return []
    
    def get_file_download_url(self, file_element) -> Optional[str]:
        """Get the download URL from a file link.
        
        Args:
            file_element: Selenium WebElement for the file item
            
        Returns:
            URL string if found, None otherwise
        """
        try:
            file_link = file_element.find_element(*self.FILE_LINK)
            url = file_link.get_attribute("href")
            return url
        except Exception as e:
            logger.debug(f"Could not get file download URL: {str(e)}")
            return None
    
    def download_file(self, file_element, file_name: str = None) -> Tuple[bool, Optional[str]]:
        """Get download URL for a file.
        
        Args:
            file_element: Selenium WebElement for the file item
            file_name: Optional filename for identification
            
        Returns:
            Tuple of (success: bool, url: Optional[str])
        """
        try:
            logger.info(f"Attempting to get download URL for file: {file_name or 'unknown'}")
            
            # Get the download URL from the link
            url = self.get_file_download_url(file_element)
            if not url:
                logger.warning(f"Could not extract URL for file: {file_name or 'unknown'}")
                return False, None
            
            logger.info(f"Extracted download URL for file: {file_name or 'unknown'}")
            return True, url
            
        except Exception as e:
            logger.error(f"Failed to get download URL for file {file_name}: {str(e)}")
            return False, None





