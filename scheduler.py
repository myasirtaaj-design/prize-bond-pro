"""
Scheduler for automatic prize bond checking.
This module handles checking for new draws and notifying users.
"""
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from bs4 import BeautifulSoup
import database
from email_service import send_winner_notification, send_no_win_summary


def get_latest_draw_dates():
    """Fetch the latest draw dates from savings.gov.pk."""
    try:
        response = requests.post(
            "https://www.savings.gov.pk/latest/ajaxData.php",
            data={'type': 'category'},
            headers={
                'Content-Type': 'application/x-www-form-urlencoded',
                'Origin': 'https://www.savings.gov.pk',
                'Referer': 'https://www.savings.gov.pk/latest/results.php'
            },
            timeout=30
        )
        return response.json() if response.status_code == 200 else []
    except Exception as e:
        print(f"Error fetching draw dates: {e}")
        return []


def check_bond(category, bond_number, draw_date="All"):
    """Check a single bond against the official site."""
    try:
        response = requests.post(
            "https://www.savings.gov.pk/latest/results.php",
            data={
                'type': 'category',
                'category': category,
                'ddate': draw_date,
                'pbnum': bond_number
            },
            headers={
                'Content-Type': 'application/x-www-form-urlencoded',
                'Origin': 'https://www.savings.gov.pk',
                'Referer': 'https://www.savings.gov.pk/latest/results.php'
            },
            timeout=30
        )
        
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        results = []
        
        # Parse div-based table structure
        rows = soup.find_all('div', class_='divTableRow')
        for row in rows:
            cells = row.find_all('div', class_='divTableCell')
            if len(cells) >= 6:
                cell_texts = [cell.get_text(strip=True) for cell in cells]
                if cell_texts[0] in ['1st Prize', '2nd Prize', '3rd Prize']:
                    results.append({
                        'prize_type': cell_texts[0],
                        'bond_number': cell_texts[1],
                        'prize_amount': cell_texts[2],
                        'draw_place': cell_texts[3],
                        'draw_no': cell_texts[4],
                        'draw_date': cell_texts[5],
                        'category': category
                    })
        
        return results
        
    except Exception as e:
        print(f"Error checking bond {bond_number}: {e}")
        return None


def process_user_bonds(user, draw_date):
    """Check all bonds for a user and return winning bonds."""
    user_id = user['id']
    bonds = database.get_user_bonds(user_id)
    winning_bonds = []
    
    for bond in bonds:
        results = check_bond(bond['category'], bond['bond_number'], draw_date)
        if results:
            for result in results:
                result['saved_bond_number'] = bond['bond_number']
                winning_bonds.append(result)
    
    return winning_bonds


def run_scheduled_check(draw_date=None, force=False):
    """
    Main function to run scheduled checking.
    
    Args:
        draw_date: Specific draw date to check, or None to check latest
        force: If True, process even if already processed
    
    Returns:
        dict with results summary
    """
    # Initialize database
    database.init_db()
    
    # Get draw dates if not specified
    if not draw_date:
        dates = get_latest_draw_dates()
        if not dates:
            return {'success': False, 'error': 'Could not fetch draw dates'}
        # Use the first (latest) date
        draw_date = dates[0] if isinstance(dates[0], str) else dates[0].get('date', 'All')
    
    # Check if already processed
    if not force and database.is_draw_processed(draw_date):
        return {'success': True, 'message': f'Draw {draw_date} already processed', 'skipped': True}
    
    # Get all users with notifications enabled
    users = database.get_users_with_notifications()
    
    if not users:
        return {'success': True, 'message': 'No users with notifications enabled', 'users_checked': 0}
    
    results = {
        'success': True,
        'draw_date': draw_date,
        'users_checked': len(users),
        'winners_found': 0,
        'emails_sent': 0
    }
    
    for user in users:
        winning_bonds = process_user_bonds(user, draw_date)
        
        if winning_bonds:
            # User won! Send congratulations email
            results['winners_found'] += len(winning_bonds)
            if send_winner_notification(user['email'], user['username'], winning_bonds):
                results['emails_sent'] += 1
        else:
            # Optional: Send "no win" summary
            total_bonds = len(database.get_user_bonds(user['id']))
            # Uncomment to send "no win" emails:
            # send_no_win_summary(user['email'], user['username'], total_bonds, draw_date)
    
    # Mark draw as processed
    database.mark_draw_processed(draw_date)
    
    return results


# For running directly or via cron
if __name__ == '__main__':
    print("Running scheduled prize bond check...")
    result = run_scheduled_check()
    print(f"Result: {result}")
