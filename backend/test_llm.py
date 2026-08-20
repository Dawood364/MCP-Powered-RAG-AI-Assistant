from app.services.gmail_service import gmail_service

emails = gmail_service.get_unread_email_details()

for i, email in enumerate(emails, start=1):
    print(f"\nEmail {i}")
    print("From:", email["from"])
    print("Subject:", email["subject"])
    print("Date:", email["date"])
    print("Snippet:", email["snippet"])