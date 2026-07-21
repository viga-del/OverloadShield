import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

sender   = os.getenv('EMAIL_SENDER', '')
password = os.getenv('EMAIL_PASSWORD', '')
receiver = os.getenv('EMAIL_RECEIVER', '')
enabled  = os.getenv('EMAIL_ENABLED', 'false')

print(f"EMAIL_ENABLED  : {enabled}")
print(f"EMAIL_SENDER   : {sender}")
print(f"EMAIL_PASSWORD : {'*' * len(password) if password else 'NOT SET'}")
print(f"EMAIL_RECEIVER : {receiver}")
print()

if not sender or not password or not receiver:
    print("[FAIL] One or more fields are missing in .env — fix them first.")
    exit(1)

if enabled.lower() != 'true':
    print("[FAIL] EMAIL_ENABLED is not set to 'true' in .env")
    exit(1)

print("Connecting to smtp.gmail.com:587 ...")
try:
    with smtplib.SMTP('smtp.gmail.com', 587, timeout=10) as s:
        print("[OK] Connected")
        s.ehlo()
        s.starttls()
        print("[OK] TLS started")
        s.login(sender, password)
        print("[OK] Login successful")

        msg = MIMEMultipart('alternative')
        msg['Subject'] = '[OverloadShield] Test Alert Email'
        msg['From']    = sender
        msg['To']      = receiver
        msg.attach(MIMEText("""
        <html><body style='font-family:Arial'>
          <h2 style='color:#c0392b'>OverloadShield — Test Alert</h2>
          <p>This is a test email. If you received this, email alerts are working correctly.</p>
        </body></html>""", 'html'))

        s.sendmail(sender, receiver, msg.as_string())
        print(f"[OK] Test email sent to {receiver}")
except smtplib.SMTPAuthenticationError:
    print("[FAIL] Authentication failed.")
    print("    Make sure you are using a Gmail APP PASSWORD, not your login password.")
    print("    Get one at: https://myaccount.google.com/apppasswords")
except smtplib.SMTPConnectError:
    print("[FAIL] Could not connect to Gmail. Check your internet connection.")
except Exception as e:
    print(f"[FAIL] {e}")
