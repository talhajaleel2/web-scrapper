"""Dashboard page object."""
import time
from typing import List, Dict, Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from pages.base_page import BasePage
from config.settings import TABS
from utils.logger import setup_logger

logger = setup_logger()


class DashboardPage(BasePage):
    """Page object for dashboard functionality."""
    
    # MUI Tab locators
    TAB_BUTTON = (By.XPATH, "//button[@role='tab' and contains(@class, 'MuiTab-root')]")
    
    # Service requests list locators
    SERVICE_REQUESTS_CONTAINER = (By.ID, "service-requests-infinityScroll")
    SERVICE_REQUEST_ITEM = (By.XPATH, ".//div[starts-with(@id, 'service-')]")
    
    # Service request card data locators
    CARD_NAME = (By.CLASS_NAME, "MuiCardHeader-title")  # Patient name
    CARD_DEMOGRAPHICS = (By.XPATH, ".//div[contains(@class, 'css-yione2')]//div[@class='MuiTypography-root MuiTypography-caption']")  # Gender, Age, DOB, Insurance
    CARD_FACILITIES = (By.XPATH, ".//div[contains(@class, 'css-1itv5e3')]")  # From/To facilities
    CARD_SERVICE_TYPE = (By.XPATH, ".//div[contains(@class, 'css-1cqbdan')]//span[contains(@class, 'MuiChip-label')]")  # Service type chip
    CARD_DATE = (By.XPATH, ".//div[contains(@class, 'css-gg4vpm')]//span[@class='MuiTypography-root MuiTypography-overline']")  # Date
    CARD_AIDA_NUMBER = (By.XPATH, ".//div[contains(@class, 'css-gg4vpm')]//span[contains(@class, 'MuiTypography-overline')]//span")  # AIDA number
    
    def __init__(self, driver: WebDriver):
        super().__init__(driver)
    
    def select_tab(self, tab_name: str) -> bool:
        """Select a tab from the dashboard tab bar using MUI tab structure.
        
        Args:
            tab_name: Name of the tab to select (e.g., "Awaiting Response", "Booked", "Accepted")
        
        Returns:
            True if tab was selected successfully, False otherwise
        """
        logger.info(f"Selecting tab: {tab_name}")
        try:
            # Find MUI tab button by text content
            # The tab text is inside a div with class MuiBox-root, so we need to search for the text within the button
            tab_locator = (By.XPATH, f"//button[@role='tab' and .//div[contains(@class, 'MuiBox-root') and contains(text(), '{tab_name}')]]")
            tab = self.wait_helper.wait_for_clickable(tab_locator, timeout=10)
            self.wait_helper.scroll_into_view(tab)
            
            # Use JavaScript click to ensure it works
            self.driver.execute_script("arguments[0].click();", tab)
            
            # Wait 2 seconds for data to load completely after tab switch
            logger.info(f"Waiting 2 seconds for tab data to load...")
            time.sleep(2)
            self.wait_helper.wait_for_page_load()
            
            logger.info(f"Successfully selected tab: {tab_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to select tab {tab_name}: {str(e)}")
            return False
    
    def get_all_tabs(self) -> List:
        """Get all available tabs on the dashboard.
        
        Returns:
            List of tab elements
        """
        try:
            tabs = self.driver.find_elements(*self.TAB_BUTTON)
            logger.info(f"Found {len(tabs)} tabs on the dashboard")
            return tabs
        except Exception as e:
            logger.error(f"Failed to get tabs: {str(e)}")
            return []
    
    def get_tab_names(self) -> List[str]:
        """Get names of all available tabs.
        
        Returns:
            List of tab names as strings
        """
        tabs = self.get_all_tabs()
        tab_names = []
        for tab in tabs:
            try:
                # Get text from the MuiBox-root div inside the tab
                tab_text = tab.find_element(By.XPATH, ".//div[contains(@class, 'MuiBox-root')]").text
                # Extract just the tab name (remove chip/count if present)
                name = tab_text.split('\n')[0].strip()
                tab_names.append(name)
            except Exception as e:
                logger.debug(f"Could not extract tab name: {str(e)}")
                continue
        return tab_names
    
    def get_service_request_items(self) -> List:
        """Get all service request items from the current tab.
        
        Returns:
            List of service request card elements
        """
        try:
            container = self.wait_helper.wait_for_element(self.SERVICE_REQUESTS_CONTAINER, timeout=10)
            items = container.find_elements(*self.SERVICE_REQUEST_ITEM)
            logger.info(f"Found {len(items)} service request items in current tab")
            return items
        except Exception as e:
            logger.error(f"Failed to get service request items: {str(e)}")
            return []
    
    def select_service_request_by_index(self, index: int = 0) -> bool:
        """Select a service request item by index (0-based).
        
        Args:
            index: Index of the item to select (0 = first item)
        
        Returns:
            True if item was selected successfully, False otherwise
        """
        logger.info(f"Selecting service request item at index {index}")
        try:
            items = self.get_service_request_items()
            if not items or index >= len(items):
                logger.error(f"Index {index} is out of range. Found {len(items)} items")
                return False
            
            item = items[index]
            self.wait_helper.scroll_into_view(item)
            
            # Click on the card to select it
            # Try clicking on the card header or content area
            try:
                card = item.find_element(By.CLASS_NAME, "MuiCard-root")
                self.driver.execute_script("arguments[0].click();", card)
            except:
                # Fallback: click on the item itself
                self.driver.execute_script("arguments[0].click();", item)
            
            time.sleep(1)  # Wait for selection/detail view to load
            self.wait_helper.wait_for_page_load()
            
            logger.info(f"Successfully selected service request at index {index}")
            return True
        except Exception as e:
            logger.error(f"Failed to select service request at index {index}: {str(e)}")
            return False
    
    def extract_service_request_data(self, item_element) -> Dict:
        """Extract data from a service request card element.
        
        Args:
            item_element: The service request card element
        
        Returns:
            Dictionary containing extracted data
        """
        data = {
            "service_id": None,
            "name": None,
            "demographics": None,
            "from_facility": None,
            "to_facility": None,
            "service_type": None,
            "date": None,
            "aida_number": None
        }
        
        try:
            # Extract service ID from element id attribute
            item_id = item_element.get_attribute("id")
            if item_id and item_id.startswith("service-"):
                data["service_id"] = item_id.replace("service-", "")
            
            # Extract patient name
            try:
                name_element = item_element.find_element(*self.CARD_NAME)
                data["name"] = name_element.text.strip()
            except Exception as e:
                logger.debug(f"Could not extract name: {str(e)}")
            
            # Extract demographics (Gender, Age, DOB, Insurance)
            try:
                demo_elements = item_element.find_elements(*self.CARD_DEMOGRAPHICS)
                if demo_elements:
                    data["demographics"] = demo_elements[0].text.strip()
            except Exception as e:
                logger.debug(f"Could not extract demographics: {str(e)}")
            
            # Extract facility information (from/to)
            try:
                facilities_element = item_element.find_element(*self.CARD_FACILITIES)
                facility_text = facilities_element.text
                # The structure has "from" facility and "to" facility separated by arrow
                if "→" in facility_text or ">" in facility_text:
                    parts = facility_text.split("→") if "→" in facility_text else facility_text.split(">")
                    if len(parts) >= 1:
                        data["from_facility"] = parts[0].strip()
                    if len(parts) >= 2:
                        data["to_facility"] = parts[1].strip()
                else:
                    # Try to find individual facility elements
                    facility_spans = facilities_element.find_elements(By.TAG_NAME, "span")
                    if len(facility_spans) >= 1:
                        data["from_facility"] = facility_spans[0].text.strip()
                    if len(facility_spans) >= 2:
                        data["to_facility"] = facility_spans[1].text.strip()
            except Exception as e:
                logger.debug(f"Could not extract facilities: {str(e)}")
            
            # Extract service type
            try:
                service_type_element = item_element.find_element(*self.CARD_SERVICE_TYPE)
                data["service_type"] = service_type_element.text.strip()
            except Exception as e:
                logger.debug(f"Could not extract service type: {str(e)}")
            
            # Extract date and AIDA number
            try:
                date_elements = item_element.find_elements(*self.CARD_DATE)
                if len(date_elements) >= 1:
                    data["date"] = date_elements[0].text.strip()
                
                # Extract AIDA number (it's in a span inside the date section)
                try:
                    aida_element = item_element.find_element(*self.CARD_AIDA_NUMBER)
                    data["aida_number"] = aida_element.text.strip()
                except:
                    # Alternative: look for text containing "AIDA"
                    date_section = item_element.find_element(By.XPATH, ".//div[contains(@class, 'css-gg4vpm')]")
                    aida_text = date_section.text
                    if "AIDA" in aida_text:
                        # Extract AIDA number pattern (e.g., "AIDA 438-564-658")
                        import re
                        aida_match = re.search(r'AIDA\s+([\d\-]+)', aida_text)
                        if aida_match:
                            data["aida_number"] = aida_match.group(1)
            except Exception as e:
                logger.debug(f"Could not extract date/AIDA: {str(e)}")
            
        except Exception as e:
            logger.warning(f"Error extracting service request data: {str(e)}")
        
        return data
    
    def get_all_service_requests_data(self) -> List[Dict]:
        """Get data from all service request items in the current tab.
        
        Returns:
            List of dictionaries containing service request data
        """
        items = self.get_service_request_items()
        all_data = []
        
        for i, item in enumerate(items):
            try:
                data = self.extract_service_request_data(item)
                data["index"] = i
                all_data.append(data)
            except Exception as e:
                logger.warning(f"Error extracting data from item {i}: {str(e)}")
                continue
        
        logger.info(f"Extracted data from {len(all_data)} service requests")
        return all_data
    
    def scroll_to_load_more_items(self) -> bool:
        """Scroll the service requests container to load more items (if using infinite scroll).
        
        Returns:
            True if scroll was performed, False otherwise
        """
        try:
            container = self.wait_helper.wait_for_element(self.SERVICE_REQUESTS_CONTAINER)
            current_items_count = len(container.find_elements(*self.SERVICE_REQUEST_ITEM))
            
            # Scroll to bottom of container
            self.driver.execute_script(
                "arguments[0].scrollTop = arguments[0].scrollHeight;",
                container
            )
            time.sleep(2)  # Wait for new items to load
            
            new_items_count = len(container.find_elements(*self.SERVICE_REQUEST_ITEM))
            
            if new_items_count > current_items_count:
                logger.info(f"Loaded more items: {current_items_count} -> {new_items_count}")
                return True
            else:
                logger.info("No more items to load")
                return False
        except Exception as e:
            logger.warning(f"Error scrolling for more items: {str(e)}")
            return False





