import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional
import aiosmtplib
from dotenv import load_dotenv

load_dotenv()

class EmailService:
    def __init__(self):
        self.host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        self.port = int(os.getenv('SMTP_PORT', 587))
        self.user = os.getenv('SMTP_USER', '')
        self.password = os.getenv('SMTP_PASSWORD', '')
        self.from_email = os.getenv('SMTP_FROM_EMAIL', self.user)
        
    async def send_email(self, to_email: str, subject: str, html_content: str):
        """Send an email using SMTP"""
        message = MIMEMultipart('alternative')
        message['From'] = self.from_email
        message['To'] = to_email
        message['Subject'] = subject
        
        # Attach HTML content
        message.attach(MIMEText(html_content, 'html'))
        
        try:
            await aiosmtplib.send(
                message,
                hostname=self.host,
                port=self.port,
                username=self.user,
                password=self.password,
                use_tls=False,
                start_tls=True
            )
            return True, "Email sent successfully"
        except Exception as e:
            return False, str(e)
    
    async def send_welcome_email(self, to_email: str, username: str):
        """Send welcome email to new users"""
        subject = "Welcome to Dream Homes Kenya! 🏠"
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #2563eb; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 30px; background: #f9f9f9; }}
                .button {{ display: inline-block; padding: 12px 30px; background: #2563eb; color: white; 
                          text-decoration: none; border-radius: 5px; margin: 20px 0; }}
                .footer {{ text-align: center; padding: 20px; color: #666; font-size: 0.9em; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Welcome to Dream Homes Kenya! 🏠</h1>
                </div>
                <div class="content">
                    <h2>Hello {username}!</h2>
                    <p>Thank you for joining Dream Homes Kenya. We're excited to help you find your dream home!</p>
                    
                    <h3>What you can do now:</h3>
                    <ul>
                        <li>🔍 Browse our latest properties</li>
                        <li>❤️ Save your favorite homes</li>
                        <li>📱 Inquire directly via WhatsApp</li>
                        <li>📊 Track your inquiries</li>
                    </ul>
                    
                    <center>
                        <a href="{os.getenv('SITE_URL', 'http://localhost:8000')}/properties" class="button">
                            Browse Properties
                        </a>
                    </center>
                </div>
                <div class="footer">
                    <p>© 2026 Dream Homes Kenya. All rights reserved.</p>
                    <p>Nairobi, Kenya | <a href="tel:+254740251344">+254 740 251 344</a></p>
                </div>
            </div>
        </body>
        </html>
        """
        return await self.send_email(to_email, subject, html)
    
    async def send_password_reset(self, to_email: str, reset_token: str, username: str):
        """Send password reset email"""
        reset_link = f"{os.getenv('SITE_URL', 'http://localhost:8000')}/reset-password/{reset_token}"
        
        subject = "Password Reset Request - Dream Homes Kenya"
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #2563eb; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 30px; background: #f9f9f9; }}
                .button {{ display: inline-block; padding: 12px 30px; background: #2563eb; color: white; 
                          text-decoration: none; border-radius: 5px; margin: 20px 0; }}
                .warning {{ color: #dc2626; font-size: 0.9em; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Password Reset Request</h1>
                </div>
                <div class="content">
                    <p>Hello {username},</p>
                    <p>We received a request to reset your password. Click the button below to create a new password:</p>
                    
                    <center>
                        <a href="{reset_link}" class="button">Reset Password</a>
                    </center>
                    
                    <p>This link will expire in 1 hour.</p>
                    
                    <p class="warning">If you didn't request this, please ignore this email or contact support.</p>
                    
                    <hr>
                    
                    <p>Or copy this link to your browser:</p>
                    <p style="word-break: break-all;">{reset_link}</p>
                </div>
            </div>
        </body>
        </html>
        """
        return await self.send_email(to_email, subject, html)
    
    async def send_inquiry_confirmation(self, to_email: str, property_title: str):
        """Send confirmation when user inquires about a property"""
        subject = "Property Inquiry Received - Dream Homes Kenya"
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #10b981; color: white; padding: 20px; text-align: center; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Inquiry Received ✅</h1>
                </div>
                <div class="content">
                    <h2>Thank you for your interest!</h2>
                    <p>We've received your inquiry about:</p>
                    <p style="font-size: 1.2em; color: #2563eb;"><strong>{property_title}</strong></p>
                    
                    <p>Our team will get back to you within 24 hours.</p>
                    
                    <p>In the meantime, you can:</p>
                    <ul>
                        <li>📞 Call us directly: +254 740 251 344</li>
                        <li>📱 WhatsApp us for quick response</li>
                        <li>🔍 Browse more properties</li>
                    </ul>
                </div>
            </div>
        </body>
        </html>
        """
        return await self.send_email(to_email, subject, html)

# Create instance
email_service = EmailService()
