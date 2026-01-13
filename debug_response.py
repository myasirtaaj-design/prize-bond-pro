import requests
from bs4 import BeautifulSoup

# Test what savings.gov.pk returns for a search

url = "https://www.savings.gov.pk/latest/results.php"

# Test with category 1500 (country=4), a recent draw date
# Let's use a dummy number and see the response structure

payload = {
    'country': '4',  # 1500
    'state': '433',  # A recent draw ID (from our earlier inspection)
    'range_from': '',
    'range_to': '',
    'pb_number_list': '123456,039478',  # Test numbers
    'btnsearch': 'Search'
}

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

print("Sending request to savings.gov.pk...")
r = requests.post(url, data=payload, headers=headers)
print(f"Status: {r.status_code}")

if r.status_code == 200:
    soup = BeautifulSoup(r.text, 'html.parser')
    
    # Find all tables
    tables = soup.find_all('table')
    print(f"\nFound {len(tables)} tables")
    
    # Look for result indicators
    text = r.text.lower()
    
    if 'no record' in text or 'oops' in text or 'try again' in text:
        print("\n*** APPEARS TO BE 'NO MATCH' RESPONSE ***")
    
    # Print key parts of the page
    print("\n--- Page Title ---")
    if soup.title:
        print(soup.title.text)
    
    # Look for specific result sections
    print("\n--- Looking for result containers ---")
    
    # Check for common result patterns
    result_divs = soup.find_all(['div', 'table'], class_=lambda x: x and ('result' in str(x).lower() or 'prize' in str(x).lower()))
    print(f"Result-related divs/tables: {len(result_divs)}")
    
    # Print first 2000 chars of page to understand structure
    print("\n--- First 2000 chars of response ---")
    print(r.text[:2000])
    
    print("\n--- Last 1000 chars of response ---")
    print(r.text[-1000:])
else:
    print(f"Request failed: {r.status_code}")
