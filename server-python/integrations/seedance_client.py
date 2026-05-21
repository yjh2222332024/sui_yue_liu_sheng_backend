import os
import time
import requests
import json
from dotenv import load_dotenv

load_dotenv()

class SeedanceClient:
    def __init__(self):
        self.api_key = os.getenv("ARK_API_KEY")
        self.endpoint_id = os.getenv("ARK_ENDPOINT_ID")  # e.g. ep-20260218103849-jz58m
        self.base_url = "https://ark.cn-beijing.volces.com/api/v3"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def submit_video_task(self, prompt, ref_image_url=None):
        """Submit video generation task (fully compatible with latest RESTful spec)."""
        url = f"{self.base_url}/contents/generations/tasks"
        
        # 1. Build content array
        # Seedance 1.0 Fast recommends keeping prompts concise
        prompt_with_params = f"{prompt} --watermark true"
        
        content = [
            {
                "type": "text",
                "text": prompt_with_params
            }
        ]
        
        # 2. If reference image provided, add image_url object
        if ref_image_url:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": ref_image_url
                }
            })

        payload = {
            "model": self.endpoint_id,
            "content": content
        }

        try:
            print(f"[Seedance] Submitting task. Endpoint: {self.endpoint_id}")
            print(f"[Seedance] Request Payload: {json.dumps(payload, ensure_ascii=False)}")
            
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            res_data = response.json()
            
            if response.status_code == 200 and "id" in res_data:
                return res_data["id"]
            else:
                print(f"[Seedance] Task submission failed!")
                print(f"  - HTTP Status: {response.status_code}")
                print(f"  - Response Body: {json.dumps(res_data, ensure_ascii=False)}")
                return None
        except Exception as e:
            print(f"[Seedance] API request exception: {str(e)}")
            return None

    def query_task_status(self, task_id):
        """Query task status and extract video and first-frame image."""
        url = f"{self.base_url}/contents/generations/tasks/{task_id}"
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            res_data = response.json()
            
            if response.status_code != 200:
                print(f"[Seedance] Status query failed (HTTP {response.status_code}): {json.dumps(res_data)}")
                return "error", None, None

            status = res_data.get("status")
            if status == "failed":
                print(f"[Seedance] Task failed. Details: {json.dumps(res_data.get('failure_reason', 'unknown'), ensure_ascii=False)}")
            
            video_url = None
            image_url = None
            
            if status == "succeeded":
                print(f"[Seedance] Task succeeded! Extracting links...")
                
                # 1. Try extracting from content field
                content = res_data.get("content")
                if isinstance(content, list):
                    # Seedance 2.0/3.0 standard (list format)
                    for item in content:
                        if item.get("type") == "video":
                            video_obj = item.get("video", {})
                            video_url = video_obj.get("url") or video_obj.get("video_url")
                        elif item.get("type") == "image":
                            image_obj = item.get("image", {})
                            image_url = image_obj.get("url") or image_obj.get("image_url")
                elif isinstance(content, dict):
                    # Seedance 1.0 Pro Fast standard (dict format)
                    video_url = content.get("video_url") or content.get("url")
                    # Prefer API-returned cover image; generate frame capture URL if absent
                    image_url = content.get("image_url") or content.get("cover_url")
                    if not image_url and video_url:
                        image_url = video_url + "?vframe/jpg/offset/0"
                        print(f"[Seedance] Generated fallback cover image URL: {image_url}")

                # 2. Try extracting from output field (some 1.0 models)
                output = res_data.get("output", {})
                if not video_url and output:
                    video_url = output.get("video_url") or output.get("url")
                if not image_url and output:
                    image_url = output.get("image_url") or output.get("cover_url")

                # 3. Fallback: extract from root level
                if not video_url:
                    video_url = res_data.get("video_url")
                if not image_url:
                    image_url = res_data.get("image_url")

                # Print extraction result; if still None, dump full res_data for debugging
                if not video_url:
                    print(f"[Seedance] Warning: status=succeeded but no video URL found. Raw data: {json.dumps(res_data, ensure_ascii=False)}")
                else:
                    print(f"[Seedance] Extracted: {video_url}")
                    # Auto-generate cover image URL from video if absent (Volc/Tencent Cloud)
                    if not image_url:
                        image_url = video_url + "?vframe/jpg/offset/0"
                        print(f"[Seedance] Generated cover image URL: {image_url}")
            
            return status, video_url, image_url
        except Exception as e:
            print(f"[Seedance] Query exception: {e}")
            return "error", None, None

    def generate_video_sync(self, prompt, ref_image_url=None, max_wait=120):
        """Generate video synchronously.

        Returns:
            (video_url, image_url) tuple.
        """
        task_id = self.submit_video_task(prompt, ref_image_url)
        if not task_id:
            return None, None

        print(f"[Seedance] Task submitted, ID: {task_id}, polling...")
        start_time = time.time()
        while time.time() - start_time < max_wait:
            status, video_url, image_url = self.query_task_status(task_id)
            print(f"[Seedance] Current status: {status}")
            
            if status == "succeeded":
                return video_url, image_url
            if status == "failed" or status == "error":
                return None, None
            
            time.sleep(5)
        
        return None, None
