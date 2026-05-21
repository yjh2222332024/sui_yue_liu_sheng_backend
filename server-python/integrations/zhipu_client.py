import os
import time
from zhipuai import ZhipuAI
from dotenv import load_dotenv

load_dotenv()

class ZhipuVideoClient:
    def __init__(self):
        # Strict env var check
        self.api_key = os.getenv("ZHIPU_API_KEY") or os.getenv("ZHIPU_AI_API_KEY")
        if not self.api_key:
            raise ValueError("Error: ZHIPU_API_KEY env var not set")
        self.client = ZhipuAI(api_key=self.api_key)

    def generate_video_sync(self, prompt, image_url=None, timeout=300):
        """Generate video synchronously (with forced timeout).

        CogVideoX-3 paid model - higher quality, first/last frame generation.
        """
        try:
            # 1. Submit task
            params = {
                "model": "cogvideox-3",
                "prompt": prompt,
                "size": "1280x720"
            }
            if image_url:
                params["image_url"] = image_url

            response = self.client.videos.generations(**params)
            task_id = response.id
            print(f"[ZhipuAI] Task submitted ID: {task_id}, timeout {timeout}s")

            # 2. Poll for result
            start_time = time.time()
            while time.time() - start_time < timeout:
                try:
                    result = self.client.videos.retrieve_videos_result(id=task_id)
                    status = result.task_status
                except Exception as poll_err:
                    print(f"[ZhipuAI] Poll error: {poll_err}")
                    time.sleep(5)
                    continue

                if status == "SUCCESS":
                    video_obj = result.video_result[0]
                    video_url = video_obj.url
                    cover_image = getattr(video_obj, 'cover_image_url', None)
                    print(f"[ZhipuAI] Generation succeeded: {video_url[:50]}...")
                    return video_url, cover_image
                
                elif status == "FAIL":
                    print(f"[ZhipuAI] Task explicitly failed")
                    return None, None
                
                else:
                    elapsed = int(time.time() - start_time)
                    print(f"[ZhipuAI] Generating (elapsed {elapsed}s / remaining {timeout - elapsed}s)...")
                    # Wait longer early, shorter later
                    time.sleep(10 if elapsed < 100 else 5)
            
            print(f"[ZhipuAI] Exceeded {timeout}s threshold, force aborting and marking as failed")
            return None, None

        except Exception as e:
            print(f"[ZhipuAI] Call chain error: {e}")
            return None, None