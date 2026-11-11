# backend/app/services/notification_service.py
import resend
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()
resend.api_key = settings.RESEND_API_KEY


async def send_email_otp(email: str, otp: str) -> None:
    if not email:
        logger.warning("No email provided for OTP")
        return
        
    # 🚀 DEV MODE: Print to terminal for fast testing
    logger.info(f"\n🔑 [DEV MODE] Password reset OTP for {email} is: {otp}\n")
        
    try:
        # ✅ REMOVED the 'await' here. Resend SDK is synchronous.
        resend.Emails.send({
            "from": "DeliveryApp <onboarding@resend.dev>", 
            "to": [email],
            "subject": "Your Password Reset Code",
            "html": f"<p>Your password reset code is: <strong>{otp}</strong></p><p>This code expires in 10 minutes.</p>"
        })
        logger.info(f"✅ Email sent to {email}")
    except Exception as e:
        logger.error(f"❌ Failed to send email via Resend: {e}")


        




# import resend
# from app.config import get_settings
# import logging

# logger = logging.getLogger(__name__)
# settings = get_settings()
# resend.api_key = settings.RESEND_API_KEY

# async def send_email_otp(email: str, otp: str) -> None:
#     """Sends an OTP via Resend, but prints to console for fast dev testing."""
    
#     # 🚀 THIS IS THE MAGIC LINE FOR DEVELOPMENT
#     logger.info(f"\n🔑 [DEV MODE] Password reset OTP for {email} is: {otp}\n")

#     try:
#         await resend.Emails.send({
#             "from": "DeliveryApp <onboarding@resend.dev>", 
#             "to": [email],
#             "subject": "Your Password Reset Code",
#             "html": f"<p>Your password reset code is: <strong>{otp}</strong></p><p>This code expires in 10 minutes.</p>"
#         })
#         logger.info(f"✅ Email sent to {email}")
#     except Exception as e:
#         logger.error(f"❌ Failed to send email: {e}")









# import resend
# import httpx
# from app.config import get_settings

# settings = get_settings()
# resend.api_key = settings.RESEND_API_KEY

# async def send_email_otp(email: str, otp: str) -> None:
#     """Sends a one-time password to an email address via Resend."""
#     try:
#         await resend.Emails.send({
#             "from": "DeliveryApp <onboarding@resend.dev>", 
#             "to": [email],
#             "subject": "Your Password Reset Code",
#             "html": f"<p>Your password reset code is: <strong>{otp}</strong></p><p>This code expires in 10 minutes.</p>"
#         })
#         print(f"✅ Email sent to {email}")
#     except Exception as e:
#         print(f"❌ Failed to send email: {e}")

# async def send_sms_otp(phone: str, otp: str) -> None:
#     """Sends a one-time password to a phone number via Arkesel."""
#     # Arkesel requires the phone number in international format without the '+' (e.g., 2348137694126)
#     normalized_phone = phone
#     if normalized_phone.startswith("0"):
#         normalized_phone = "234" + normalized_phone[1:]

#     try:
#         async with httpx.AsyncClient() as client:
#             response = await client.post(
#                 "https://sms.arkesel.com/api/v2/sms/send",
#                 headers={"api-key": settings.ARKESEL_API_KEY},
#                 json={
#                     "sender": settings.ARKESEL_SENDER_ID,
#                     "message": f"Your password reset code is: {otp}. It expires in 10 minutes.",
#                     "recipients": [normalized_phone],
#                     "sandbox": True, # 👈 ADD THIS LINE, delete it when you want's to use real otp
#                 },
#             )
#             response.raise_for_status()
#             print(f"✅ sandbox SMS sent to {normalized_phone}")
#     except Exception as e:
#         print(f"❌ Failed to send SMS: {e}")