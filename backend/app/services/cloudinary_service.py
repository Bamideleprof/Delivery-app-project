# import cloudinary
# import cloudinary.uploader
# from app.config import get_settings
# from app.core.exceptions import ExternalServiceError

# settings = get_settings()

# # Configure Cloudinary
# cloudinary.config(
#     cloud_name=settings.CLOUDINARY_CLOUD_NAME,
#     api_key=settings.CLOUDINARY_API_KEY,
#     api_secret=settings.CLOUDINARY_API_SECRET,
#     secure=True
# )

# async def upload_image(file_bytes: bytes, folder: str = "delivery_proofs") -> str:
#     """
#     Uploads an image to Cloudinary and returns the secure URL.
#     """
#     try:
#         response = cloudinary.uploader.upload(
#             file_bytes,
#             folder=folder,
#             resource_type="image"
#         )
#         return response["secure_url"]
#     except Exception as e:
#         raise ExternalServiceError(f"Failed to upload image to Cloudinary: {e}")




import cloudinary
import cloudinary.uploader
import base64
import logging
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Configure Cloudinary
cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True
)

async def upload_image(file_bytes: bytes, folder: str = "delivery_proofs") -> str:
    """
    Uploads an image to Cloudinary and returns the secure URL.
    Falls back to Base64 if Cloudinary is not configured or fails.
    """
    # If Cloudinary keys are missing, use Base64 fallback
    if not settings.CLOUDINARY_CLOUD_NAME or not settings.CLOUDINARY_API_KEY:
        logger.warning("Cloudinary not configured. Falling back to Base64.")
        return f"data:image/jpeg;base64,{base64.b64encode(file_bytes).decode('utf-8')}"

    try:
        response = cloudinary.uploader.upload(
            file_bytes,
            folder=folder,
            resource_type="image"
        )
        logger.info(f"Image uploaded to Cloudinary: {response['secure_url']}")
        return response["secure_url"]
    except Exception as e:
        logger.error(f"Cloudinary upload failed: {e}. Falling back to Base64.")
        # If Cloudinary fails (network issue, etc), still save the image as Base64
        return f"data:image/jpeg;base64,{base64.b64encode(file_bytes).decode('utf-8')}"