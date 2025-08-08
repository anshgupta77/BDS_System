# import smtplib
# from email.mime.text import MIMEText
# from email.mime.multipart import MIMEMultipart
# import os

# def send_email(to_email, otp):
#     sender_email = os.getenv("SMTP_USERNAME")
#     sender_password = os.getenv("SMTP_PASSWORD")

#     message = MIMEMultipart("alternative")
#     message["Subject"] = "Your OTP Code"
#     message["From"] = sender_email
#     message["To"] = to_email

#     html = f"""\
#     <html>
#       <body>
#         <p>Your OTP is: <strong>{otp}</strong></p>
#       </body>
#     </html>
#     """

#     message.attach(MIMEText(html, "html"))

#     with smtplib.SMTP("smtp.gmail.com", 587) as server:
#         server.starttls()
#         server.login(sender_email, sender_password)
#         server.sendmail(sender_email, to_email, message.as_string())




import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

def send_email(to_email, otp):
    sender_email = os.getenv("SMTP_USERNAME")
    sender_password = os.getenv("SMTP_PASSWORD")

    # Debugging check
    if not sender_email or not sender_password:
        print("Error: SMTP credentials not found in environment variables.")
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = "Your OTP Code"
    message["From"] = sender_email
    message["To"] = to_email

    html = f"""
    <html>
      <body>
        <p>Your OTP is: <strong>{otp}</strong></p>
      </body>
    </html>
    """
    message.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, to_email, message.as_string())
            print(f"OTP email sent successfully to {to_email}")
    except smtplib.SMTPAuthenticationError as e:
        print(f"SMTP Authentication Error: {e.smtp_code} - {e.smtp_error.decode()}")
    except smtplib.SMTPException as e:
        print(f"SMTP Exception: {str(e)}")
    except Exception as e:
        print(f"General Exception while sending email: {str(e)}")
