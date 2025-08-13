# CS:GO Case Odds Scraper

A comprehensive Python-based web scraping tool for extracting CS:GO skin case data from skin.club. This project includes functionality to collect detailed information about cases, odds, prices, and automatically downloads associated images.

## Features

- **Case Data Collection**:
  - Case names, prices, and images
  - Complete item listings with exact prices
  - Precise drop odds ranges and percentages
  - StatTrak™ item detection and handling

- **Flexible Scraping Options**:
  - Filter cases by keywords (e.g., "knife", "knives", "dragon")
  - Easily modify to target specific cases

- **Asset Management**:
  - Automatic downloading of case images to `case_images/` directory
  - Automatic downloading of item images to `item_images/` directory
  - Organized file naming based on item names

- **Data Export**:
  - JavaScript object format (`cases.js`) for web applications
  - JSON format (`cases.json`) for data analysis and backup
  - UTF-8 encoding to handle special characters (★, ™)

- **HTML Content Extraction**:
  - Secondary utility (`htmlscrapper.py`) for general HTML scraping
  - CSS file extraction and downloading
  - Raw HTML content capture

## Technologies Used

- **Python 3.x**
- **Selenium WebDriver** - Browser automation for JavaScript-heavy pages
- **GeckoDriver/Firefox** - WebDriver implementation
- **Beautiful Soup** - HTML parsing for the general scraper
- **Requests** - HTTP library for fetching resources
- **Regular Expressions** - Pattern matching for data extraction
- **JSON** - Data serialization

## Installation

1. Clone the repository
2. Install required packages: pip install selenium beautifulsoup4 requests
3. Download GeckoDriver:
- Visit [GeckoDriver Releases](https://github.com/mozilla/geckodriver/releases)
- Download the appropriate version for your OS
- Place `geckodriver.exe` (Windows) or `geckodriver` (macOS/Linux) in the project directory

## Usage

### Case Scraper

Run the main case scraper: python casescrapper.py

HTML Scraper
    To use the general HTML scraper
    Edit the URL in htmlscrapper.py: url = 'https://your-target-website.com'
    Run the script: python htmlscrapper.py

