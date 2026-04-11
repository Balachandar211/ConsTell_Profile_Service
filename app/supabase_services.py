import aioboto3
import os
from datetime import datetime
import re
from flask import jsonify
import mimetypes
from botocore.config import Config

access_key = os.getenv("CONSTELL_SUPABASE_ACCESS_KEY_ID")
secret_key = os.getenv("CONSTELL_SUPABASE_SECRET_ACCESS_KEY")
endpoint_url = "https://cwzttztvpqprqimykvcr.storage.supabase.co/storage/v1/s3"
bucket_name = "ConsTellMedia"

session = aioboto3.Session()

client_args = {
    "service_name": "s3",
    "aws_access_key_id": access_key,
    "aws_secret_access_key": secret_key,
    "endpoint_url": endpoint_url,
    "region_name": "ap-south-1",
    "config":Config(signature_version="s3v4")
}

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp"
}

async def upload_file_to_supabase(file_obj):
    try:
        mime_type = getattr(file_obj, "mimetype", None)
        if not mime_type:
            mime_type, _ = mimetypes.guess_type(file_obj.name)

        if mime_type not in ALLOWED_MIME_TYPES:
            return jsonify({
                "success": False,
                "error": f"Unsupported file type: {mime_type}. Allowed types are jpg, png, gif, webp."
            }), 400
        
        original_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '', file_obj.filename)
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"{timestamp}_{original_name}"

        object_key = f"ProfilePicture/{filename}"

        async with session.client(**client_args) as s3_client:
            file_obj.seek(0)
            await s3_client.put_object(
                Bucket=bucket_name,
                Key=object_key,
                Body=file_obj.read(),
                ContentType=mime_type
            )

        return f"{endpoint_url}/{bucket_name}/{object_key}", None

    except Exception as e:
        return jsonify({
            "success": False,
            "error": "Upload to S3 bucket failed",
            "details": str(e)
        }), 500

async def delete_from_supabase(object_key):
    try:
        async with session.client(**client_args) as s3_client:
            
            await s3_client.delete_object(
                Bucket=bucket_name, 
                Key=object_key
            )
            
        return None, None
        
    except Exception as e:
        return jsonify({
            "success": False, 
            "error": "Delete from S3 bucket failed",
            "details": str(e)
        }), 500
    

async def get_signed_url(object_key, expires_in=3600):
    try:
        async with session.client(**client_args) as s3_client:
            
            url = await s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={
                    "Bucket": bucket_name,
                    "Key": object_key
                },
                ExpiresIn=expires_in
            )
            return url, True

    except Exception as e:
        return str(e), False