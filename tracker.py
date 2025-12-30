import imaplib
import email
from email.header import decode_header
import re
import csv
import getpass
from datetime import datetime

EMAIL_USER = input("Enter your email: ")
# This has to be a App password for Gmail
EMAIL_PASS = getpass.getpass("Enter your App Password: ")
IMAP_SERVER = "imap.gmail.com"

# Regex patterns to find company names in subjects
SUBJECT_PATTERNS = [
    r"Application received at (.*)",
    r"Thank you for applying to (.*)",
    r"Your application to (.*)",
    r"Application confirmation for (.*)",
    r"Update on your application to (.*)"
]

def clean_company_name(name):
    """
    This cleans up extra parts of the company name for easier readibility
    """
    if not name: return "Unknown"
    
    name = re.sub(r",?\s*(Inc\.?|Corp\.?|LLC|Ltd\.?|Group|Technologies).*", "", name, flags=re.IGNORECASE)
    
    ## For my applications this is pretty generic so I don't need to know what positon I applied for
    name = name.replace("Software Engineer", "").replace("Intern", "")
    
    return name.strip()

def parse_date(date_str):
    """
    Parses email date string into a clean YYYY-MM-DD format.
    """
    try:
        parsed = email.utils.parsedate_to_datetime(date_str)
        return parsed.strftime('%Y-%m-%d')
    except:
        return date_str

def scan_inbox():
    print("\n🚀 Connecting to Inbox...")
    
    try:
        # Connect to the server
        # IMAP specifically optimizes the program so the work is put on the google servers
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select("inbox")
        
        # Search for emails with specific keywords in the subject
        print("🔍 Scanning for application confirmations...")
        status, messages = mail.search(None, '(OR SUBJECT "Application" SUBJECT "Applying")')
        
        email_ids = messages[0].split()
        print(f"found {len(email_ids)} potential emails. Analyzing...")
        
        applications = []
        
        # Iterate backwards (newest first)
        for num in reversed(email_ids):
            _, msg_data = mail.fetch(num, "(RFC822)")
            
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Decode Subject
                    subject, encoding = decode_header(msg["Subject"])[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(encoding if encoding else "utf-8")
                    
                    # Check regex patterns
                    for pattern in SUBJECT_PATTERNS:
                        match = re.search(pattern, subject, re.IGNORECASE)
                        if match:
                            raw_company = match.group(1)
                            company = clean_company_name(raw_company)
                            date_applied = parse_date(msg["Date"])
                            
                            print(f"✅ Found: {company} ({date_applied})")
                            
                            applications.append({
                                "Company": company,
                                "Date": date_applied,
                                "Status": "Applied",
                                "Subject": subject
                            })
                            break # Stop checking other patterns for this email
        
        mail.close()
        mail.logout()
        return applications

    except Exception as e:
        print(f"❌ Error: {e}")
        return []

## Creates spreadsheet for job applications
def save_to_csv(data):
    if not data:
        print("No applications found.")
        return

    filename = "job_applications.csv"
    keys = ["Company", "Date", "Status", "Subject"]
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)
        
    print(f"\n Success! Saved {len(data)} applications to {filename}")

if __name__ == "__main__":
    apps = scan_inbox()
    save_to_csv(apps)
