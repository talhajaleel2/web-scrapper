"""Login page object."""
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from pages.base_page import BasePage
from config.settings import USERNAME, PASSWORD, MFA_TOKEN, LOGIN_URL
from utils.logger import setup_logger

logger = setup_logger()


class LoginPage(BasePage):
    """Page object for login functionality."""
    
    # Locators - Update these based on actual website structure
    USERNAME_FIELD = (By.ID, "email")  # Email field selector
    PASSWORD_FIELD = (By.ID, "password")  # Update selector
    LOGIN_BUTTON = (By.XPATH, "//button[@type='submit']")  # Update selector
    MFA_TOKEN_FIELD = (By.ID, "mfa-token")  # Update selector
    MFA_SUBMIT_BUTTON = (By.XPATH, "//button[contains(text(), 'Verify')]")  # Update selector
    
    # Post-login popup locators
    POPUP_CONTAINER = (By.ID, "js-ajaxp-popup")
    POPUP_BACKGROUND = (By.CLASS_NAME, "ajaxp-modal-bg")
    CLOSE_MODAL_BUTTON = (By.CLASS_NAME, "close-ajaxp-modal")
    
    def __init__(self, driver: WebDriver):
        super().__init__(driver)
    
    def navigate_to_login(self) -> None:
        """Navigate to login page."""
        self.navigate_to(LOGIN_URL)
    
    def enter_username(self, username: str = None) -> None:
        """Enter email/username in login form."""
        username = username or USERNAME
        logger.info(f"Entering email/username: {username[:3]}***")  # Log partial email for privacy
        username_field = self.wait_helper.wait_for_element(self.USERNAME_FIELD)
        username_field.clear()
        username_field.send_keys(username)
    
    def enter_password(self, password: str = None) -> None:
        """Enter password in login form."""
        password = password or PASSWORD
        logger.info("Entering password")
        password_field = self.wait_helper.wait_for_element(self.PASSWORD_FIELD)
        password_field.clear()
        password_field.send_keys(password)
    
    def submit_form_via_enter(self) -> None:
        """Submit login form by pressing Enter key on password field."""
        logger.info("Submitting form by pressing Enter on password field")
        password_field = self.wait_helper.wait_for_element(self.PASSWORD_FIELD)
        password_field.send_keys(Keys.RETURN)
        import time
        time.sleep(1)
        self.wait_helper.wait_for_page_load()
    
    def _find_all_buttons(self):
        """Debug helper: Find all buttons on the page."""
        try:
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            logger.info(f"Found {len(buttons)} buttons on the page:")
            for i, btn in enumerate(buttons):
                try:
                    btn_text = btn.text.strip() if btn.text else "N/A"
                    btn_type = btn.get_attribute("type") or "N/A"
                    btn_id = btn.get_attribute("id") or "N/A"
                    btn_class = btn.get_attribute("class") or "N/A"
                    is_displayed = btn.is_displayed()
                    is_enabled = btn.is_enabled()
                    logger.info(
                        f"  Button {i+1}: text='{btn_text[:30]}', type={btn_type}, "
                        f"id={btn_id}, class={btn_class[:30]}, "
                        f"displayed={is_displayed}, enabled={is_enabled}"
                    )
                except Exception as e:
                    logger.debug(f"  Button {i+1}: Could not inspect - {str(e)}")
            
            inputs = self.driver.find_elements(By.CSS_SELECTOR, "input[type='submit'], input[type='button']")
            if inputs:
                logger.info(f"Found {len(inputs)} submit/button inputs on the page:")
                for i, inp in enumerate(inputs):
                    try:
                        inp_value = inp.get_attribute("value") or "N/A"
                        inp_type = inp.get_attribute("type") or "N/A"
                        inp_id = inp.get_attribute("id") or "N/A"
                        is_displayed = inp.is_displayed()
                        is_enabled = inp.is_enabled()
                        logger.info(
                            f"  Input {i+1}: value='{inp_value[:30]}', type={inp_type}, "
                            f"id={inp_id}, displayed={is_displayed}, enabled={is_enabled}"
                        )
                    except Exception as e:
                        logger.debug(f"  Input {i+1}: Could not inspect - {str(e)}")
        except Exception as e:
            logger.debug(f"Could not list buttons: {str(e)}")
    
    def click_login(self) -> None:
        """Click login button with multiple fallback strategies."""
        import time
        logger.info("Attempting to click login button")
        
        # First, let's see what buttons are available (for debugging)
        self._find_all_buttons()
        
        try:
            # Strategy 1: Wait for button to be clickable and click
            login_button = self.wait_helper.wait_for_clickable(self.LOGIN_BUTTON, timeout=10)
            self.wait_helper.scroll_into_view(login_button)
            
            # Small delay to ensure button is ready
            time.sleep(0.5)
            
            logger.info(f"Button found: {login_button.tag_name}, text: {login_button.text[:50] if login_button.text else 'N/A'}")
            logger.info(f"Button is displayed: {login_button.is_displayed()}, enabled: {login_button.is_enabled()}")
            
            # Try JavaScript click directly (more reliable for disabled buttons)
            try:
                self.driver.execute_script("arguments[0].click();", login_button)
                logger.info("Login button clicked using JavaScript")
            except Exception as click_error:
                logger.warning(f"JavaScript click failed: {str(click_error)}, trying regular click")
                login_button.click()
                logger.info("Login button clicked using regular click")
            
            # Wait a moment for page to start loading
            time.sleep(1)
            self.wait_helper.wait_for_page_load()
            
        except Exception as e:
            logger.warning(f"Primary button click failed: {str(e)}")
            # Try alternative selectors as fallback
            logger.info("Trying alternative login button selectors...")
            alternative_selectors = [
                (By.CSS_SELECTOR, "button[type='submit']"),
                (By.CSS_SELECTOR, "input[type='submit']"),
                (By.XPATH, "//form//button"),
                (By.XPATH, "//button[@type='submit']"),
                (By.XPATH, "//input[@type='submit']"),
            ]
            
            clicked = False
            for selector in alternative_selectors:
                try:
                    # Try to find element first (presence)
                    button = self.wait_helper.wait_for_element(selector, timeout=3)
                    if not button:
                        continue
                    
                    self.wait_helper.scroll_into_view(button)
                    logger.info(f"Trying selector {selector}, element: {button.tag_name}, text: {button.text[:30] if button.text else 'N/A'}")
                    
                    # Use JavaScript click directly (works even if disabled)
                    self.driver.execute_script("arguments[0].click();", button)
                    logger.info(f"Successfully clicked using alternative selector: {selector}")
                    clicked = True
                    time.sleep(1)
                    self.wait_helper.wait_for_page_load()
                    break
                except Exception as alt_error:
                    logger.debug(f"Alternative selector {selector} failed: {str(alt_error)}")
                    continue
            
            if not clicked:
                logger.warning("All button click strategies failed, will fallback to Enter key")
                raise Exception(f"Could not click login button. Original error: {str(e)}")
    
    def handle_mfa(self, token: str = None) -> None:
        """Handle MFA authentication if required."""
        token = token or MFA_TOKEN
        if not token:
            logger.warning("No MFA token provided")
            return
        
        logger.info("Handling MFA authentication")
        mfa_field = self.wait_helper.wait_for_element(self.MFA_TOKEN_FIELD, timeout=5)
        if mfa_field:
            mfa_field.clear()
            mfa_field.send_keys(token)
            mfa_submit = self.wait_helper.wait_for_clickable(self.MFA_SUBMIT_BUTTON)
            mfa_submit.click()
            self.wait_helper.wait_for_page_load()
    
    def close_login_popup(self) -> bool:
        """Close the popup that appears after login by clicking the background.
        
        Returns:
            True if popup was found and closed, False otherwise
        """
        import time
        try:
            logger.info("Checking for post-login popup")
            
            # Wait a moment for popup to appear
            time.sleep(2)
            
            # Check if popup exists
            popup = self.find_element_safe(self.POPUP_CONTAINER)
            if not popup:
                logger.info("No popup found, proceeding")
                return False
            
            logger.info("Popup detected, attempting to close it")
            
            # Method 2: Click on the background to close (user's preferred method)
            try:
                bg_element = self.wait_helper.wait_for_element(self.POPUP_BACKGROUND, timeout=3)
                logger.info("Clicking on popup background to close")
                # Use JavaScript click to ensure it works
                self.driver.execute_script("arguments[0].click();", bg_element)
                time.sleep(1)
                logger.info("Popup closed successfully")
                return True
            except Exception as bg_error:
                logger.warning(f"Could not click background: {str(bg_error)}")
                
                # Fallback: Try pressing Escape key
                try:
                    logger.info("Trying Escape key to close popup")
                    popup.send_keys(Keys.ESCAPE)
                    time.sleep(1)
                    logger.info("Popup closed using Escape key")
                    return True
                except Exception as esc_error:
                    logger.warning(f"Escape key also failed: {str(esc_error)}")
                    return False
            
        except Exception as e:
            logger.warning(f"Error handling popup: {str(e)}")
            return False
    
    def login(self, username: str = None, password: str = None, mfa_token: str = None, use_enter_key: bool = True) -> None:
        """Perform complete login flow.
        
        Args:
            username: Email/username to login with
            password: Password to login with
            mfa_token: MFA token if required
            use_enter_key: If True, submit form by pressing Enter instead of clicking button (default: True)
        """
        logger.info("Starting login process")
        self.navigate_to_login()
        self.enter_username(username)
        self.enter_password(password)
        
        if use_enter_key:
            logger.info("Using Enter key to submit form (most reliable method)")
            self.submit_form_via_enter()
        else:
            try:
                self.click_login()
            except Exception as e:
                logger.warning(f"Button click failed: {str(e)}, trying Enter key as fallback")
                self.submit_form_via_enter()
        
        # Check if MFA is required (first-time login)
        # self.handle_mfa(mfa_token)
        
        # Close any popup that appears after login
        self.close_login_popup()
        
        logger.info("Login completed")





