from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import json
import time
import re  
import os
import requests
from urllib.parse import urlparse

# Add this near the start of your script, after imports
# Create image directory if it doesn't exist
IMAGE_DIR = "item_images"
os.makedirs(IMAGE_DIR, exist_ok=True)

# First, add this near the start of your script where you create the item_images directory
CASE_IMAGE_DIR = "case_images"
os.makedirs(CASE_IMAGE_DIR, exist_ok=True)

# Set up Firefox options
firefox_options = Options()
firefox_options.headless = False  # Set to True for headless mode, False for debugging

# Path to GeckoDriver
gecko_driver_path = "geckodriver.exe"
service = Service(gecko_driver_path)

# Start WebDriver with Firefox
driver = webdriver.Firefox(service=service, options=firefox_options)

# Resize window to ensure it's large enough (1440p)
driver.set_window_size(2560, 1440)

def get_case_links(sitemap_url):
    """Extracts all case links from the sitemap."""
    driver.get(sitemap_url)
    time.sleep(3)  # Allow time for page to load
    case_links = [link.get_attribute("href") for link in driver.find_elements(By.XPATH, "//a[contains(@href, '/cases/open/')]")]
    return case_links

def analyze_row_content(row):
    """Helper function to analyze content structure of a row"""
    try:
        all_divs = row.find_elements(By.XPATH, ".//div")
        print(f"\nAnalyzing row with {len(all_divs)} divs:")
        
        for i, div in enumerate(all_divs):
            text = div.text.strip()
            if text:
                print(f"  Div {i+1}: '{text}'")
                
                # Check for specific patterns
                if "-" in text:
                    print(f"    Contains range delimiter")
                if "%" in text:
                    print(f"    Contains percentage")
                if "$" in text or any(c.isdigit() for c in text):
                    print(f"    Contains possible price")
    except Exception as e:
        print(f"Error analyzing row: {e}")

