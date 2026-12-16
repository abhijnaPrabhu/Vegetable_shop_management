import os
import smtplib
import ssl
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

def send_email(receiver_email,subject,body):

  smtp_host=os.getenv('SMTP_HOST')
  smtp_port=int(os.getenv('SMTP_PORT','587'))
  sender_email=os.getenv('SMTP_EMAIL')
  sender_password=os.getenv('SMTP_PASSWORD')

  if not all([smtp_host,sender_email,sender_password]):
    raise ValueError('SMTP credentials are missing')

  message=EmailMessage()

  message['From']=sender_email
  message['To']=receiver_email
  message['Subject']=subject

  message.set_content(body)

  context=ssl.create_default_context()

  with smtplib.SMTP(
    smtp_host,smtp_port,timeout=20
  ) as server:
    server.starttls(context=context)
    server.login(sender_email,sender_password)
    server.send_message(message)


