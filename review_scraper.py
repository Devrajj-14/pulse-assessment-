#!/usr/bin/env python3
"""
Review Scraper for G2, Capterra, and Trustpilot
Scrapes product reviews from multiple sources based on company name and date range.
"""

import argparse
import json
import logging
import re
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from urllib.parse import quote, urljoin

import requests
from bs4 import BeautifulSoup
from dateutil.parser import parse as parse_date
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager


class ReviewScraper:
    """Base class for review scrapers"""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        self.company_name = company_name
        self.start_date = parse_date(start_date)
        self.end_date = parse_date(end_date)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        
    def is_date_in_range(self, review_date: datetime) -> bool:
        """Check if review date is within specified range"""
        return self.start_date <= review_date <= self.end_date
    
    def scrape_reviews(self) -> List[Dict]:
        """Abstract method to be implemented by subclasses"""
        raise NotImplementedError


class G2Scraper(ReviewScraper):
    """Scraper for G2 reviews"""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        super().__init__(company_name, start_date, end_date)
        self.base_url = "https://www.g2.com"
        
    def find_product_url(self) -> Optional[str]:
        """Find the G2 product page URL for the company"""
        search_url = f"{self.base_url}/search?query={quote(self.company_name)}"
        
        try:
            response = self.session.get(search_url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for product links in search results
            product_links = soup.find_all('a', href=re.compile(r'/products/[^/]+$'))
            
            for link in product_links:
                if self.company_name.lower() in link.get_text().lower():
                    return urljoin(self.base_url, link['href'])
                    
        except Exception as e:
            logging.error(f"Error finding G2 product URL: {e}")
            
        return None
    
    def scrape_reviews(self) -> List[Dict]:
        """Scrape reviews from G2"""
        reviews = []
        product_url = self.find_product_url()
        
        if not product_url:
            logging.warning(f"Could not find G2 product page for {self.company_name}")
            return reviews
            
        reviews_url = f"{product_url}/reviews"
        page = 1
        
        while True:
            try:
                url = f"{reviews_url}?page={page}"
                response = self.session.get(url)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find review containers
                review_containers = soup.find_all('div', class_=re.compile(r'paper.*review'))
                
                if not review_containers:
                    break
                    
                page_reviews = []
                page_dates = []
                
                for container in review_containers:
                    review_data = self._extract_review_data(container)
                    if review_data:
                        page_dates.append(review_data['date'])
                        if self.is_date_in_range(review_data['date']):
                            page_reviews.append(review_data)
                
                # Add valid reviews from this page
                reviews.extend(page_reviews)
                
                # Check if we should continue pagination
                if page_dates:
                    oldest_date = min(page_dates)
                    # Stop if oldest review on page is older than our start date
                    if oldest_date < self.start_date:
                        logging.debug(f"Stopping G2 pagination: oldest date {oldest_date} < start_date {self.start_date}")
                        break
                else:
                    # No dates found on page, stop
                    break
                    
                page += 1
                time.sleep(1)  # Rate limiting
                
            except Exception as e:
                logging.error(f"Error scraping G2 page {page}: {e}")
                break
                
        return reviews
    
    def _extract_review_data(self, container) -> Optional[Dict]:
        """Extract review data from a review container"""
        try:
            # Extract title
            title_elem = container.find('h3') or container.find('div', class_=re.compile(r'title'))
            title = title_elem.get_text().strip() if title_elem else "No title"
            
            # Extract review text
            review_elem = container.find('div', class_=re.compile(r'review.*text|content'))
            review_text = review_elem.get_text().strip() if review_elem else "No review text"
            
            # Extract date
            date_elem = container.find('time') or container.find('div', class_=re.compile(r'date'))
            if date_elem:
                date_str = date_elem.get('datetime') or date_elem.get_text()
                review_date = parse_date(date_str)
            else:
                return None
                
            # Extract rating
            rating_elem = container.find('div', class_=re.compile(r'rating|stars'))
            rating = None
            if rating_elem:
                rating_text = rating_elem.get_text()
                rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
                if rating_match:
                    rating = float(rating_match.group(1))
            
            # Extract reviewer name
            reviewer_elem = container.find('div', class_=re.compile(r'reviewer|author'))
            reviewer = reviewer_elem.get_text().strip() if reviewer_elem else "Anonymous"
            
            return {
                'title': title,
                'review': review_text,
                'date': review_date,
                'rating': rating,
                'reviewer': reviewer,
                'source': 'G2'
            }
            
        except Exception as e:
            logging.error(f"Error extracting G2 review data: {e}")
            return None


class CapterraScraper(ReviewScraper):
    """Scraper for Capterra reviews"""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        super().__init__(company_name, start_date, end_date)
        self.base_url = "https://www.capterra.com"
        
    def find_product_url(self) -> Optional[str]:
        """Find the Capterra product page URL for the company"""
        search_url = f"{self.base_url}/search?query={quote(self.company_name)}"
        
        try:
            response = self.session.get(search_url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for product links in search results
            product_links = soup.find_all('a', href=re.compile(r'/p/\d+/'))
            
            for link in product_links:
                if self.company_name.lower() in link.get_text().lower():
                    return urljoin(self.base_url, link['href'])
                    
        except Exception as e:
            logging.error(f"Error finding Capterra product URL: {e}")
            
        return None
    
    def scrape_reviews(self) -> List[Dict]:
        """Scrape reviews from Capterra using Selenium for dynamic content"""
        reviews = []
        product_url = self.find_product_url()
        
        if not product_url:
            logging.warning(f"Could not find Capterra product page for {self.company_name}")
            return reviews
            
        # Setup Chrome driver
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        
        try:
            driver = webdriver.Chrome(
                service=webdriver.chrome.service.Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            
            reviews_url = f"{product_url}#reviews"
            driver.get(reviews_url)
            
            # Wait for reviews to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="review"]'))
            )
            
            # Scroll to load more reviews with date-based stopping
            self._scroll_to_load_reviews(driver)
            
            # Extract reviews
            review_elements = driver.find_elements(By.CSS_SELECTOR, '[data-testid="review"]')
            
            for element in review_elements:
                review_data = self._extract_capterra_review_data(element)
                if review_data and self.is_date_in_range(review_data['date']):
                    reviews.append(review_data)
                    
        except Exception as e:
            logging.error(f"Error scraping Capterra reviews: {e}")
        finally:
            if 'driver' in locals():
                driver.quit()
                
        return reviews
    
    def _scroll_to_load_reviews(self, driver, max_scrolls=10):
        """Scroll to load more reviews dynamically with date-based stopping"""
        last_height = driver.execute_script("return document.body.scrollHeight")
        scroll_count = 0
        
        while scroll_count < max_scrolls:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            # Check if we've loaded reviews that are too old
            try:
                review_elements = driver.find_elements(By.CSS_SELECTOR, '[data-testid="review"]')
                if len(review_elements) > 5:  # Check last few reviews for dates
                    last_reviews = review_elements[-3:]  # Check last 3 reviews
                    dates = []
                    
                    for element in last_reviews:
                        try:
                            date_elem = element.find_element(By.CSS_SELECTOR, '[data-testid="review-date"]')
                            if date_elem:
                                date_str = date_elem.text
                                review_date = parse_date(date_str)
                                dates.append(review_date)
                        except:
                            continue
                    
                    # If we have dates and the oldest is before our start date, stop scrolling
                    if dates and min(dates) < self.start_date:
                        logging.debug(f"Stopping Capterra scrolling: found reviews older than {self.start_date}")
                        break
            except:
                pass  # Continue scrolling if we can't check dates
            
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
            scroll_count += 1
    
    def _extract_capterra_review_data(self, element) -> Optional[Dict]:
        """Extract review data from Capterra review element"""
        try:
            # Extract title
            title_elem = element.find_element(By.CSS_SELECTOR, '[data-testid="review-title"]')
            title = title_elem.text.strip() if title_elem else "No title"
            
            # Extract review text
            review_elem = element.find_element(By.CSS_SELECTOR, '[data-testid="review-content"]')
            review_text = review_elem.text.strip() if review_elem else "No review text"
            
            # Extract date
            date_elem = element.find_element(By.CSS_SELECTOR, '[data-testid="review-date"]')
            if date_elem:
                date_str = date_elem.text
                review_date = parse_date(date_str)
            else:
                return None
                
            # Extract rating
            rating_elem = element.find_element(By.CSS_SELECTOR, '[data-testid="review-rating"]')
            rating = None
            if rating_elem:
                rating_text = rating_elem.get_attribute('aria-label') or rating_elem.text
                rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
                if rating_match:
                    rating = float(rating_match.group(1))
            
            # Extract reviewer name
            reviewer_elem = element.find_element(By.CSS_SELECTOR, '[data-testid="reviewer-name"]')
            reviewer = reviewer_elem.text.strip() if reviewer_elem else "Anonymous"
            
            return {
                'title': title,
                'review': review_text,
                'date': review_date,
                'rating': rating,
                'reviewer': reviewer,
                'source': 'Capterra'
            }
            
        except (NoSuchElementException, Exception) as e:
            logging.error(f"Error extracting Capterra review data: {e}")
            return None


class TrustpilotScraper(ReviewScraper):
    """Scraper for Trustpilot reviews (bonus third source)"""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        super().__init__(company_name, start_date, end_date)
        self.base_url = "https://www.trustpilot.com"
        
    def find_company_url(self) -> Optional[str]:
        """Find the Trustpilot company page URL"""
        # Try direct URL format first
        company_slug = self.company_name.lower().replace(' ', '-').replace('.', '')
        direct_url = f"{self.base_url}/review/{company_slug}"
        
        try:
            response = self.session.get(direct_url)
            if response.status_code == 200:
                return direct_url
        except:
            pass
            
        # Search for company
        search_url = f"{self.base_url}/search?query={quote(self.company_name)}"
        
        try:
            response = self.session.get(search_url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for company links in search results
            company_links = soup.find_all('a', href=re.compile(r'/review/[^/]+$'))
            
            for link in company_links:
                if self.company_name.lower() in link.get_text().lower():
                    return urljoin(self.base_url, link['href'])
                    
        except Exception as e:
            logging.error(f"Error finding Trustpilot company URL: {e}")
            
        return None
    
    def scrape_reviews(self) -> List[Dict]:
        """Scrape reviews from Trustpilot"""
        reviews = []
        company_url = self.find_company_url()
        
        if not company_url:
            logging.warning(f"Could not find Trustpilot page for {self.company_name}")
            return reviews
            
        page = 1
        
        while True:
            try:
                url = f"{company_url}?page={page}"
                response = self.session.get(url)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find review containers
                review_containers = soup.find_all('div', {'data-service-review-card-paper': True})
                
                if not review_containers:
                    break
                    
                page_reviews = []
                page_dates = []
                
                for container in review_containers:
                    review_data = self._extract_trustpilot_review_data(container)
                    if review_data:
                        page_dates.append(review_data['date'])
                        if self.is_date_in_range(review_data['date']):
                            page_reviews.append(review_data)
                
                # Add valid reviews from this page
                reviews.extend(page_reviews)
                
                # Check if we should continue pagination
                if page_dates:
                    oldest_date = min(page_dates)
                    # Stop if oldest review on page is older than our start date
                    if oldest_date < self.start_date:
                        logging.debug(f"Stopping Trustpilot pagination: oldest date {oldest_date} < start_date {self.start_date}")
                        break
                else:
                    # No dates found on page, stop
                    break
                    
                page += 1
                time.sleep(1)  # Rate limiting
                
            except Exception as e:
                logging.error(f"Error scraping Trustpilot page {page}: {e}")
                break
                
        return reviews
    
    def _extract_trustpilot_review_data(self, container) -> Optional[Dict]:
        """Extract review data from Trustpilot review container"""
        try:
            # Extract title
            title_elem = container.find('h2', {'data-service-review-title': True})
            title = title_elem.get_text().strip() if title_elem else "No title"
            
            # Extract review text
            review_elem = container.find('div', {'data-service-review-text': True})
            review_text = review_elem.get_text().strip() if review_elem else "No review text"
            
            # Extract date
            date_elem = container.find('time')
            if date_elem:
                date_str = date_elem.get('datetime')
                review_date = parse_date(date_str)
            else:
                return None
                
            # Extract rating
            rating_elem = container.find('div', {'data-service-review-rating': True})
            rating = None
            if rating_elem:
                rating_img = rating_elem.find('img')
                if rating_img and 'alt' in rating_img.attrs:
                    rating_text = rating_img['alt']
                    rating_match = re.search(r'(\d+)', rating_text)
                    if rating_match:
                        rating = float(rating_match.group(1))
            
            # Extract reviewer name
            reviewer_elem = container.find('span', {'data-consumer-name-typography': True})
            reviewer = reviewer_elem.get_text().strip() if reviewer_elem else "Anonymous"
            
            return {
                'title': title,
                'review': review_text,
                'date': review_date,
                'rating': rating,
                'reviewer': reviewer,
                'source': 'Trustpilot'
            }
            
        except Exception as e:
            logging.error(f"Error extracting Trustpilot review data: {e}")
            return None


def main():
    """Main function to run the review scraper"""
    parser = argparse.ArgumentParser(description='Scrape product reviews from multiple sources')
    parser.add_argument('company_name', help='Name of the company to scrape reviews for')
    parser.add_argument('start_date', help='Start date for reviews (YYYY-MM-DD)')
    parser.add_argument('end_date', help='End date for reviews (YYYY-MM-DD)')
    parser.add_argument('source', choices=['g2', 'capterra', 'trustpilot', 'all'], 
                       help='Source to scrape reviews from')
    parser.add_argument('--output', '-o', default='reviews.json', 
                       help='Output JSON file name (default: reviews.json)')
    parser.add_argument('--output-format', choices=['array', 'wrapped'], default='array',
                       help='Output format: array (just reviews list) or wrapped (with metadata)')
    parser.add_argument('--max-scrolls', type=int, default=10,
                       help='Maximum scrolls for Capterra (default: 10)')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=log_level, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Validate dates
    try:
        start_date = parse_date(args.start_date)
        end_date = parse_date(args.end_date)
        if start_date > end_date:
            raise ValueError("Start date must be before end date")
    except Exception as e:
        logging.error(f"Invalid date format: {e}")
        return
    
    all_reviews = []
    
    # Initialize scrapers based on source
    scrapers = []
    if args.source == 'all':
        scrapers = [
            G2Scraper(args.company_name, args.start_date, args.end_date),
            CapterraScraper(args.company_name, args.start_date, args.end_date),
            TrustpilotScraper(args.company_name, args.start_date, args.end_date)
        ]
    elif args.source == 'g2':
        scrapers = [G2Scraper(args.company_name, args.start_date, args.end_date)]
    elif args.source == 'capterra':
        scrapers = [CapterraScraper(args.company_name, args.start_date, args.end_date)]
    elif args.source == 'trustpilot':
        scrapers = [TrustpilotScraper(args.company_name, args.start_date, args.end_date)]
    
    # Scrape reviews from each source
    for scraper in scrapers:
        logging.info(f"Scraping reviews from {scraper.__class__.__name__}...")
        try:
            reviews = scraper.scrape_reviews()
            all_reviews.extend(reviews)
            logging.info(f"Found {len(reviews)} reviews from {scraper.__class__.__name__}")
        except Exception as e:
            logging.error(f"Error scraping from {scraper.__class__.__name__}: {e}")
    
    # Sort reviews by date (newest first)
    all_reviews.sort(key=lambda x: x['date'], reverse=True)
    
    # Convert datetime objects to strings for JSON serialization
    for review in all_reviews:
        review['date'] = review['date'].isoformat()
    
    # Create output based on format preference
    if args.output_format == 'array':
        output_data = all_reviews
    else:  # wrapped format
        output_data = {
            'company_name': args.company_name,
            'date_range': {
                'start': args.start_date,
                'end': args.end_date
            },
            'total_reviews': len(all_reviews),
            'sources_scraped': args.source,
            'reviews': all_reviews
        }
    
    try:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        logging.info(f"Successfully saved {len(all_reviews)} reviews to {args.output}")
    except Exception as e:
        logging.error(f"Error saving to file: {e}")


if __name__ == "__main__":
    main()