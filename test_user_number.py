import requests
from bs4 import BeautifulSoup
import re

# Test with user's number: 759071 in Category 100

url = "https://www.savings.gov.pk/latest/results.php"

# First, let's get the draw dates for category 100
print("Step 1: Getting draw dates for Category 100...")
ajax_url = "https://www.savings.gov.pk/latest/ajaxData.php"
ajax_payload = {'id': '1'}  # 100 = 1
ajax_headers = {'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'}

r = requests.post(ajax_url, data=ajax_payload, headers=ajax_headers)
soup = BeautifulSoup(r.text, 'html.parser')
dates = []
for opt in soup.find_all('option'):
    val = opt.get('value')
    text = opt.text.strip()
    if val:
        dates.append((val, text))
        
print(f"Found {len(dates)} draw dates:")
for val, text in dates[:5]:
    print(f"  {val}: {text}")

# Now test with "All" dates first
print("\n\nStep 2: Checking 759071 with 'All' dates...")
payload = {
    'country': '1',  # 100
    'state': 'all',  # All draws
    'range_from': '',
    'range_to': '',
    'pb_number_list': '759071',
    'btnsearch': 'Search'
}

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Content-Type': 'application/x-www-form-urlencoded',
    'Origin': 'https://www.savings.gov.pk',
    'Referer': 'https://www.savings.gov.pk/latest/results.php'
}

r = requests.post(url, data=payload, headers=headers, timeout=30)
print(f"Status: {r.status_code}")

if r.status_code == 200:
    response_text = r.text
    soup = BeautifulSoup(response_text, 'html.parser')
    
    has_winner = 'you won' in response_text.lower()
    is_no_match = 'oops' in response_text.lower()
    
    print(f"Has 'YOU WON': {has_winner}")
    print(f"Has 'OOPS': {is_no_match}")
    
    if has_winner:
        div_rows = soup.find_all('div', class_='divTableRow')
        print(f"Found {len(div_rows)} result rows")
        
        for row in div_rows:
            cells = row.find_all('div', class_='divTableCell')
            if len(cells) >= 2:
                cell_texts = [c.get_text(strip=True) for c in cells]
                print(f"  Row: {cell_texts}")
                
                # Check if this row has 759071
                if '759071' in cell_texts:
                    print(f"  >>> FOUND 759071 as winner!")
    else:
        print("No winner found in response")
        # Check if the number appears anywhere in text
        if '759071' in response_text:
            print("But 759071 IS in the response text somewhere")
