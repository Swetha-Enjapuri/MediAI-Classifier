"""
Password Reset Email Utility.
Sends a password reset link to the user. If SMTP credentials are not found in the environment,
it simply prints the email content to the console (for local testing).
"""
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

def send_reset_email(recipient_email: str, token: str) -> tuple:
    """
    Sends a password reset email.
    Returns (success: bool, message: str)
    """
    reset_link = f"http://localhost:5000/?reset_token={token}"
    
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="UTF-8">
      <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f0f4f8; margin: 0; padding: 20px; }}
        .card {{ background: #ffffff; border-radius: 16px; padding: 32px;
                 max-width: 600px; margin: auto; box-shadow: 0 4px 24px rgba(0,0,0,0.10); }}
        h1 {{ color: #6C63FF; text-align: center; }}
        .btn {{ display: inline-block; background: #6C63FF; color: #ffffff;
                text-decoration: none; padding: 12px 24px; border-radius: 8px; font-weight: bold; margin-top: 16px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <h1>MediAI Password Reset</h1>
        <p>Hello,</p>
        <p>We received a request to reset your password. Click the button below to set a new password:</p>
        <div style="text-align: center;">
          <a href="{reset_link}" class="btn">Reset Password</a>
        </div>
        <p style="margin-top: 24px;">If you didn't request this, you can safely ignore this email.</p>
        <p style="font-size: 12px; color: #9CA3AF; text-align: center; margin-top: 32px;">
          This link will expire in 1 hour.
        </p>
      </div>
    </body>
    </html>
    """

    plain = (
        f"MediAI Password Reset\n\n"
        f"We received a request to reset your password. Copy and paste the link below into your browser:\n"
        f"{reset_link}\n\n"
        f"This link will expire in 1 hour.\n"
        f"If you didn't request this, you can safely ignore this email."
    )

    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")

    if not smtp_user or not smtp_pass:
        print("\n" + "="*60)
        print("SIMULATED EMAIL (No SMTP_USER / SMTP_PASS configured)")
        print(f"To: {recipient_email}")
        print("Subject: Password Reset Request")
        print("-" * 60)
        print(plain)
        print("="*60 + "\n")
        return True, "Email link generated and printed to server console (Simulated)."

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "MediAI Password Reset Request"
        msg["From"]    = f"MediAI Accounts <{smtp_user}>"
        msg["To"]      = recipient_email

        msg.attach(MIMEText(plain, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls(context=context)
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, recipient_email, msg.as_string())

        return True, f"Reset email sent to {recipient_email}"
    except Exception as e:
        return False, f"Failed to send email: {str(e)}"