def scrape_case_data(case_url):
    """Scrapes case name, price, image, and items with odds."""
    driver.get(case_url)
    print(f"Loading case URL: {case_url}")
    time.sleep(3)  # Increased wait time for page load
    
    # Extract case name
    try:
        case_name = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "h1"))
        ).text.strip()
        print(f"Found case name: {case_name}")
    except Exception as e:
        print(f"Failed to get case name: {e}")
        return None

    # Initialize case price with default
    case_price = 0.0
    
    # Try multiple approaches to extract the price
    try:
        # Try to find the price in the page
        try:
            price_elements = driver.find_elements(By.XPATH, "//span[contains(@class, 'price') or contains(text(), '$')]")
            for el in price_elements:
                price_text = el.text.strip()
                price_match = re.search(r'\$?\s*(\d+[\.,]?\d*)', price_text)
                if price_match:
                    case_price = float(price_match.group(1))
                    print(f"Found case price from page: ${case_price}")
                    break
        except Exception as e:
            print(f"Error extracting price from page: {e}")
            
        # If we couldn't find it, try JS extraction
        if case_price == 0.0:
            try:
                price_js = driver.execute_script(
                    "return Array.from(document.querySelectorAll('.header-bottom__text .second-text')).find(el => el.textContent.includes('$')).textContent.trim()"
                )
                price_match = re.search(r'(\d+\.\d+)', price_js)
                if price_match:
                    case_price = float(price_match.group(1))
                    print(f"JS extracted price: ${case_price}")
            except Exception as e:
                print(f"Error extracting price with JS: {e}")
    except Exception as e:
        print(f"All price extraction methods failed: {e}")

    # Click on the 'Check odds range' button to open modal
    try:
        # Try several possible button selectors
        button_selectors = [
            "//button[@data-qa='check-odds-range-button']",
            "//button[contains(text(), 'Check odds')]",
            "//button[contains(@class, 'odds')]",
            "//div[contains(@class, 'odds')]//button"
        ]
        
        button = None
        for selector in button_selectors:
            try:
                button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, selector))
                )
                print(f"Found button using selector: {selector}")
                break
            except:
                continue
        
        if not button:
            print("Could not find the odds button with any selector")
            # Take screenshot for debugging
            driver.save_screenshot("debug_button_not_found.png")
            return None
        
        # Scroll to the button and ensure it's visible
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
        time.sleep(1)
        
        # Click the button
        button.click()
        print("Clicked on the odds button")
        time.sleep(2)  # Wait for modal to appear
    except Exception as e:
        print(f"Failed to open modal: {e}")
        driver.save_screenshot("debug_click_failed.png")
        return None

    # Try to find the modal using multiple approaches
    modal = None
    modal_selectors = [
        "//div[contains(@class, 'modal') or contains(@class, 'popup')]",
        "//div[@role='dialog']",
        "//div[contains(@class, 'odds') and contains(@class, 'container')]",
        "body > div:last-child > div:last-child > div", # More generic approach
        "//div[contains(., 'Odds')]" # Look for content
    ]
    
    for selector in modal_selectors:
        try:
            modal = WebDriverWait(driver, 5).until(
                EC.visibility_of_element_located((By.XPATH, selector))
            )
            print(f"Found modal using selector: {selector}")
            break
        except:
            continue
    
    if not modal:
        print("Could not find the modal with any selector")
        driver.save_screenshot("debug_modal_not_found.png")
        return None
    
    # Extract case details from modal header instead of page
    try:
        # Try extracting with exact XPath selectors provided
        try:
            modal_case_name_element = modal.find_element(By.XPATH, ".//div/div/div[2]/div[2]/div[2]/p[1]")
            modal_case_price_element = modal.find_element(By.XPATH, ".//div/div/div[2]/div[2]/div[2]/p[2]")
        except:
            # Fallback to more generic selectors
            modal_case_name_element = modal.find_element(By.XPATH, ".//p[@class='first-text']")
            modal_case_price_element = modal.find_element(By.XPATH, ".//p[@class='second-text']")
        
        if modal_case_name_element:
            modal_case_name = modal_case_name_element.text.strip()
            print(f"Found case name from modal: {modal_case_name}")
            # Update the case name if we found it in the modal
            case_name = modal_case_name
        
        if modal_case_price_element:
            price_text = modal_case_price_element.text.strip()
            print(f"Raw price text: {price_text}")
            
            # Extract price using a more flexible regex that handles the HTML comments
            price_match = re.search(r'\$?\s*(\d+[\.,]?\d*)', price_text)
            if price_match:
                modal_case_price = float(price_match.group(1))
                print(f"Found case price from modal: ${modal_case_price}")
                # Update the case price if we found it in the modal
                case_price = modal_case_price
    except Exception as e:
        print(f"Error extracting case details from modal header: {e}")
        # Take a screenshot specifically of the modal header area
        driver.save_screenshot("modal_header_error.png")
        # Continue with the already extracted values if this fails

    # Initialize case image path
    case_image = ""  # This will be updated from the modal

    # Extract case image from modal
    case_image_path = ""
    try:
        case_img_element = modal.find_element(By.XPATH, ".//div/div/div[2]/div[2]/div[1]/img")
        if case_img_element:
            # Try to get srcset attribute
            srcset = case_img_element.get_attribute("srcset")
            
            if srcset:
                # Parse srcset to get the highest resolution image URL
                srcset_parts = srcset.split(',')
                highest_res = srcset_parts[-1].strip()
                image_url = highest_res.split(' ')[0]
                
                print(f"Found case image URL from modal: {image_url}")
                
                # Create filename from case name
                filename = sanitize_filename(case_name) + ".png"
                image_path = os.path.join(CASE_IMAGE_DIR, filename)
                
                # Download and save the image
                try:
                    response = requests.get(image_url, stream=True)
                    if response.status_code == 200:
                        with open(image_path, 'wb') as f:
                            for chunk in response.iter_content(1024):
                                f.write(chunk)
                        print(f"Saved case image to {image_path}")
                        
                        # Set the image path for the JSON output
                        case_image = f"/{CASE_IMAGE_DIR}/{filename}"
                    else:
                        print(f"Failed to download case image: HTTP {response.status_code}")
                except Exception as e:
                    print(f"Error saving case image: {e}")
    except Exception as e:
        print(f"Error extracting case image from modal: {e}")

    # Extract items from modal
    items = []
    try:
        # Take screenshot of the modal for debugging
        driver.save_screenshot("modal_found.png")
        
        # Try to identify item rows using multiple approaches
        row_selectors = [
            ".//div[contains(@class, 'row') or contains(@class, 'item')]",
            ".//div[.//div[contains(@class, 'item-name')]]",
            ".//div[.//div[contains(@class, 'odds')]]"
        ]
        
        rows = []
        for selector in row_selectors:
            try:
                found_rows = modal.find_elements(By.XPATH, selector)
                if found_rows and len(found_rows) > 0:
                    rows = found_rows
                    print(f"Found {len(rows)} rows using selector: {selector}")
                    break
            except:
                continue
        
        if not rows:
            print("Could not find item rows")
            return {
                "name": case_name,
                "price": case_price,
                "image": case_image,
                "items": []
            }
        
        # Skip the header row (first row)
        for row in rows[1:]:
            try:
                # Before processing a row, check if it has any divs
                all_divs = row.find_elements(By.XPATH, ".//div")
                if not all_divs:
                    print("Skipping empty row")
                    continue

                # If we only have one div with "ST" text, this is likely a duplicate row
                if len(all_divs) == 1 and all_divs[0].text.strip() == "ST":
                    print("Skipping duplicate StatTrak row")
                    continue

                # Analyze row content for debugging
                analyze_row_content(row)
        
                # Extract text content of the row for debugging
                row_text = row.text
                print(f"Row content: {row_text}")
        
                
                # Try to extract item details using multiple approaches
                item_name = None
                name_selectors = [
                    ".//div[contains(@class, 'item-name')]", 
                    ".//div[contains(@class, 'name')]",
                    ".//div[1]"  # First div might be the name
                ]
                # Check if this is a StatTrak item
                is_stattrak = "ST" in row_text and row_text.strip().startswith("ST")

                for selector in name_selectors:
                    try:
                        name_element = row.find_element(By.XPATH, selector)
                        if name_element and name_element.text.strip():
                            item_name = name_element.text.strip()
                            # Handle StatTrak items by prepending if needed
                            if is_stattrak and not item_name.startswith("StatTrak™") and not item_name.startswith("ST"):
                                item_name = "StatTrak™ " + item_name
                            break
                    except:
                        continue
                
                # Clean up item name to properly handle StatTrak
                if item_name:
                    # Replace "ST\n" with "StatTrak™ "
                    if "ST\n" in item_name:
                        item_name = item_name.replace("ST\n", "StatTrak™ ")
                    # Also handle other StatTrak variants
                    elif item_name.strip() == "ST":
                        # Look for the name in the full row text
                        row_text_lines = row_text.strip().split('\n')
                        if len(row_text_lines) > 1:
                            item_name = "StatTrak™ " + row_text_lines[1]
                
                # Similarly try multiple selectors for price and odds
                item_price = 0.0
                price_selectors = [
                    ".//div[contains(@class, 'item-price')]", 
                    ".//div[contains(@class, 'price')]",
                    ".//div[contains(text(), '$')]"
                ]
                
                for selector in price_selectors:
                    try:
                        price_element = row.find_element(By.XPATH, selector)
                        if price_element and price_element.text.strip():
                            price_text = price_element.text.strip()
                            # Extract the numeric part if there's a dollar sign
                            if "$" in price_text:
                                item_price = float(price_text.replace("$", ""))
                            else:
                                # Look for any numeric pattern
                                price_match = re.search(r'\d+\.\d+', price_text)
                                if price_match:
                                    item_price = float(price_match.group(0))
                            break
                    except:
                        continue
                
                # Updated odds range parsing
                odds_range = [0, 0]
                odds_selectors = [
                    ".//div[contains(text(), '-')]",  # Look specifically for text with hyphens
                    ".//div[contains(@class, 'odds')]", 
                    ".//div[contains(text(), '%')]",
                    ".//div[last()]"  # Last div might be the odds
                ]
                
                for selector in odds_selectors:
                    try:
                        odds_element = row.find_element(By.XPATH, selector)
                        if odds_element and odds_element.text.strip():
                            odds_text = odds_element.text.strip()
                            
                            # Look for patterns like "1 - 14326"
                            range_pattern = r"(\d+)\s*-\s*(\d+)"
                            match = re.search(range_pattern, odds_text)
                            if match:
                                odds_range = [int(match.group(1)), int(match.group(2))]
                                print(f"Parsed odds range: {odds_range} from '{odds_text}'")
                                break
                    except Exception as e:
                        print(f"Error parsing odds: {e}")
                        continue
                
                # Extract odds percentage
                odds_percentage = "0%"
                try:
                    percentage_element = row.find_element(By.XPATH, ".//div[contains(text(), '%')]")
                    if percentage_element and percentage_element.text.strip():
                        odds_percentage = percentage_element.text.strip()
                        print(f"Parsed odds percentage: {odds_percentage}")
                except:
                    pass

                # Extract item image if present
                item_image_path = ""
                try:
                    # Try to find image element in the row
                    img_element = row.find_element(By.XPATH, ".//img")
                    if img_element:
                        # Try to get srcset attribute first
                        srcset = img_element.get_attribute("srcset")
                        
                        if (srcset):
                            # Parse srcset to get the highest resolution image URL
                            # Format is typically: "url1 1x, url2 2x"
                            srcset_parts = srcset.split(',')
                            # Take the last part (usually highest resolution)
                            highest_res = srcset_parts[-1].strip()
                            # Extract just the URL (remove the '2x' part)
                            image_url = highest_res.split(' ')[0]
                            
                            print(f"Found image URL from srcset: {image_url}")
                        else:
                            # Fallback to src attribute
                            image_url = img_element.get_attribute("src")
                            print(f"Found image URL from src: {image_url}")
                            
                        if image_url:
                            # Create filename from item name
                            filename = sanitize_filename(item_name) + ".png"
                            image_path = os.path.join(IMAGE_DIR, filename)
                            
                            # Download and save the image
                            try:
                                response = requests.get(image_url, stream=True)
                                if response.status_code == 200:
                                    with open(image_path, 'wb') as f:
                                        for chunk in response.iter_content(1024):
                                            f.write(chunk)
                                    print(f"Saved image to {image_path}")
                                    
                                    # Set the image path for the JSON output
                                    # Use forward slashes for web paths
                                    item_image_path = f"/{IMAGE_DIR}/{filename}"
                                else:
                                    print(f"Failed to download image: HTTP {response.status_code}")
                            except Exception as e:
                                print(f"Error saving image: {e}")
                except Exception as e:
                    print(f"Error extracting image: {e}")

                # When adding the item to your items list:
                if item_name:  # Only add if we at least got a name
                    items.append({
                        "name": item_name,
                        "price": item_price,
                        "range": odds_range,
                        "odds": odds_percentage,
                        "image": item_image_path  # Add the image path
                    })
                    print(f"Added item: {item_name}, ${item_price}, range: {odds_range}, odds: {odds_percentage}, image: {item_image_path}")
                
            except Exception as e:
                print(f"Error processing row: {e}")
                continue
    except Exception as e:
        print(f"Failed to extract items: {e}")

    return {
        "name": case_name,
        "price": case_price,
        "image": case_image,
        "items": items
    }

