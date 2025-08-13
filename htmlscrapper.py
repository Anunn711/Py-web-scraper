import requests
from bs4 import BeautifulSoup
import os
from urllib.parse import urljoin

# URL of the website you want to scrape
url = 'https://skin.club/en/battles/view/ec3c3221a62'

# Create a directory to store CSS files
css_dir = 'css_files'
os.makedirs(css_dir, exist_ok=True)

# Send an HTTP request to the website and fetch the HTML content
response = requests.get(url)

# Check if the request was successful
if response.status_code == 200:
    # Get the HTML content
    html_content = response.text

    # Use BeautifulSoup to parse the HTML
    soup = BeautifulSoup(html_content, 'html.parser')

    # Write the HTML content to a text file
    with open('scraped_content.txt', 'w', encoding='utf-8') as file:
        file.write(soup.prettify())
    print(f"HTML content has been saved to 'scraped_content.txt'")
    
    # Find and download all CSS files
    css_links = soup.find_all('link', rel='stylesheet')
    print(f"Found {len(css_links)} CSS files")
    
    for i, link in enumerate(css_links):
        css_url = link.get('href')
        if css_url:
            # Handle relative URLs
            if not css_url.startswith(('http://', 'https://')):
                css_url = urljoin(url, css_url)
            
            try:
                css_response = requests.get(css_url)
                if css_response.status_code == 200:
                    # Create a filename for the CSS file
                    filename = f"style_{i+1}.css"
                    filepath = os.path.join(css_dir, filename)
                    
                    # Save the CSS content
                    with open(filepath, 'w', encoding='utf-8') as css_file:
                        css_file.write(css_response.text)
                    print(f"Downloaded: {css_url} -> {filepath}")
                else:
                    print(f"Failed to download CSS: {css_url} (Status code: {css_response.status_code})")
            except Exception as e:
                print(f"Error downloading {css_url}: {e}")
else:
    print(f"Failed to retrieve the page. Status code: {response.status_code}")