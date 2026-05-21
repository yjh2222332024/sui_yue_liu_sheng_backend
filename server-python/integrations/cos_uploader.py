# -*- coding: utf-8 -*-
"""
Xiangyinben - Tencent Cloud COS Upload Utility.

Features:
1. Upload local files to Tencent Cloud COS
2. Get presigned URLs (for frontend playback)
3. Batch upload support

Usage:
    uploader = COSUploader()
    url = uploader.upload_file("local/path.jpg", "remote/path.jpg")
    public_url = uploader.get_presigned_url("remote/path.jpg")
"""

import os
import time
import hashlib
import hmac
from datetime import datetime
from dotenv import load_dotenv

# Use official SDK
try:
    from qcloud_cos import CosConfig
    from qcloud_cos import CosS3Client
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False
    print("[COS] cos-python-sdk-v5 not installed, using simplified mode")
    print("  Install: pip install cos-python-sdk-v5")

load_dotenv()


class COSUploader:
    def __init__(self):
        self.secret_id = os.getenv("COS_SECRET_ID")
        self.secret_key = os.getenv("COS_SECRET_KEY")
        self.region = os.getenv("COS_REGION", "ap-guangzhou")
        self.bucket = os.getenv("COS_BUCKET")
        
        # Check configuration
        if not self.bucket or not self.secret_id or not self.secret_key:
            print("[COS] Warning: COS config incomplete, using mock mode")
            self.mock_mode = True
            self.client = None
        elif SDK_AVAILABLE:
            # Initialize client with official SDK
            self.mock_mode = False
            config = CosConfig(
                Region=self.region,
                SecretId=self.secret_id,
                SecretKey=self.secret_key
            )
            self.client = CosS3Client(config)
            print(f"[COS] Client initialized: {self.bucket}.{self.region}")
        else:
            # SDK not available, use simplified mode
            self.mock_mode = False
            self.client = None
            print("[COS] COS SDK not installed, upload functionality limited")

    def upload_file(self, local_path: str, remote_key: str) -> str:
        """Upload file to COS.

        Returns:
            File URL.
        """
        if self.mock_mode:
            print(f"[COS] [MOCK] uploading file: {remote_key}")
            return f"https://mock.cos.com/{remote_key}"

        if not os.path.exists(local_path):
            print(f"[COS] File not found: {local_path}")
            return ""

        try:
            # Use official SDK to upload
            if self.client:
                print(f"[COS] uploading file: {remote_key}")
                
                with open(local_path, 'rb') as f:
                    self.client.put_object(
                        Bucket=self.bucket,
                        Body=f,
                        Key=remote_key,
                        EnableMD5=False
                    )
                
                print(f"[COS] Upload succeeded: {remote_key}")
                return self.get_file_url(remote_key)
            else:
                print(f"[COS] COS SDK not installed, cannot upload")
                return ""

        except Exception as e:
            print(f"[COS] Upload error: {e}")
            return ""

    def upload_from_url(self, file_url: str, remote_key: str) -> str:
        """Download from URL and upload to COS.

        Returns:
            COS file URL.
        """
        import requests
        
        try:
            # Download file
            print(f"[COS] downloading: {file_url[:50]}...")
            response = requests.get(file_url, timeout=30)
            if response.status_code != 200:
                print(f"[COS] Download failed: {file_url}")
                return ""

            # Save to temp file
            temp_path = f"/tmp/{os.path.basename(remote_key)}"
            os.makedirs(os.path.dirname(temp_path), exist_ok=True)

            with open(temp_path, 'wb') as f:
                f.write(response.content)

            # Upload to COS
            cos_url = self.upload_file(temp_path, remote_key)

            # Cleanup temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return cos_url
            
        except Exception as e:
            print(f"[COS] Upload error: {e}")
            return ""

    def get_file_url(self, remote_key: str) -> str:
        """Get public read URL for file."""
        if self.mock_mode:
            return f"https://mock.cos.com/{remote_key}"
        
        # Construct COS file URL
        return f"https://{self.bucket}.cos.{self.region}.myqcloud.com/{remote_key}"

    def get_presigned_url(self, remote_key: str, expire_seconds: int = 3600) -> str:
        """Get presigned URL (for frontend playback).

        Args:
            expire_seconds: URL validity duration in seconds.
        """
        if self.mock_mode:
            return f"https://mock.cos.com/{remote_key}"
        
        if not self.client:
            return self.get_file_url(remote_key)
        
        try:
            # Generate presigned URL using SDK
            url = self.client.get_presigned_download_url(
                Bucket=self.bucket,
                Key=remote_key,
                Method='GET',
                Expire=expire_seconds
            )
            print(f"[COS] Presigned URL generated (expires in {expire_seconds}s)")
            return url
        except Exception as e:
            print(f"[COS] Presigned URL generation failed: {e}")
            return self.get_file_url(remote_key)

    def batch_upload(self, files: list, remote_prefix: str) -> list:
        """Batch upload files.

        Args:
            files: [(local_path, remote_key), ...]

        Returns:
            [url, ...]
        """
        urls = []
        for local_path, remote_key in files:
            url = self.upload_file(local_path, f"{remote_prefix}/{remote_key}")
            urls.append(url)
        return urls


# Global singleton
_cos_uploader = None

def get_cos_uploader() -> COSUploader:
    """Get COS uploader singleton."""
    global _cos_uploader
    if _cos_uploader is None:
        _cos_uploader = COSUploader()
    return _cos_uploader


if __name__ == "__main__":
    # Test
    uploader = COSUploader()
    print(f"\nCOS Uploader status:")
    print(f"  - Mock mode: {uploader.mock_mode}")
    print(f"  - SDK available: {SDK_AVAILABLE}")
    print(f"  - Bucket: {uploader.bucket}")
    print(f"  - Region: {uploader.region}")
