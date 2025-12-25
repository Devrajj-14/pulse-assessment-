# Review Scraper

A comprehensive Python script to scrape product reviews from G2, Capterra, and Trustpilot for a specific company and time period.

## Features

- **Multi-source scraping**: Supports G2, Capterra, and Trustpilot (bonus third source)
- **Date filtering**: Filter reviews by start and end date
- **Comprehensive data extraction**: Extracts title, description, date, rating, reviewer name, and source
- **Error handling**: Graceful handling of invalid company names, out-of-range dates, and network issues
- **Pagination support**: Automatically handles pagination to collect all reviews
- **Rate limiting**: Built-in delays to respect website policies
- **JSON output**: Clean, structured JSON output with metadata

## Installation

1. Clone or download the project files
2. Install required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
python review_scraper.py "Company Name" "2023-01-01" "2023-12-31" g2
```

### Parameters

- `company_name`: The name of the company whose product reviews are to be scraped
- `start_date`: The beginning of the time period for reviews (YYYY-MM-DD format)
- `end_date`: The end of the time period for reviews (YYYY-MM-DD format)
- `source`: The source of reviews (`g2`, `capterra`, `trustpilot`, or `all`)

### Optional Parameters

- `--output`, `-o`: Specify output JSON file name (default: `reviews.json`)
- `--output-format`: Choose output format (`array` or `wrapped`, default: `array`)
- `--max-scrolls`: Maximum scrolls for Capterra pagination (default: 10)
- `--verbose`, `-v`: Enable verbose logging for debugging
- `--help`, `-h`: Show help message

### Examples

1. **Scrape G2 reviews for Slack from 2023:**
```bash
python review_scraper.py "Slack" "2023-01-01" "2023-12-31" g2 -o slack_g2_reviews.json
```

2. **Scrape all sources for HubSpot from last 6 months:**
```bash
python review_scraper.py "HubSpot" "2023-06-01" "2023-12-31" all -v
```

3. **Scrape Capterra reviews for Salesforce:**
```bash
python review_scraper.py "Salesforce" "2023-01-01" "2023-12-31" capterra
```

4. **Scrape Trustpilot reviews (bonus source) with wrapped output:**
```bash
python review_scraper.py "Zoom" "2023-01-01" "2023-12-31" trustpilot --output-format wrapped
```

5. **Limit Capterra scrolling for faster execution:**
```bash
python review_scraper.py "Salesforce" "2023-01-01" "2023-12-31" capterra --max-scrolls 5
```

## Output Format

The script outputs a JSON file. By default, it outputs just an array of reviews (as specified in the assignment). You can also use `--output-format wrapped` for additional metadata.

### Default Output (Array Format)
```json
[
  {
    "title": "Great product for team collaboration",
    "review": "We've been using this product for 2 years and it has transformed our workflow...",
    "date": "2023-11-15T00:00:00",
    "rating": 4.5,
    "reviewer": "John D.",
    "source": "G2"
  }
]
```

### Wrapped Output Format (with --output-format wrapped)
```json
{
  "company_name": "Company Name",
  "date_range": {
    "start": "2023-01-01",
    "end": "2023-12-31"
  },
  "total_reviews": 150,
  "sources_scraped": "all",
  "reviews": [...]
}
```

### Review Object Fields

- `title`: The title/headline of the review
- `review`: The full text content of the review
- `date`: ISO format date when the review was posted
- `rating`: Numerical rating (if available)
- `reviewer`: Name of the reviewer (anonymized if needed)
- `source`: Source platform (G2, Capterra, or Trustpilot)

## Technical Implementation

### Architecture

The script uses an object-oriented approach with a base `ReviewScraper` class and specialized scrapers for each platform:

- **G2Scraper**: Uses requests and BeautifulSoup for static content scraping
- **CapterraScraper**: Uses Selenium WebDriver for dynamic content handling
- **TrustpilotScraper**: Uses requests and BeautifulSoup with intelligent URL discovery

### Key Features

1. **Smart Pagination Logic**: Continues scraping until all reviews in date range are found, even if early pages contain newer reviews
2. **Date-Based Stopping**: Efficiently stops when reaching reviews older than the specified date range
3. **Flexible Output Formats**: Array format (default) or wrapped format with metadata
4. **Intelligent URL Discovery**: Automatically finds product/company pages through search
5. **Dynamic Content Handling**: Uses Selenium for JavaScript-heavy sites like Capterra
6. **Robust Date Parsing**: Handles various date formats across platforms
7. **Error Recovery**: Continues scraping even if individual reviews fail to parse
8. **Rate Limiting**: Implements delays between requests to avoid being blocked
9. **Scalability Controls**: Configurable limits for Capterra scrolling

### Third Source Integration (Bonus)

**Trustpilot** was chosen as the third source because:
- It's a major review platform for SaaS and business services
- Provides comprehensive review data including ratings and detailed feedback
- Has a consistent structure that's scrapable
- Complements G2 and Capterra by covering different types of businesses

## Error Handling

The script handles various error scenarios:

- **Invalid company names**: Logs warning and continues with empty results
- **Out-of-range dates**: Validates date format and range before scraping
- **Network issues**: Retries and graceful degradation
- **Missing elements**: Continues processing other reviews if individual reviews fail
- **Rate limiting**: Built-in delays and respectful scraping practices

## Limitations and Considerations

1. **Website Changes**: Scrapers may need updates if target sites change their structure
2. **Rate Limits**: Implements delays but may still hit rate limits on heavy usage
3. **Dynamic Content**: Some content may require JavaScript execution (handled with Selenium)
4. **Legal Compliance**: Ensure compliance with website terms of service and robots.txt

## Dependencies

- `requests`: HTTP library for web scraping
- `beautifulsoup4`: HTML parsing and extraction
- `selenium`: Web browser automation for dynamic content
- `webdriver-manager`: Automatic WebDriver management
- `python-dateutil`: Flexible date parsing
- `lxml`: Fast XML and HTML parser

## Troubleshooting

### Common Issues

1. **ChromeDriver not found**: The script automatically downloads ChromeDriver, but ensure Chrome is installed
2. **No reviews found**: Check company name spelling and verify the company exists on the target platform
3. **Date parsing errors**: Use YYYY-MM-DD format for dates
4. **Permission errors**: Ensure write permissions for output directory

### Debugging

Use the `--verbose` flag to enable detailed logging:

```bash
python review_scraper.py "Company" "2023-01-01" "2023-12-31" all --verbose
```

## Performance

- **G2**: ~1-2 seconds per page, typically 10-20 reviews per page
- **Capterra**: ~3-5 seconds per page due to Selenium overhead
- **Trustpilot**: ~1-2 seconds per page, typically 20 reviews per page

Total execution time depends on the number of reviews and date range specified.

## Future Enhancements

- Add support for additional review platforms (Software Advice, GetApp)
- Implement caching to avoid re-scraping recent data
- Add data export formats (CSV, Excel)
- Implement parallel scraping for faster execution
- Add sentiment analysis of review content