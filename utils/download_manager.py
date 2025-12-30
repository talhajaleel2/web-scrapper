"""Download manager for handling file downloads."""
import os
import time
import shutil
import requests
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime
from selenium.webdriver.remote.webdriver import WebDriver
from config.settings import DOWNLOAD_DIR
from utils.logger import setup_logger

logger = setup_logger()


class DownloadManager:
    """Manages file downloads and tracks download status."""
    
    def __init__(self, driver: WebDriver, service_id: str, download_dir: Path = None):
        """Initialize download manager.
        
        Args:
            driver: Selenium WebDriver instance
            service_id: Service request ID for organizing downloads
            download_dir: Base download directory (defaults to DOWNLOAD_DIR from settings)
        """
        self.driver = driver
        self.service_id = service_id
        self.base_download_dir = download_dir or DOWNLOAD_DIR
        self.service_download_dir = self.base_download_dir / service_id
        self.records_dir = self.service_download_dir / "records"
        self.files_dir = self.service_download_dir / "files"
        
        # Create directories
        self.service_download_dir.mkdir(parents=True, exist_ok=True)
        self.records_dir.mkdir(parents=True, exist_ok=True)
        self.files_dir.mkdir(parents=True, exist_ok=True)
    
    def get_chrome_download_preferences(self) -> Dict:
        """Get Chrome download preferences for automatic downloads.
        
        Returns:
            Dictionary with Chrome download preferences
        """
        download_prefs = {
            "download.default_directory": str(self.base_download_dir),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": False,
            "safebrowsing.disable_download_protection": True,
        }
        
        # Add preferences for different file types
        profile = {
            "default_content_setting_values": {
                "automatic_downloads": 1
            }
        }
        download_prefs.update(profile)
        
        return download_prefs
    
    def wait_for_download_complete(self, timeout: int = 60) -> bool:
        """Wait for the most recent download to complete.
        
        Args:
            timeout: Maximum time to wait in seconds
            
        Returns:
            True if download completed, False if timeout
        """
        start_time = time.time()
        initial_files = set(self.base_download_dir.glob("*"))
        
        while time.time() - start_time < timeout:
            current_files = set(self.base_download_dir.glob("*"))
            new_files = current_files - initial_files
            
            # Check if any new file finished downloading (no .crdownload extension)
            for file in new_files:
                if file.is_file() and not file.name.endswith('.crdownload'):
                    # Wait a bit more to ensure file is fully written
                    time.sleep(1)
                    if file.stat().st_size > 0:  # File has content
                        logger.info(f"Download completed: {file.name}")
                        return True
            
            time.sleep(0.5)
        
        logger.warning(f"Download timeout after {timeout} seconds")
        return False
    
    def organize_downloaded_file(self, source_file: Path, destination: Path, 
                                  filename: str = None) -> Optional[Path]:
        """Move/organize a downloaded file to the appropriate directory.
        
        Args:
            source_file: Source file path (usually in base download directory)
            destination: Destination directory (records_dir or files_dir)
            filename: Optional custom filename (without extension)
            
        Returns:
            Final file path if successful, None otherwise
        """
        try:
            if not source_file.exists():
                logger.warning(f"Source file does not exist: {source_file}")
                return None
            
            # Generate destination filename
            if filename:
                # Preserve original extension
                ext = source_file.suffix
                dest_filename = f"{filename}{ext}"
            else:
                dest_filename = source_file.name
            
            # Handle duplicate filenames
            dest_path = destination / dest_filename
            counter = 1
            while dest_path.exists():
                name_part = dest_filename.rsplit('.', 1)[0]
                ext_part = dest_filename.rsplit('.', 1)[1] if '.' in dest_filename else ''
                dest_filename = f"{name_part}_{counter}.{ext_part}" if ext_part else f"{name_part}_{counter}"
                dest_path = destination / dest_filename
                counter += 1
            
            # Move file
            shutil.move(str(source_file), str(dest_path))
            logger.info(f"Organized file: {source_file.name} -> {dest_path}")
            return dest_path
            
        except Exception as e:
            logger.error(f"Error organizing file {source_file}: {str(e)}")
            return None
    
    def get_downloaded_files_info(self) -> Dict[str, List[Dict]]:
        """Get information about all downloaded files for this service.
        
        Returns:
            Dictionary with 'records' and 'files' lists containing file metadata
        """
        info = {
            "records": [],
            "files": []
        }
        
        # Scan records directory
        if self.records_dir.exists():
            for file_path in self.records_dir.iterdir():
                if file_path.is_file():
                    info["records"].append({
                        "filename": file_path.name,
                        "path": str(file_path.relative_to(self.base_download_dir)),
                        "size_bytes": file_path.stat().st_size,
                        "size_mb": round(file_path.stat().st_size / (1024 * 1024), 2),
                        "downloaded_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                    })
        
        # Scan files directory
        if self.files_dir.exists():
            for file_path in self.files_dir.iterdir():
                if file_path.is_file():
                    info["files"].append({
                        "filename": file_path.name,
                        "path": str(file_path.relative_to(self.base_download_dir)),
                        "size_bytes": file_path.stat().st_size,
                        "size_mb": round(file_path.stat().st_size / (1024 * 1024), 2),
                        "downloaded_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                    })
        
        return info
    
    def get_latest_downloaded_file(self) -> Optional[Path]:
        """Get the most recently downloaded file in the base download directory.
        
        Returns:
            Path to the most recent file, or None if no files found
        """
        try:
            files = [f for f in self.base_download_dir.iterdir() if f.is_file() and not f.name.endswith('.crdownload')]
            if not files:
                return None
            
            # Sort by modification time, most recent first
            latest = max(files, key=lambda f: f.stat().st_mtime)
            return latest
        except Exception as e:
            logger.error(f"Error getting latest downloaded file: {str(e)}")
            return None
    
    def download_file_from_url(self, url: str, filename: str, destination_dir: Path, 
                                cookies: Dict = None, headers: Dict = None) -> Optional[Path]:
        """Download a file from a URL using requests.
        
        Args:
            url: URL to download from
            filename: Target filename (without extension, extension will be preserved from URL or content)
            destination_dir: Directory to save the file
            cookies: Optional cookies dict for authentication
            headers: Optional headers dict
            
        Returns:
            Path to downloaded file if successful, None otherwise
        """
        try:
            logger.info(f"Downloading file from URL: {url}")
            
            # Prepare request
            session = requests.Session()
            if cookies:
                session.cookies.update(cookies)
            if headers:
                session.headers.update(headers)
            
            # Make request with stream=True for large files
            response = session.get(url, stream=True, timeout=60)
            response.raise_for_status()
            
            # Determine file extension from Content-Type or URL
            content_type = response.headers.get('Content-Type', '')
            url_path = url.split('?')[0]  # Remove query parameters
            
            # Try to get extension from Content-Disposition header
            content_disposition = response.headers.get('Content-Disposition', '')
            if 'filename=' in content_disposition:
                suggested_filename = content_disposition.split('filename=')[1].strip('"\'')
                if '.' in suggested_filename:
                    ext = '.' + suggested_filename.rsplit('.', 1)[1]
                else:
                    ext = ''
            elif '.' in url_path:
                ext = '.' + url_path.rsplit('.', 1)[1].split('?')[0]
            elif 'pdf' in content_type.lower():
                ext = '.pdf'
            elif 'image' in content_type.lower():
                if 'jpeg' in content_type.lower() or 'jpg' in content_type.lower():
                    ext = '.jpg'
                elif 'png' in content_type.lower():
                    ext = '.png'
                else:
                    ext = '.img'
            else:
                ext = ''  # No extension
            
            # Create destination filename
            dest_filename = f"{filename}{ext}" if ext else filename
            dest_path = destination_dir / dest_filename
            
            # Handle duplicate filenames
            counter = 1
            while dest_path.exists():
                name_part = dest_filename.rsplit('.', 1)[0] if '.' in dest_filename else dest_filename
                ext_part = dest_filename.rsplit('.', 1)[1] if '.' in dest_filename else ''
                dest_filename = f"{name_part}_{counter}.{ext_part}" if ext_part else f"{name_part}_{counter}"
                dest_path = destination_dir / dest_filename
                counter += 1
            
            # Download file
            with open(dest_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            logger.info(f"Successfully downloaded file: {dest_path.name} ({dest_path.stat().st_size} bytes)")
            return dest_path
            
        except Exception as e:
            logger.error(f"Error downloading file from URL {url}: {str(e)}")
            return None

