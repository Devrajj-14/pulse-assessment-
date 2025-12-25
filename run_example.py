#!/usr/bin/env python3
"""
Example script demonstrating how to use the review scraper programmatically
"""

import json
import logging
from review_scraper import G2Scraper, CapterraScraper, TrustpilotScraper

def run_example():
    """Run example scraping for demonstration purposes"""
    
    # Setup logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Example parameters
    company_name = "HubSpot"
    start_date = "2023-01-01"
    end_date = "2023-12-31"
    
    print(f"Scraping reviews for {company_name} from {start_date} to {end_date}")
    print("-" * 60)
    
    all_reviews = []
    
    # Scrape from G2
    print("Scraping G2 reviews...")
    g2_scraper = G2Scraper(company_name, start_date, end_date)
    try:
        g2_reviews = g2_scraper.scrape_reviews()
        all_reviews.extend(g2_reviews)
        print(f"Found {len(g2_reviews)} G2 reviews")
    except Exception as e:
        print(f"Error scraping G2: {e}")
    
    # Scrape from Capterra
    print("Scraping Capterra reviews...")
    capterra_scraper = CapterraScraper(company_name, start_date, end_date)
    try:
        capterra_reviews = capterra_scraper.scrape_reviews()
        all_reviews.extend(capterra_reviews)
        print(f"Found {len(capterra_reviews)} Capterra reviews")
    except Exception as e:
        print(f"Error scraping Capterra: {e}")
    
    # Scrape from Trustpilot
    print("Scraping Trustpilot reviews...")
    trustpilot_scraper = TrustpilotScraper(company_name, start_date, end_date)
    try:
        trustpilot_reviews = trustpilot_scraper.scrape_reviews()
        all_reviews.extend(trustpilot_reviews)
        print(f"Found {len(trustpilot_reviews)} Trustpilot reviews")
    except Exception as e:
        print(f"Error scraping Trustpilot: {e}")
    
    # Sort reviews by date (newest first)
    all_reviews.sort(key=lambda x: x['date'], reverse=True)
    
    # Convert datetime objects to strings for JSON serialization
    for review in all_reviews:
        review['date'] = review['date'].isoformat()
    
    # Create output data (using wrapped format for example)
    output_data = {
        'company_name': company_name,
        'date_range': {
            'start': start_date,
            'end': end_date
        },
        'total_reviews': len(all_reviews),
        'sources_scraped': 'all',
        'reviews': all_reviews
    }
    
    # Save to file
    output_file = f"{company_name.lower().replace(' ', '_')}_reviews_example.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"\nTotal reviews found: {len(all_reviews)}")
    print(f"Results saved to: {output_file}")
    
    # Print summary by source
    sources = {}
    for review in all_reviews:
        source = review['source']
        sources[source] = sources.get(source, 0) + 1
    
    print("\nReviews by source:")
    for source, count in sources.items():
        print(f"  {source}: {count} reviews")

if __name__ == "__main__":
    run_example()