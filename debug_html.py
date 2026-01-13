import requests

# Debug: Get raw HTML and save to file

url = "https://www.savings.gov.pk/latest/results.php"

payload = {
    'country': '4',  
    'state': '408',  
    'range_from': '',
    'range_to': '',
    'pb_number_list': '633542',  
    'btnsearch': 'Search'
}

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Content-Type': 'application/x-www-form-urlencoded',
    'Origin': 'https://www.savings.gov.pk',
    'Referer': 'https://www.savings.gov.pk/latest/results.php'
}

print("Fetching response...")
r = requests.post(url, data=payload, headers=headers, timeout=30)
print(f"Status: {r.status_code}, Length: {len(r.text)}")

# Save to file
with open('debug_response.html', 'w', encoding='utf-8') as f:
    f.write(r.text)
print("Saved to debug_response.html")

# Check for key indicators
if '633542' in r.text:
    print("✓ Bond number 633542 IS in response")
else:
    print("✗ Bond number 633542 NOT in response")

if 'first' in r.text.lower():
    print("✓ 'first' found in response")
if 'prize' in r.text.lower():
    print("✓ 'prize' found in response")
if 'table' in r.text.lower():
    print("✓ 'table' tag found in response")
if 'oops' in r.text.lower():
    print("✗ 'oops' found - no match message")

# Find where 633542 appears if at all
idx = r.text.find('633542')
if idx != -1:
    print(f"\n--- Context around 633542 ---")
    print(r.text[max(0, idx-200):idx+200])
