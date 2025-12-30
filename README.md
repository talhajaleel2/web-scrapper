# Web Scraper - Selenium Project

A well-architected Selenium web scraping project for extracting data from a dashboard-based website.

## Project Structure

```
web-scraper/
├── config/          # Configuration settings
│   ├── __init__.py
│   └── settings.py
├── pages/           # Page Object Model classes
│   ├── __init__.py
│   ├── base_page.py
│   ├── login_page.py
│   ├── dashboard_page.py
│   └── detail_page.py
├── utils/           # Utility functions
│   ├── __init__.py
│   ├── logger.py
│   ├── driver_manager.py
│   └── wait_helpers.py
├── scrapers/        # Section-specific scrapers
│   ├── __init__.py
│   ├── profile_scraper.py
│   ├── messages_scraper.py
│   ├── records_scraper.py
│   └── files_scraper.py
├── data/            # Output data directory
├── logs/            # Log files directory
├── tests/           # Test files
├── main.py          # Main execution script
├── requirements.txt
├── .gitignore
└── README.md
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the root directory (copy from `.env.example` if available):

```env
# Website Configuration
BASE_URL=https://your-website.com
LOGIN_URL=https://your-website.com/login

# Credentials
USERNAME=your_username
PASSWORD=your_password
MFA_TOKEN=your_mfa_token_if_needed

# Selenium Configuration
HEADLESS=False
IMPLICIT_WAIT=10
EXPLICIT_WAIT=30
PAGE_LOAD_TIMEOUT=60

# Browser Configuration
BROWSER=chrome
WINDOW_WIDTH=1920
WINDOW_HEIGHT=1080

# Export Configuration
EXPORT_FORMAT=json
```

### 3. Update Selectors

Before running the scraper, you need to update the CSS/XPath selectors in the page objects based on your actual website structure:

- **`pages/login_page.py`**: Update login form selectors
- **`pages/dashboard_page.py`**: Update dashboard tab and list view selectors
- **`pages/detail_page.py`**: Update section tab and container selectors

To find the correct selectors:
1. Navigate to the website in your browser
2. Use browser DevTools (F12) to inspect elements
3. Identify the appropriate CSS selectors or XPath expressions
4. Update the locator constants in the respective page objects

## Usage

### Basic Usage - Scrape All Tabs

```python
from main import WebScraper

scraper = WebScraper()
scraper.run(scrape_all=True)
```

### Scrape Specific Tab

```python
from main import WebScraper

scraper = WebScraper()
scraper.run(scrape_all=False, tab_name="Awaiting response")
```

### Command Line Usage

#### Basic scraping (all tabs):
```bash
python main.py
```

#### Scrape specific tab:
```bash
python main.py --tab "Awaiting Response"
```

#### Test mode (first N items per tab):
```bash
python main.py --tab "Awaiting Response" --test 2
```

#### With download limits:
```bash
python main.py --tab "Awaiting Response" --max-documents-per-report 5 --max-files-to-download 3
```

#### Combined options:
```bash
python main.py --tab "Awaiting Response" --test 2 --max-documents-per-report 10 --max-files-to-download 5
```

## Key Features

- **Page Object Model (POM)**: Clean separation of page logic from test/scraping logic
- **Wait Helpers**: Robust element waiting and interaction utilities
- **Section-specific Scrapers**: Modular scraping for each data type (profile, messages, records, files)
- **Read-only Mode**: Only navigation buttons are clicked, no main action buttons
- **Catalog-First Strategy**: All files/documents are cataloged; limits control extraction depth
- **Command-Line Interface**: Flexible options for tab selection, test mode, and download limits
- **MFA Support**: Handles multi-factor authentication for first-time login
- **Headless Mode**: Can run in headless mode on console without code changes
- **Comprehensive Logging**: Detailed logs saved to `logs/` directory
- **Data Export**: Scraped data saved as JSON to `data/` directory with file catalogs

## Current Status

- ✅ **Profile**: Fully implemented and extracting data
- ✅ **Messages**: Fully implemented and extracting data  
- ✅ **Records**: Fully implemented, extracts document content from iframes
- ⚠️ **Files**: Tab selection and navigation working, data extraction in progress

## Architecture Overview

### Page Objects (`pages/`)

- **`base_page.py`**: Base class with common page functionality
- **`login_page.py`**: Handles login flow and MFA
- **`dashboard_page.py`**: Manages dashboard navigation and tab selection
- **`detail_page.py`**: Handles detail view sections (profile, messages, records, files)

### Scrapers (`scrapers/`)

Each scraper is responsible for extracting data from a specific section:
- **`profile_scraper.py`**: Scrapes scrollable profile container
- **`messages_scraper.py`**: Scrapes message stream
- **`records_scraper.py`**: Scrapes dynamically loaded records
- **`files_scraper.py`**: Scrapes file listings

### Utilities (`utils/`)

- **`driver_manager.py`**: WebDriver creation and management
- **`wait_helpers.py`**: Selenium wait and interaction helpers
- **`logger.py`**: Logging configuration

## Scraping Flow

1. **Login**: Authenticate with credentials and handle MFA if needed
2. **Navigate to Dashboard**: Access the main dashboard page
3. **Select Tab**: Choose a tab from the dashboard (Awaiting response, Booked, etc.)
4. **Select Item**: Click the first item from the left list view
5. **Scrape Sections**: Extract data from each section:
   - **Profile**: Scrollable container with user details
   - **Messages**: Stream of messages
   - **Records**: Dynamically loaded list
   - **Files**: File listings

## Important Notes

- **Read-only Mode**: The scraper only clicks navigation buttons and tabs. No main action buttons are clicked.
- **Selector Updates Required**: All CSS/XPath selectors in page objects need to be updated based on your actual website structure.
- **Scrollable Profile**: The profile section has a scrollable container that requires special handling to load all content.
- **Dynamic Records**: Records are loaded dynamically each time the section is opened.
- **Message Stream**: Messages appear as a stream and may require scrolling to load all messages.

## Troubleshooting

### Element Not Found Errors

- Update the selectors in the corresponding page object
- Check if the website structure has changed
- Verify the element is visible and loaded (increase wait times if needed)

### Timeout Errors

- Increase `EXPLICIT_WAIT` in `.env` file
- Check network connectivity
- Verify the website is accessible

### Login Failures

- Verify credentials in `.env` file
- Check if MFA token is correct for first-time login
- Verify login URL is correct

### Browser Issues

- Ensure Chrome/Firefox/Edge is installed
- Check if WebDriver can be downloaded automatically
- Try running in non-headless mode first (`HEADLESS=False`)

## Logging

Logs are saved to the `logs/` directory with daily rotation. Each log file contains:
- Timestamp
- Log level (INFO, WARNING, ERROR)
- Module name
- Detailed messages

Check logs for debugging any issues during scraping.

## Data Output

Scraped data is saved as JSON files in the `data/` directory with the format:
```
scraped_data_YYYYMMDD_HHMMSS.json
```

Each file contains structured data organized by:
- Tab name
- Section (profile, messages, records, files)
- Individual items with extracted information

## Contributing

When adding new features:
1. Follow the Page Object Model pattern
2. Add appropriate logging
3. Update this README if needed
4. Test thoroughly before committing

## License

[Add your license here]





