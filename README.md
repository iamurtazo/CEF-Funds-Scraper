# CEF Connect Web Scraper

Scrapes pricing history from cefconnect.com for CEF funds.

## Setup

1. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Configure

Edit `scraper.py`:

### Set Fund Symbols (line 16)
```python
FUND_SYMBOLS = ["ACP", "ARDC", "GUG"]  # Add your symbols here
```

### Set Start Date (line 212)
```python
scrape_cef_data(5, start_date="08/01/2025")  # MM/DD/YYYY format
```

## Run

```bash
python scraper.py
```

Output: `data.csv` and `data.xlsx` with columns: Symbol, Date, Share Price, NAV, Premium/Discount

## Notes

- Gets ~30 days from start date
- No start_date = most recent month
- Saves progress every 10 funds to `data_progress.csv`
