"""
Emergency Email Alert System.
Sends a formatted HTML alert email to the registered emergency contact
when a patient is classified as HIGH RISK.
"""
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime


SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def _build_html(patient_name: str, risk_level: str, confidence: float,
                top_factors: list, recommendations: dict,
                timestamp: str) -> str:
    factors_html = "".join(
        f"<li><strong>{f['feature']}</strong> - {f['direction']} "
        f"{f['impact']}% contribution</li>"
        for f in top_factors[:3]
    )
    diet_html = "".join(f"<li>{r}</li>" for r in recommendations.get("diet", [])[:3])
    doctor_html = "".join(f"<li>{r}</li>" for r in recommendations.get("doctor", [])[:3])

    risk_color = {"High": "#FF4C4C", "Medium": "#FFB347", "Low": "#43D9AD"}.get(risk_level, "#ccc")

    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f0f4f8; margin: 0; padding: 20px; }}
    .card {{ background: #ffffff; border-radius: 16px; padding: 32px;
             max-width: 600px; margin: auto; box-shadow: 0 4px 24px rgba(0,0,0,0.10); }}
    .header {{ background: linear-gradient(135deg, #6C63FF, #3ECFCF);
               border-radius: 12px; padding: 24px; text-align: center; color: white; margin-bottom: 24px; }}
    .header h1 {{ margin: 0; font-size: 22px; }}
    .badge {{ display: inline-block; background: {risk_color}; color: white;
              padding: 6px 18px; border-radius: 20px; font-size: 15px;
              font-weight: bold; margin-top: 8px; }}
    h3 {{ color: #6C63FF; border-bottom: 2px solid #e8ecf0; padding-bottom: 6px; }}
    ul {{ padding-left: 18px; color: #374151; line-height: 1.8; }}
    .footer {{ text-align: center; font-size: 12px; color: #9CA3AF; margin-top: 24px; }}
    .alert-box {{ background: #FFF3F3; border-left: 4px solid {risk_color};
                  padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>Medical Alert - AI Diagnosis System</h1>
      <p style="margin:4px 0 0">Automated notification from your health monitoring platform</p>
    </div>

    <div class="alert-box">
      <strong>This is an automated health alert for a registered patient.</strong><br>
      Patient <strong>{patient_name}</strong> has been flagged as
      <span style="color:{risk_color}; font-weight:bold;">{risk_level} Risk</span>
      for diabetes with <strong>{confidence:.1f}% confidence</strong>.
    </div>

    <p><strong>Alert generated:</strong> {timestamp}</p>
    <p><strong>Risk Level:</strong> <span class="badge">{risk_level} Risk - {confidence:.1f}%</span></p>

    <h3>Top Contributing Factors (Explainable AI)</h3>
    <ul>{factors_html}</ul>

    <h3>Immediate Dietary Guidance</h3>
    <ul>{diet_html}</ul>

    <h3>Recommended Medical Actions</h3>
    <ul>{doctor_html}</ul>

    <div class="alert-box" style="background:#FFF8F0; border-color:#FFB347;">
      <strong>Action Required:</strong> Please contact {patient_name} immediately
      and encourage them to seek medical consultation as soon as possible.
    </div>

    <div class="footer">
      This message was automatically sent by the AI-Powered Medical Diagnosis System.<br>
      This is not a substitute for professional medical advice.
    </div>
  </div>
</body>
</html>
"""


def send_alert_email(
    sender_email: str,
    sender_password: str,
    recipient_email: str,
    recipient_name: str,
    patient_name: str,
    risk_level: str,
    confidence: float,
    top_factors: list,
    recommendations: dict,
) -> tuple:
    """
    Send an HTML emergency alert email.
    Returns (success: bool, message: str)
    """
    try:
        timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        html_body = _build_html(
            patient_name, risk_level, confidence,
            top_factors, recommendations, timestamp
        )

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"URGENT: {patient_name} - {risk_level} Diabetes Risk Alert"
        msg["From"]    = f"AI Medical System <{sender_email}>"
        msg["To"]      = recipient_email

        plain = (
            f"MEDICAL ALERT\n\n"
            f"Patient {patient_name} has been flagged as {risk_level} Risk "
            f"({confidence:.1f}% confidence) for diabetes.\n\n"
            f"Please contact them immediately and advise medical consultation.\n\n"
            f"This is an automated message from the AI Diagnosis System."
        )
        msg.attach(MIMEText(plain, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls(context=context)
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, recipient_email, msg.as_string())

        return True, f"Alert sent successfully to {recipient_name} ({recipient_email})"

    except smtplib.SMTPAuthenticationError:
        return False, "Authentication failed. Use an App Password (not your Gmail login password)."
    except smtplib.SMTPException as e:
        return False, f"SMTP error: {str(e)}"
    except Exception as e:
        return False, f"Failed to send email: {str(e)}"
