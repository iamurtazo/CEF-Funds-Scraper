import pandas as pd
import time
import csv
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

FUND_SYMBOLS = ["ACP", "ARDC", "GUG", "ADX", "AEF"]

class CEFScraper:
    def __init__(self, headless=True):
        self.base_url = "https://www.cefconnect.com"
        self.driver = None
        self.headless = headless
    
    def setup_driver(self):
        """Initialize Chrome WebDriver"""
        options = Options()
        if self.headless:
            options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36')
        options.add_argument('--enable-javascript')
        
        # Fix webdriver-manager bug on Mac
        driver_path = ChromeDriverManager().install()
        if 'THIRD_PARTY_NOTICES' in driver_path or 'LICENSE' in driver_path:
            import os
            driver_dir = os.path.dirname(driver_path)
            actual_driver = os.path.join(driver_dir, 'chromedriver')
            if os.path.exists(actual_driver):
                driver_path = actual_driver
        
        service = Service(driver_path)
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.set_page_load_timeout(30)
        logger.info("WebDriver initialized")
    
    def close_driver(self):
        """Close WebDriver"""
        if self.driver:
            self.driver.quit()
    
    def navigate_to_fund(self, symbol):
        """Navigate to fund page"""
        try:
            url = f"{self.base_url}/fund/{symbol}"
            self.driver.get(url)
            time.sleep(3)
            return True
        except Exception as e:
            logger.error(f"Failed to navigate to {symbol}: {e}")
            return False
    
    def set_date_range(self, start_date):
        """Set start date for pricing history (~30 days from that date)"""
        try:
            date_input = self.driver.find_element(By.ID, "dp-phistory-date")
            
            # Field is readonly, use JavaScript to set value
            self.driver.execute_script(f"arguments[0].value = '{start_date}';", date_input)
            time.sleep(1)
            logger.info(f"Set start date to: {start_date}")
            
            go_button = self.driver.find_element(By.ID, "btn-pricing-history")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", go_button)
            time.sleep(1)
            self.driver.execute_script("arguments[0].click();", go_button)
            time.sleep(5)
            
            logger.info("Clicked GO button to load date range")
            return True
            
        except Exception as e:
            logger.warning(f"Could not set date range: {e}")
            import traceback
            logger.warning(traceback.format_exc())
            return False
    
    def navigate_to_pricing(self, start_date=None):
        """Click 'Pricing Information' tab"""
        try:
            # Click Pricing Information link
            pricing_link = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.LINK_TEXT, "Pricing Information"))
            )
            pricing_link.click()
            time.sleep(2)
            logger.info("Clicked 'Pricing Information' tab")
            
            # Set date if provided
            if start_date:
                self.set_date_range(start_date)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to navigate to pricing: {e}")
            return False
    
    def extract_daily_pricing(self, symbol):
        """Extract daily pricing data from pricing-history table"""
        try:
            # Wait for table to load
            table = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "pricing-history"))
            )
            logger.info(f"Found pricing-history table for {symbol}")
            
            # Wait for data to populate
            time.sleep(2)
            
            # Extract rows
            rows = table.find_elements(By.TAG_NAME, "tr")[1:]  # Skip header
            
            data = []
            for row in rows:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) < 4:
                    continue
                
                date = cells[0].text.strip()
                
                # Only accept valid date format (MM/DD/YYYY)
                if '/' in date and len(date.split('/')) == 3:
                    data.append({
                        'Symbol': symbol,
                        'Date': date,
                        'Share Price': cells[1].text.strip(),
                        'NAV': cells[2].text.strip(),
                        'Premium/Discount': cells[3].text.strip()
                    })
            
            logger.info(f"✓ {symbol}: Extracted {len(data)} records")
            return data
            
        except Exception as e:
            logger.error(f"Failed to extract data for {symbol}: {e}")
            return []
    
    def scrape_fund(self, symbol, start_date=None):
        """Scrape one fund"""
        if not self.navigate_to_fund(symbol):
            return []
        self.navigate_to_pricing(start_date=start_date)
        return self.extract_daily_pricing(symbol)
    
    def scrape_all(self, symbols, start_date=None):
        """Scrape all funds"""
        all_data = []
        
        try:
            self.setup_driver()
            
            for i, symbol in enumerate(symbols):
                logger.info(f"[{i+1}/{len(symbols)}] {symbol}")
                data = self.scrape_fund(symbol, start_date=start_date)
                all_data.extend(data)
                
                if (i + 1) % 10 == 0:
                    save_csv(all_data, 'data_progress.csv')
                time.sleep(3)
        finally:
            self.close_driver()
        
        return all_data

def save_csv(data, filename='data.csv'):
    """Save data to CSV"""
    if not data:
        return
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['Symbol', 'Date', 'Share Price', 'NAV', 'Premium/Discount'])
        writer.writeheader()
        writer.writerows(data)
    logger.info(f"✓ Saved {len(data)} records to {filename}")


def save_excel(data, filename='data.xlsx'):
    """Save data to Excel"""
    if not data:
        return
    
    df = pd.DataFrame(data)
    df.to_excel(filename, index=False, engine='openpyxl')
    logger.info(f"✓ Saved {len(data)} records to {filename}")


def scrape_cef_data(num_funds=None, start_date=None):
    """Main function to scrape CEF pricing data"""
    symbols = FUND_SYMBOLS[:num_funds] if num_funds else FUND_SYMBOLS
    
    print("CEF CONNECT SCRAPER")

    print(f"Funds to scrape: {len(symbols)}")
    if start_date:
        print(f"Start date: {start_date} (+ ~30 days)")
    else:
        print("Date range: Default (most recent month)")

    scraper = CEFScraper(headless=True)
    data = scraper.scrape_all(symbols, start_date=start_date)
    
    if data:
        save_csv(data, 'data.csv')
        save_excel(data, 'data.xlsx')
        print("finishetto!")
        print(f"CSV: {os.path.abspath('data.csv')}")
        print(f"Excel: {os.path.abspath('data.xlsx')}")

if __name__ == "__main__":
    scrape_cef_data(2, start_date="12/13/2020")
