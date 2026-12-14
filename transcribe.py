"""Turns voice recordings into text, in two steps:

  1. Whisper (a free speech-to-text model) listens to the audio. It runs right
     here, inside this app, so there's no key to buy and the audio is never
     sent to another company.
  2. Claude (your ANTHROPIC_API_KEY) fixes words Whisper misheard, like
     "love fin" instead of "lev fin". Claude can't listen to audio itself, only
     read text, which is why step 1 is needed.

Two kinds of recordings:
  - a short voice note (you talking after the event)
  - a full recorded conversation (a coffee chat, or a whole firm event)

Long recordings are cut into 10-minute pieces with ffmpeg first, so they
don't use too much memory. The first time you transcribe, Whisper's model
(about 140 MB) is downloaded once.
"""

import glob
import os
import subprocess
import tempfile
import wave
from functools import lru_cache

import imageio_ffmpeg
import numpy as np

import ai

# Words Whisper might otherwise mishear. This is a hint, not a script.
VOCABULARY_HINT = (
    "Conversation at a banking recruiting event at UNC. "
    "Terms: analyst, associate, VP, MD, managing director, M&A, ECM, DCM, "
    "leveraged finance, lev fin, restructuring, coverage group, superday, Kenan-Flagler, Charlotte."
)

PIECE_MINUTES = 10
WHISPER_SIZE = "base.en"  # "small.en" is a bit more accurate but about 3 times slower


@lru_cache(maxsize=1)  # load the model once, then reuse it
def _whisper():
    from faster_whisper import WhisperModel
    return WhisperModel(WHISPER_SIZE, device="cpu", compute_type="int8")


def _transcribe_file(path):
    # Read the sound as a long list of numbers between -1 and 1 (what Whisper wants).
    with wave.open(path) as f:
        sound = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    # vad_filter skips silence, where Whisper sometimes makes words up.
    parts, _ = _whisper().transcribe(sound, initial_prompt=VOCABULARY_HINT, vad_filter=True)
    return " ".join(part.text.strip() for part in parts)


def _tidy(text):
    """Let Claude fix misheard words. If that fails, keep Whisper's text: it's still usable."""
    if not text.strip():
        return ""
    try:
        return ai.clean_transcript(text)
    except Exception as error:
        print(f"Transcribe: Claude couldn't tidy the text, using it as is ({error})")
        return text


class TooLongError(Exception):
    """The recording is longer than allowed (checked before we transcribe)."""


def transcribe(audio_file, max_minutes=None):
    """audio_file is what st.audio_input or st.file_uploader gives us.

    max_minutes: if given, recordings longer than this are refused BEFORE
    it is transcribed (so a too-long recording costs nothing).
    Returns (text, minutes of audio).
    """
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()  # a copy of ffmpeg that comes with the package

    with tempfile.TemporaryDirectory() as folder:
        # 1. Save the upload to a temporary file so ffmpeg can read it.
        extension = os.path.splitext(audio_file.name or "")[1] or ".wav"
        original = os.path.join(folder, "original" + extension)
        with open(original, "wb") as f:
            f.write(audio_file.getvalue())

        # 2. Convert it to what Whisper expects (one channel, 16,000 samples
        #    a second) and cut it into pieces.
        command = [
            ffmpeg, "-i", original, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
            "-f", "segment", "-segment_time", str(PIECE_MINUTES * 60),
            os.path.join(folder, "piece_%03d.wav"),
        ]
        finished = subprocess.run(command, capture_output=True, text=True)
        if finished.returncode != 0:
            raise RuntimeError("Couldn't read that audio file. Try an m4a, mp3 or wav file.")

        pieces = sorted(glob.glob(os.path.join(folder, "piece_*.wav")))
        seconds = _audio_seconds(finished.stderr)
        minutes = round(seconds / 60)
        # 15 seconds of grace, so "about 5 minutes" isn't refused over a few seconds.
        if max_minutes and seconds > max_minutes * 60 + 15:
            raise TooLongError(f"That recording is {int(seconds // 60)}:{int(seconds % 60):02d} long. "
                               f"Keep it under {max_minutes} minutes.")

        # 3. Transcribe each piece in order, let Claude tidy it, and join them.
        texts = [_tidy(_transcribe_file(piece)) for piece in pieces]

    return "\n".join(texts).strip(), minutes


def _audio_seconds(ffmpeg_log):
    """ffmpeg prints 'Duration: 00:23:41.52' when it reads a file. Turn that into seconds."""
    for line in ffmpeg_log.splitlines():
        line = line.strip()
        if line.startswith("Duration:"):
            try:
                hours, mins, secs = line.split()[1].rstrip(",").split(":")
                return int(hours) * 3600 + int(mins) * 60 + float(secs)
            except ValueError:
                return 0
    return 0
