import smtplib
from email.message import EmailMessage
import mail_config

def send_email(to_addr, subject, body):
    # returns (True, "") if sent, (False, reason) if not

    # no sender account filled in yet
    if not mail_config.SENDER_EMAIL or not mail_config.SENDER_PASSWORD:
        return False, "email is not set up yet (fill in backend/mail_config.py)"

    # build the message
    msg = EmailMessage()
    msg["From"] = mail_config.SENDER_EMAIL
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    # connect, log in and send
    try:
        with smtplib.SMTP(mail_config.SMTP_HOST, mail_config.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(mail_config.SENDER_EMAIL, mail_config.SENDER_PASSWORD)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        return False, str(e)

    return True, ""
