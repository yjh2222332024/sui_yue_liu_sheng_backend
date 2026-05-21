# -*- coding: utf-8 -*-
"""VideoSynthesizer - Video synthesizer V2.6."""
import os, subprocess, tempfile, requests, json, random, shutil, re
from typing import List, Dict, Optional
from pathlib import Path


class VideoSynthesizer:
    """Video synthesizer V2.6 - Industrial-grade concat + ambient BGM + precision alignment."""

    def __init__(self, storyboard: List[Dict], audio_url: str, output_path: str, mood: str = "peaceful"):
        self.storyboard = storyboard
        self.audio_url = audio_url
        self.output_path = os.path.abspath(output_path)
        self.mood = (mood or "peaceful").lower()
        self.temp_dir = os.path.abspath(tempfile.mkdtemp())

    @staticmethod
    def _fix_path(path: str) -> str:
        """Convert Windows path to FFmpeg-compatible forward-slash format."""
        if not path: return ""
        return os.path.abspath(path).replace("\\", "/")

    @staticmethod
    def trim_audio_silence(input_path: str, output_path: str) -> float:
        """Audio-video sync core: physically trim leading silence and return accurate duration."""
        try:
            cmd = [
                'ffmpeg', '-y', '-i', input_path,
                '-af', 'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0',
                output_path
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            # Probe new duration
            probe_cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', output_path]
            res = subprocess.run(probe_cmd, check=True, capture_output=True, text=True)
            return float(res.stdout.strip())
        except Exception:
            if input_path != output_path: shutil.copy(input_path, output_path)
            return 0.0

    def _get_random_bgm(self) -> str:
        """Get random BGM absolute path based on mood."""
        current_file_path = os.path.abspath(__file__)
        root_dir = os.path.dirname(os.path.dirname(current_file_path))
        bgm_base_dir = os.path.join(root_dir, "asset", "bgm")

        mood_dir = os.path.join(bgm_base_dir, self.mood)
        print(f"   [BGM] Searching mood directory: {mood_dir}")

        chosen = None
        if os.path.exists(mood_dir) and os.path.isdir(mood_dir):
            files = [f for f in os.listdir(mood_dir) if f.lower().endswith(('.mp3', '.wav', '.m4a'))]
            if files: chosen = os.path.join(mood_dir, random.choice(files))

        if not chosen:
            peaceful_dir = os.path.join(bgm_base_dir, "peaceful")
            if os.path.exists(peaceful_dir):
                files = [f for f in os.listdir(peaceful_dir) if f.lower().endswith(('.mp3', '.wav'))]
                if files: chosen = os.path.join(peaceful_dir, random.choice(files))

        return self._fix_path(chosen) if chosen else None

    def synthesize(self) -> tuple[str, float]:
        print(f"   [Synthesizer] Starting synthesis, shot count: {len(self.storyboard)}")
        clip_paths = []
        srt_content = []
        current_time = 0.0

        for i, shot in enumerate(self.storyboard):
            duration = float(shot.get("duration", 5.0))
            shot_type = shot.get("type", "image")
            narration = shot.get("narration") or shot.get("content_desc", "")

            local_visual = None
            if shot_type == "video":
                url = shot.get("video_url")
                if url: local_visual = self._download_file(url, f"shot_{i}_raw.mp4")
            else:
                url = shot.get("image_url")
                if url: local_visual = self._download_file(url, f"shot_{i}_raw.jpg")

            if not local_visual:
                print(f"   [Synthesizer] Shot #{i+1} missing asset, skipping")
                continue

            clip_out = os.path.join(self.temp_dir, f"clip_{i}.ts")
            if self._convert_to_standard_ts(local_visual, shot_type, duration, clip_out):
                clip_paths.append(clip_out)
                if narration:
                    end_time = current_time + duration
                    srt_content.append(self._format_srt(len(srt_content) + 1, current_time, end_time, narration))
                current_time += duration

        if not clip_paths: raise Exception("No valid visual clips generated")

        # Core fix 1: Use concat demuxer for video concatenation
        concat_video = self._concat_videos_robust(clip_paths)

        # 2. Prepare subtitles
        srt_path = os.path.join(self.temp_dir, "subtitles.srt")
        with open(srt_path, "w", encoding="utf-8") as f: f.write("\n".join(srt_content))

        # 3. Combine full narration track
        combined_narration = self._combine_narration_audio()

        # Core fix 2: Final alignment merge with BGM
        final_path = self._final_merge(concat_video, combined_narration, srt_path)

        actual_duration = self._get_actual_duration(final_path)
        print(f"   [Synthesizer] Synthesis verified: actual duration {actual_duration:.2f}s")

        if os.path.exists(self.output_path): os.remove(self.output_path)
        shutil.move(final_path, self.output_path)
        self._cleanup()
        return self.output_path, actual_duration

    def _get_actual_duration(self, path: str) -> float:
        try:
            cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', path]
            res = subprocess.run(cmd, capture_output=True, text=True)
            return float(res.stdout.strip())
        except Exception:
            return 0.0

    def _download_file(self, url: str, filename: str) -> str:
        if not url: return None
        if not url.startswith("http"): return url if os.path.exists(url) else None
        path = os.path.join(self.temp_dir, filename)
        try:
            r = requests.get(url, timeout=30)
            with open(path, "wb") as f: f.write(r.content)
            return path
        except Exception:
            return None

    def _convert_to_standard_ts(self, input_path: str, type: str, duration: float, output_path: str) -> bool:
        """Convert shot material to standard TS clip, ensuring precise duration alignment."""
        try:
            vf = "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1"
            cmd = ['ffmpeg', '-y']
            if type == 'image': cmd.extend(['-loop', '1', '-i', input_path])
            else: cmd.extend(['-i', input_path])

            cmd.extend([
                '-t', str(duration), '-r', '25',
                '-vf', vf,
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                '-profile:v', 'main', '-level', '3.1',
                '-an', '-f', 'mpegts', output_path
            ])
            subprocess.run(cmd, check=True, capture_output=True)
            return True
        except Exception:
            return False

    def _concat_videos_robust(self, clip_paths: List[str]) -> str:
        """Concat videos using concat demuxer to eliminate mobile MP4 index corruption risk."""
        list_path = os.path.join(self.temp_dir, "video_list.txt")
        with open(list_path, "w", encoding="utf-8") as f:
            for p in clip_paths:
                f.write(f"file '{os.path.basename(p)}'\n")

        out = os.path.join(self.temp_dir, "combined_temp.mp4")
        # safe 0 allows loading files from same directory; copy mode preserves quality
        cmd = ['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', "video_list.txt", '-c', 'copy', '-bsf:a', 'aac_adtstoasc', out]
        subprocess.run(cmd, check=True, capture_output=True, cwd=self.temp_dir)
        return out

    def _combine_narration_audio(self) -> str:
        """Precise audio concat: each narration padded via apad to match shot duration, preventing drift."""
        audio_clips = []
        for i, shot in enumerate(self.storyboard):
            path = shot.get("audio_path")
            target_dur = float(shot.get('duration', 5.0))
            padded_audio = os.path.join(self.temp_dir, f"padded_audio_{i}.mp3")
            if path and os.path.exists(path):
                # apad padding + -t truncation for absolute intra-shot audio alignment
                cmd = ['ffmpeg', '-y', '-i', path, '-af', f'apad', '-t', str(target_dur), '-ar', '44100', '-ac', '2', padded_audio]
            else:
                cmd = ['ffmpeg', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', str(target_dur), padded_audio]
            subprocess.run(cmd, capture_output=True)
            audio_clips.append(padded_audio)

        list_path = os.path.join(self.temp_dir, "audio_list.txt")
        with open(list_path, "w", encoding="utf-8") as f:
            for p in audio_clips:
                f.write(f"file '{os.path.basename(p)}'\n")

        out = os.path.join(self.temp_dir, "combined_narration.mp3")
        subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', "audio_list.txt", '-c:a', 'libmp3lame', out], check=True, capture_output=True, cwd=self.temp_dir)
        return out

    def _format_srt(self, index: int, start: float, end: float, text: str) -> str:
        def t(s):
            ms = int((s - int(s)) * 1000); s = int(s)
            return f"{s//3600:02}:{(s%3600)//60:02}:{s%60:02},{ms:03}"
        return f"{index}\n{t(start)} --> {t(end)}\n{text}\n"

    def _final_merge(self, video_path: str, narration_path: str, srt_path: str) -> str:
        """Final mix: force-end on first stream (video/narration) to prevent BGM duration parsing errors."""
        out_name = "final_fixed.mp4"
        bgm_path = self._get_random_bgm()

        v_in = os.path.basename(video_path)
        a_in = os.path.basename(narration_path)
        s_in = os.path.basename(srt_path)

        # Chinese subtitle fix: specify Chinese font
        vf = f"subtitles='{s_in}':force_style='FontSize=20,MarginV=30,FontName=Noto Sans CJK SC'"

        inputs = ['-i', v_in, '-i', a_in]
        if bgm_path:
            inputs.extend(['-stream_loop', '-1', '-i', bgm_path])
            # Core mixing: narration at 2.5x clarity, BGM at 0.4x
            filter_complex = "[1:a]volume=2.5[v];[2:a]volume=0.4[bg];[v][bg]amix=inputs=2:duration=first[a]"
        else:
            filter_complex = "[1:a]volume=2.5[a]"

        cmd = [
            'ffmpeg', '-y', *inputs,
            '-filter_complex', filter_complex,
            '-map', '0:v', '-map', '[a]',
            '-vf', vf,
            '-c:v', 'libx264', '-preset', 'fast', '-crf', '23',
            '-c:a', 'aac', '-ac', '2', '-ar', '44100',
            '-movflags', '+faststart',
            '-shortest', # Double safety: end on shortest stream (usually video)
            out_name
        ]

        print(f"   [FFmpeg] Executing final mix and alignment...")
        res = subprocess.run(cmd, capture_output=True, text=True, cwd=self.temp_dir)
        if res.returncode != 0:
            print(f"[FFmpeg] Failed log:\n{res.stderr}")
            raise Exception(f"FFmpeg exit {res.returncode}")

        return os.path.join(self.temp_dir, out_name)

    def _cleanup(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)


def synthesize_video(storyboard: List[Dict], audio_url: str, output_path: str, mood: str = "peaceful") -> tuple[str, float]:
    s = VideoSynthesizer(storyboard, audio_url, output_path, mood)
    return s.synthesize()