"""
Web scraper for county jail/court rosters with ASP.NET session and token handling.
"""
import requests
from bs4 import BeautifulSoup
import re
from typing import Dict, List, Optional
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ASPNetScraper:
    """Handles ASP.NET ViewState, EventValidation, and session management."""
    
    def __init__(self, base_url: str, session: Optional[requests.Session] = None):
        self.base_url = base_url
        self.session = session or requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.viewstate = None
        self.eventvalidation = None
        self.viewstategenerator = None
        
    def _extract_aspnet_tokens(self, html: str) -> Dict[str, str]:
        """Extract ASP.NET ViewState, EventValidation, and ViewStateGenerator from HTML."""
        soup = BeautifulSoup(html, 'lxml')
        tokens = {}
        
        # Extract ViewState
        viewstate_input = soup.find('input', {'name': '__VIEWSTATE'})
        if viewstate_input:
            tokens['__VIEWSTATE'] = viewstate_input.get('value', '')
            
        # Extract ViewStateGenerator
        viewstategen_input = soup.find('input', {'name': '__VIEWSTATEGENERATOR'})
        if viewstategen_input:
            tokens['__VIEWSTATEGENERATOR'] = viewstategen_input.get('value', '')
            
        # Extract EventValidation
        eventvalidation_input = soup.find('input', {'name': '__EVENTVALIDATION'})
        if eventvalidation_input:
            tokens['__EVENTVALIDATION'] = eventvalidation_input.get('value', '')
            
        return tokens
    
    def get_initial_page(self, url: str) -> BeautifulSoup:
        """Fetch initial page and extract ASP.NET tokens."""
        response = self.session.get(url)
        response.raise_for_status()
        html = response.text
        tokens = self._extract_aspnet_tokens(html)
        self.viewstate = tokens.get('__VIEWSTATE')
        self.eventvalidation = tokens.get('__EVENTVALIDATION')
        self.viewstategenerator = tokens.get('__VIEWSTATEGENERATOR')
        return BeautifulSoup(html, 'lxml')
    
    def post_with_tokens(self, url: str, data: Dict[str, str]) -> BeautifulSoup:
        """Post form data with ASP.NET tokens included."""
        # Ensure tokens are included
        if self.viewstate:
            data['__VIEWSTATE'] = self.viewstate
        if self.eventvalidation:
            data['__EVENTVALIDATION'] = self.eventvalidation
        if self.viewstategenerator:
            data['__VIEWSTATEGENERATOR'] = self.viewstategenerator
            
        response = self.session.post(url, data=data)
        response.raise_for_status()
        html = response.text
        
        # Update tokens from response
        tokens = self._extract_aspnet_tokens(html)
        if tokens.get('__VIEWSTATE'):
            self.viewstate = tokens['__VIEWSTATE']
        if tokens.get('__EVENTVALIDATION'):
            self.eventvalidation = tokens['__EVENTVALIDATION']
        if tokens.get('__VIEWSTATEGENERATOR'):
            self.viewstategenerator = tokens['__VIEWSTATEGENERATOR']
            
        return BeautifulSoup(html, 'lxml')
    
    def scrape_roster(self, roster_url: str, search_params: Optional[Dict] = None) -> List[Dict]:
        """
        Scrape jail roster data from a county website.
        
        This is a template method - customize based on actual website structure.
        """
        logger.info(f"Scraping roster from {roster_url}")
        
        # Get initial page
        soup = self.get_initial_page(roster_url)
        
        # Example: Extract booking records from table
        # Customize this based on actual website structure
        bookings = []
        
        # Look for common table structures
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            headers = []
            
            # Extract headers from first row
            if rows:
                header_row = rows[0]
                headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
                
                # Process data rows
                for row in rows[1:]:
                    cells = [td.get_text(strip=True) for td in row.find_all('td')]
                    if cells and len(cells) == len(headers):
                        booking = dict(zip(headers, cells))
                        booking['scraped_at'] = datetime.now().isoformat()
                        bookings.append(booking)
        
        logger.info(f"Scraped {len(bookings)} booking records")
        return bookings


class CountyJailScraper:
    """Main scraper class for county jail rosters."""
    
    def __init__(self, config: Dict):
        self.config = config
        self.scraper = ASPNetScraper(config.get('base_url', ''))
        
    def scrape(self) -> List[Dict]:
        """Main scraping method - customize for specific county sites."""
        roster_url = self.config.get('roster_url')
        if not roster_url:
            raise ValueError("roster_url not specified in config")
            
        return self.scraper.scrape_roster(roster_url)


