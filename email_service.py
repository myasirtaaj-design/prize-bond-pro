"""
Email notification service for Prize Bond Pro.
Uses Gmail SMTP or environment-configured SMTP server.
"""
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Email configuration from environment variables
SMTP_SERVER = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
SMTP_USERNAME = os.environ.get('SMTP_USERNAME', '')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
FROM_EMAIL = os.environ.get('FROM_EMAIL', SMTP_USERNAME)
FROM_NAME = os.environ.get('FROM_NAME', 'Prize Bond Pro')


def send_email(to_email, subject, html_content, text_content=None):
    """
    Send an email using configured SMTP server.
    Returns True on success, False on failure.
    """
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        print("Email not configured - SMTP_USERNAME and SMTP_PASSWORD required")
        return False
    
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{FROM_NAME} <{FROM_EMAIL}>"
        msg['To'] = to_email
        
        # Add text version if provided
        if text_content:
            msg.attach(MIMEText(text_content, 'plain'))
        
        # Add HTML version
        msg.attach(MIMEText(html_content, 'html'))
        
        # Connect and send
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(FROM_EMAIL, to_email, msg.as_string())
        
        print(f"Email sent successfully to {to_email}")
        return True
        
    except Exception as e:
        print(f"Failed to send email to {to_email}: {e}")
        return False


def send_winner_notification(to_email, username, winning_bonds):
    """
    Send notification when user's bond wins.
    winning_bonds: list of dicts with bond details
    """
    subject = "🎉 Congratulations! Your Prize Bond Won!"
    
    # Build the HTML content
    bonds_html = ""
    for bond in winning_bonds:
        bonds_html += f"""
        <tr>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">{bond.get('bond_number', 'N/A')}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">Rs. {bond.get('category', 'N/A')}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee; color: #10b981; font-weight: bold;">{bond.get('prize_type', 'Winner')}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">{bond.get('prize_amount', 'N/A')}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">{bond.get('draw_date', 'N/A')}</td>
        </tr>
        """
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #0f172a; margin: 0; padding: 20px;">
        <div style="max-width: 600px; margin: 0 auto; background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); border-radius: 16px; overflow: hidden; border: 1px solid #334155;">
            <div style="background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); padding: 30px; text-align: center;">
                <h1 style="color: white; margin: 0; font-size: 28px;">🎉 Congratulations!</h1>
                <p style="color: rgba(255,255,255,0.9); margin: 10px 0 0 0;">Your Prize Bond Won!</p>
            </div>
            
            <div style="padding: 30px;">
                <p style="color: #e2e8f0; font-size: 16px;">
                    Dear <strong>{username}</strong>,
                </p>
                <p style="color: #94a3b8; font-size: 14px; line-height: 1.6;">
                    Great news! We checked your prize bonds against the latest draw results and found <strong style="color: #10b981;">{len(winning_bonds)} winning bond(s)</strong>!
                </p>
                
                <table style="width: 100%; border-collapse: collapse; margin: 20px 0; background: rgba(255,255,255,0.05); border-radius: 8px; overflow: hidden;">
                    <thead>
                        <tr style="background: rgba(59, 130, 246, 0.2);">
                            <th style="padding: 12px; text-align: left; color: #e2e8f0; font-size: 12px;">Bond Number</th>
                            <th style="padding: 12px; text-align: left; color: #e2e8f0; font-size: 12px;">Category</th>
                            <th style="padding: 12px; text-align: left; color: #e2e8f0; font-size: 12px;">Prize</th>
                            <th style="padding: 12px; text-align: left; color: #e2e8f0; font-size: 12px;">Amount</th>
                            <th style="padding: 12px; text-align: left; color: #e2e8f0; font-size: 12px;">Draw Date</th>
                        </tr>
                    </thead>
                    <tbody style="color: #e2e8f0; font-size: 14px;">
                        {bonds_html}
                    </tbody>
                </table>
                
                <p style="color: #94a3b8; font-size: 14px; line-height: 1.6;">
                    Please visit your nearest National Savings office to claim your prize. Don't forget to bring your original prize bond and valid ID.
                </p>
                
                <div style="text-align: center; margin-top: 30px;">
                    <a href="https://prize-bond-pro.onrender.com/dashboard" style="display: inline-block; background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); color: white; text-decoration: none; padding: 12px 30px; border-radius: 8px; font-weight: 600;">
                        View Dashboard
                    </a>
                </div>
            </div>
            
            <div style="background: rgba(0,0,0,0.2); padding: 20px; text-align: center; border-top: 1px solid #334155;">
                <p style="color: #64748b; font-size: 12px; margin: 0;">
                    Prize Bond Pro - Official checker via savings.gov.pk
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    text_content = f"""
    Congratulations {username}!
    
    Your Prize Bond Won!
    
    We found {len(winning_bonds)} winning bond(s) in the latest draw.
    
    Please visit your nearest National Savings office to claim your prize.
    
    Prize Bond Pro
    """
    
    return send_email(to_email, subject, html_content, text_content)


def send_no_win_summary(to_email, username, total_bonds, draw_date):
    """
    Send summary notification when no bonds won (optional).
    """
    subject = f"Prize Bond Check Complete - Draw {draw_date}"
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
    </head>
    <body style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #0f172a; margin: 0; padding: 20px;">
        <div style="max-width: 600px; margin: 0 auto; background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); border-radius: 16px; overflow: hidden; border: 1px solid #334155;">
            <div style="background: #334155; padding: 30px; text-align: center;">
                <h1 style="color: white; margin: 0; font-size: 24px;">Draw Check Complete</h1>
            </div>
            
            <div style="padding: 30px;">
                <p style="color: #e2e8f0; font-size: 16px;">
                    Dear <strong>{username}</strong>,
                </p>
                <p style="color: #94a3b8; font-size: 14px; line-height: 1.6;">
                    We checked your <strong>{total_bonds}</strong> saved bonds against the draw dated <strong>{draw_date}</strong>.
                </p>
                <p style="color: #94a3b8; font-size: 14px; line-height: 1.6;">
                    Unfortunately, none of your bonds won this time. Don't worry - there's always the next draw! 🍀
                </p>
                
                <div style="text-align: center; margin-top: 30px;">
                    <a href="https://prize-bond-pro.onrender.com/dashboard" style="display: inline-block; background: #475569; color: white; text-decoration: none; padding: 12px 30px; border-radius: 8px; font-weight: 600;">
                        View Dashboard
                    </a>
                </div>
            </div>
            
            <div style="background: rgba(0,0,0,0.2); padding: 20px; text-align: center; border-top: 1px solid #334155;">
                <p style="color: #64748b; font-size: 12px; margin: 0;">
                    Prize Bond Pro - Official checker via savings.gov.pk
                </p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return send_email(to_email, subject, html_content)