def get_skinclub_cases():
    """Scrapes specific cases from the sitemap and saves to JSON."""
    sitemap_url = "https://skin.club/en/sitemap.html"
    all_case_links = get_case_links(sitemap_url)
    print(f"Found {len(all_case_links)} case links in sitemap")
    
    # Define case names you want (in lowercase for easier matching)
    wanted_cases = ["milspec", "fireandwater", "rainbow"]
    
    # Filter to only the cases you want
    case_links = []
    for link in all_case_links:
        # Extract the case name from the URL
        case_name = link.split("/")[-1].lower()
        if case_name in wanted_cases:
            case_links.append(link)
    
    print(f"Filtered to {len(case_links)} specific cases: {', '.join([link.split('/')[-1] for link in case_links])}")
    
    # Rest of your function remains the same...
    
    formatted_cases = {}
    for case_url in case_links:
        print(f"\n--- Processing case: {case_url} ---")
        case_data = scrape_case_data(case_url)
        if case_data:
            # Create a camelCase key from the case name
            if " " in case_data["name"]:
                words = case_data["name"].split()
                case_key = words[0].lower() + ''.join(word.capitalize() for word in words[1:])
            else:
                case_key = case_data["name"].lower()
            
            # Remove any special characters from the key
            case_key = re.sub(r'[^a-zA-Z0-9]', '', case_key)
            
            # Format the output in the exact structure you need
            formatted_cases[case_key] = {
                "name": case_data["name"],
                "price": case_data["price"],
                "image": case_data["image"],
                "items": case_data["items"]
            }
            
            print(f"Successfully scraped case: {case_data['name']} with key: {case_key}")
        else:
            print(f"Failed to scrape case: {case_url}")
        time.sleep(2)  # Increased wait between cases

    return formatted_cases

