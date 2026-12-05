import glob
import logging
import os
import tempfile
import threading

import httpx
import yt_dlp
from faster_whisper import WhisperModel

from config import settings

log = logging.getLogger(__name__)

_model = None
_transcribe_slot = threading.Semaphore(1)   # only one transcription at a time


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        log.info('Loading faster-whisper model: %s', settings.whisper_model)
        _model = WhisperModel(settings.whisper_model, device='cpu', compute_type='int8')
    return _model


def download_audio_with_ytdlp(page_url: str, out_dir: str) -> str:
    opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(out_dir, 'audio.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
        'noplaylist': True,
        'postprocessors': [
            {
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '64',
            }
        ],
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([page_url])
    files = glob.glob(os.path.join(out_dir, 'audio.*'))
    if not files:
        raise RuntimeError('yt-dlp finished but produced no audio file')
    return files[0]


def download_direct(media_url: str, out_dir: str) -> str:
    path = os.path.join(out_dir, 'media.mp4')
    with httpx.stream('GET', media_url, follow_redirects=True, timeout=120) as response:
        response.raise_for_status()
        with open(path, 'wb') as f:
            for chunk in response.iter_bytes():
                f.write(chunk)
    return path


def transcribe_url(page_url: str, direct_media_url: str = '') -> list[dict]:
    # Other ingestion jobs wait here until the running transcription finishes.
    with _transcribe_slot:
        with tempfile.TemporaryDirectory() as tmp:
            media_path = None

            if direct_media_url:
                try:
                    media_path = download_direct(direct_media_url, tmp)
                    log.info('Downloaded media directly')
                except Exception as e:
                    log.warning('Direct media download failed (%s); falling back to yt-dlp', e)

            if media_path is None:
                media_path = download_audio_with_ytdlp(page_url, tmp)
                log.info('Downloaded audio with yt-dlp')

            segments, info = get_model().transcribe(media_path, beam_size=1, vad_filter=True)
            log.info('Detected language %s (p=%.2f)', info.language, info.language_probability)

            result = []
            for seg in segments:
                text = seg.text.strip()
                if text:
                    result.append({'start': float(seg.start), 'text': text})
            return result