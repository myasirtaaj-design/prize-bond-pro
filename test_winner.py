import requests
from bs4 import BeautifulSoup
import re

# Test the fixed detection logic with a known winner

url = "https://www.savings.gov.pk/latest/results.php"

# Test with known 1st prize winner from Nov 15, 2024 draw (1500 category)
# Winner: 633542

payload = {
    'country': '4',  # 1500
    'state': '408',  # Nov 15, 2024
    'range_from': '',
    'range_to': '',
    'pb_number_list': '633542,039478,123456',  # 1 winner + 2 non-winners
    'btnsearch': 'Search'
}

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Content-Type': 'application/x-www-form-urlencoded',
    'Origin': 'https://www.savings.gov.pk',
    'Referer': 'https://www.savings.gov.pk/latest/results.php'
}

print("Testing with known winner 633542 + non-winners...")
r = requests.post(url, data=payload, headers=headers, timeout=30)
print(f"Status: {r.status_code}")

if r.status_code == 200:
    response_text = r.text
    soup = BeautifulSoup(response_text, 'html.parser')
    
    is_no_match = 'oops' in response_text.lower() or 'try again' in response_text.lower()
    print(f"Is 'No Match' page: {is_no_match}")
    
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables")
    
    winning_numbers = {}
    
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all(['td', 'th'])
            row_text = ' '.join([c.get_text(strip=True) for c in cells])
            
            prize_type = None
            if 'first' in row_text.lower():
                prize_type = '1st Prize'
            elif 'second' in row_text.lower():
                prize_type = '2nd Prize'
            elif 'third' in row_text.lower():
                prize_type = '3rd Prize'
            
            if prize_type:
                print(f"\n--- Found {prize_type} row ---")
                print(f"Row text: {row_text[:200]}...")
                for cell in cells:
                    cell_text = cell.get_text(strip=True)
                    if re.match(r'^\d{6}$', cell_text):
                        winning_numbers[cell_text] = prize_type
                        print(f"  Winner: {cell_text} -> {prize_type}")
    
    print(f"\n=== Detected Winners ===")
    for num, prize in winning_numbers.items():
        print(f"  {num}: {prize}")
    
    # Check our test bonds
    test_bonds = ['633542', '039478', '123456']
    print("\n=== Results for test bonds ===")
    for bond in test_bonds:
        if bond in winning_numbers:
            print(f"  {bond}: {winning_numbers[bond]} ✓")
        else:
            print(f"  {bond}: No Prize")
else:
    print(f"Request failed: {r.status_code}")
