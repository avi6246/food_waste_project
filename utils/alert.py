
import os, smtplib
from email.mime.text import MIMEText
from twilio.rest import Client

def send_email(to_email, subject, body):
    user=os.getenv('SMTP_EMAIL'); pwd=os.getenv('SMTP_PASS')
    if not user or not pwd: return False,'SMTP creds not set'
    msg=MIMEText(body); msg['Subject']=subject; msg['From']=user; msg['To']=to_email
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com',465) as s:
            s.login(user,pwd); s.sendmail(user,[to_email],msg.as_string())
        return True,'Email sent'
    except Exception as e: return False,str(e)

def send_sms(to_number, body):
    sid=os.getenv('TWILIO_SID'); token=os.getenv('TWILIO_TOKEN'); from_num=os.getenv('TWILIO_FROM')
    if not sid or not token or not from_num: return False,'Twilio creds not set'
    try:
        cli=Client(sid,token); m=cli.messages.create(body=body, from_=from_num, to=to_number)
        return True,m.sid
    except Exception as e: return False,str(e)