def get_filtered_cases(keywords=None):
    """
    Scrapes cases filtered by keywords.
    
    Args:
        keywords (list): List of keywords to filter cases by, e.g. ["knife", "dragon"]
                        If None, scrapes all cases.
    """
    sitemap_url = "https://skin.club/en/sitemap.html"
    all_case_links = get_case_links(sitemap_url)
    print(f"Found {len(all_case_links)} case links in sitemap")
    
    # If no keywords provided, use all links
    if not keywords:
        filtered_cases = all_case_links
        print("No filters applied - processing all cases")
    else:
        # Filter cases by keywords
        filtered_cases = []
        for link in all_case_links:
            case_path = link.lower()
            if any(keyword.lower() in case_path for keyword in keywords):
                filtered_cases.append(link)
        
        print(f"Filtered to {len(filtered_cases)} cases matching keywords: {', '.join(keywords)}")
        print(f"Cases to process: {', '.join([link.split('/')[-1] for link in filtered_cases])}")
    
    formatted_cases = {}
    for case_url in filtered_cases:
        print(f"\n--- Processing case: {case_url} ---")
        case_data = scrape_case_data(case_url)
        if case_data:
            # Create a camelCase key from the case name
            if " " in case_data["name"]:
                words = case_data["name"].split()
                case_key = words[0].lower() + ''.join(word.capitalize() for word in words[1:])
            else:
                case_key = case_data["name"].lower()
            
            # Remove any special characters from the key
            case_key = re.sub(r'[^a-zA-Z0-9]', '', case_key)
            
            # Format the output in the exact structure you need
            formatted_cases[case_key] = {
                "name": case_data["name"],
                "price": case_data["price"],
                "image": case_data["image"],
                "items": case_data["items"]
            }
            
            print(f"Successfully scraped case: {case_data['name']} with key: {case_key}")
        else:
            print(f"Failed to scrape case: {case_url}")
        time.sleep(2)  # Increased wait between cases

    return formatted_cases

