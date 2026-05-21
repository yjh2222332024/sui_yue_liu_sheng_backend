# -*- coding: utf-8 -*-
"""
Xiangyinben - Volcengine TTS Client.

Volcengine TTS API docs: https://www.volcengine.com/docs/6561/1257584

Auth: Bearer Token (simple auth, no complex signing)
- Authorization: Bearer;${access_token}
- Note: semicolon (;) not space
"""

import os
import json
import base64
import requests
import uuid
from typing import Tuple, Optional
from dotenv import load_dotenv

load_dotenv()

class VolcTTSClient:
    def __init__(self):
        self.app_id = os.getenv("VOLC_APP_ID")
        self.access_token = os.getenv("VOLC_ACCESS_TOKEN")
        self.api_url = "https://openspeech.bytedance.com/api/v1/tts"

        # Voice type mapping (dialects)
        # Volcengine voice library: https://www.volcengine.com/docs/6561/97439
        self.voice_map = {
            "mandarin": "zh_female_tianmeitaozi_mars_bigtts",
            "cantonese": "zh_female_yueyunv_mars_bigtts",
            "sichuan": "zh_female_daimengchuanmei_moon_bigtts",
            "northeast": "zh_female_mengyatou_mars_bigtts",
        }

    def generate(self, text: str, dialect: str = "mandarin", output_file: str = "temp.mp3") -> Tuple[bool, float]:
        """Generate TTS audio file synchronously and return duration.

        Volcengine TTS API docs: https://www.volcengine.com/docs/6561/1257584
        """
        voice_type = self.voice_map.get(dialect, self.voice_map["mandarin"])

        # Check configuration
        if not self.app_id or not self.access_token:
            print(f"   [TTS] Volcengine TTS config missing: VOLC_APP_ID or VOLC_ACCESS_TOKEN not set")
            return False, 0.0

        # Correct Authorization header format: Bearer;${token} (semicolon, not space)
        header = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer;{self.access_token}"
        }

        request_json = {
            "app": {
                "appid": self.app_id,
                "token": self.access_token,
                "cluster": "volcano_tts"
            },
            "user": {
                "uid": str(uuid.uuid4())
            },
            "audio": {
                "voice_type": voice_type,
                "encoding": "mp3",
                "speed_ratio": 0.9,
                "volume_ratio": 1.0,
                "pitch_ratio": 1.0,
                "rate": 24000  # 24kHz sample rate
            },
            "request": {
                "reqid": str(uuid.uuid4()),
                "text": text,
                "text_type": "plain",
                "operation": "query",
                "with_frontend": 1
            }
        }

        try:
            print(f"   [TTS] Requesting Volcengine TTS: '{text[:20]}...' (dialect: {dialect}, voice: {voice_type})")
            print(f"   [TTS] APP_ID: {self.app_id}, Token: {self.access_token[:10]}...")
            
            response = requests.post(self.api_url, json=request_json, headers=header, timeout=30)
            
            print(f"   [TTS] Response status: {response.status_code}")

            if response.status_code != 200:
                print(f"   [TTS] HTTP error: {response.status_code}")
                print(f"   [TTS] Response: {response.text[:300]}")
                return False, 0.0
            
            resp_data = response.json()
            print(f"   [TTS] Response data: code={resp_data.get('code')}, message={resp_data.get('message', 'N/A')[:50]}")
            
            # Volcengine success code is 3000
            if resp_data.get("code") == 3000:
                if "data" not in resp_data:
                    print(f"   [TTS] No data field in response: {resp_data}")
                    return False, 0.0
                    
                audio_base64 = resp_data.get("data")
                
                if not audio_base64:
                    print(f"   [TTS] data is empty")
                    return False, 0.0
                
                try:
                    audio_data = base64.b64decode(audio_base64)
                except Exception as decode_err:
                    print(f"   [TTS] Base64 decode failed: {decode_err}")
                    return False, 0.0

                with open(output_file, "wb") as f:
                    f.write(audio_data)

                # Estimate duration from file size
                # MP3 128kbps = 16KB/s
                file_size = os.path.getsize(output_file)
                duration = round(file_size / 16000, 2)

                print(f"   [TTS] Generation succeeded: {output_file}, estimated duration: {duration}s")
                return True, duration
            else:
                print(f"   [TTS] Business error: code={resp_data.get('code')}, message={resp_data.get('message')}")
                return False, 0.0

        except requests.Timeout:
            print(f"   [TTS] Request timeout")
            return False, 0.0
        except Exception as e:
            print(f"   [TTS] Request exception: {e}")
            return False, 0.0


# Singleton test
if __name__ == "__main__":
    print("=" * 60)
    print("Volcengine TTS Test")
    print("=" * 60)

    client = VolcTTSClient()

    print(f"\nConfig check:")
    print(f"   VOLC_APP_ID: {client.app_id}")
    print(f"   VOLC_ACCESS_TOKEN: {client.access_token[:10]}...{client.access_token[-5:]}" if client.access_token else "   VOLC_ACCESS_TOKEN: None")

    print("\nRunning test...")
    success, duration = client.generate("老槐树站了百年，我也带着槐香往这儿走。", "mandarin", "test_tts.mp3")

    if success:
        print(f"\nTest passed, duration {duration}s")
        print(f"Audio file: test_tts.mp3")
    else:
        print(f"\nTest failed")
