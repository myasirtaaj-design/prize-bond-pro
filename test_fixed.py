import requests
from bs4 import BeautifulSoup
import re

# Test the FIXED detection logic

url = "https://www.savings.gov.pk/latest/results.php"

payload = {
    'country': '4',  # 1500
    'state': '408',  # Nov 15, 2024
    'range_from': '',
    'range_to': '',
    'pb_number_list': '633542,039478,123456',
    'btnsearch': 'Search'
}

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Content-Type': 'application/x-www-form-urlencoded',
    'Origin': 'https://www.savings.gov.pk',
    'Referer': 'https://www.savings.gov.pk/latest/results.php'
}

print("Testing FIXED detection with known winner...")
r = requests.post(url, data=payload, headers=headers, timeout=30)
print(f"Status: {r.status_code}")

if r.status_code == 200:
    response_text = r.text
    soup = BeautifulSoup(response_text, 'html.parser')
    
    has_winner = 'you won' in response_text.lower()
    is_no_match = 'oops' in response_text.lower()
    
    print(f"Has 'YOU WON' message: {has_winner}")
    print(f"Has 'OOPS' message: {is_no_match}")
    
    winning_numbers = {}
    
    if has_winner and not is_no_match:
        div_rows = soup.find_all('div', class_='divTableRow')
        print(f"Found {len(div_rows)} divTableRow elements")
        
        for row in div_rows:
            cells = row.find_all('div', class_='divTableCell')
            if len(cells) >= 2:
                cell_texts = [c.get_text(strip=True) for c in cells]
                print(f"  Row cells: {cell_texts}")
                
                prize_type = None
                first_cell = cell_texts[0].lower() if cell_texts else ''
                
                if first_cell == 'first':
                    prize_type = '1st Prize'
                elif first_cell == 'second':
                    prize_type = '2nd Prize'
                elif first_cell == 'third':
                    prize_type = '3rd Prize'
                
                if prize_type and len(cell_texts) > 1:
                    bond_num = cell_texts[1].strip()
                    if re.match(r'^\d{6}$', bond_num):
                        winning_numbers[bond_num] = prize_type
                        print(f"    -> WINNER: {bond_num} = {prize_type}")
    
    print(f"\n=== Detected Winners ===")
    for num, prize in winning_numbers.items():
        print(f"  {num}: {prize}")
    
    test_bonds = ['633542', '039478', '123456']
    print("\n=== Results for test bonds ===")
    for bond in test_bonds:
        if bond in winning_numbers:
            print(f"  {bond}: {winning_numbers[bond]} [WINNER]")
        else:
            print(f"  {bond}: No Prize")