def sanitize_filename(name):
    """Convert item name to a valid filename."""
    # Replace special characters and spaces
    sanitized = re.sub(r'[\\/*?:"<>|]', "", name)
    sanitized = sanitized.replace(" | ", "_")
    sanitized = sanitized.replace("(", "")
    sanitized = sanitized.replace(")", "")
    sanitized = sanitized.replace(" ", "_")
    sanitized = sanitized.replace("™", "")
    sanitized = sanitized.replace("-", "_")
    return sanitized.lower()

# Run the scraper and save data
try:
    print("Starting case scraping process...")
    # Use the new function with keywords
    cases_data = get_filtered_cases(keywords=["knife", "knives"])
    
    # Format as pure JavaScript object with proper UTF-8 encoding
    with open("cases.js", "w", encoding="utf-8") as f:
        # Rest of your code remains the same...
        f.write("const cases = {\n")
        for key, case in cases_data.items():
            f.write(f"  {key}: {{\n")
            f.write(f"    name: \"{case['name']}\",\n")
            f.write(f"    price: {case['price']},\n")
            f.write(f"    image: \"{case['image']}\",\n")
            f.write(f"    items: [\n")
            
            for item in case['items']:
                # Clean the item name - remove newlines and normalize spacing
                clean_name = item['name'].replace("\n", " ").strip()
                while "  " in clean_name:  # Replace double spaces with single
                    clean_name = clean_name.replace("  ", " ")
                    
                f.write(f"      {{ name: \"{clean_name}\", price: {item['price']}, " + 
                        f"range: {item['range']}, odds: \"{item['odds']}\", " +
                        f"image: \"{item.get('image', '')}\" }},\n")
            
            f.write("    ]\n")
            f.write("  },\n")
        f.write("};")
    
    print(f"Scraping complete. Scraped {len(cases_data)} cases. Data saved to cases.js")
    
    # Also save regular JSON for backup
    with open("cases.json", "w") as f:
        json.dump(cases_data, f, indent=2)
    
except Exception as e:
    print(f"Error during scraping: {e}")
finally:
    # Close WebDriver
    driver.quit()