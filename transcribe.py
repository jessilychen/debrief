"""Turns voice recordings into text using OpenAI's Whisper.

Two kinds of recordings:
  - a short voice note (you talking after the event)
  - a full recorded conversation (a coffee chat, or a whole firm event)

Whisper only accepts files up to 25 MB (about 13 minutes of raw audio), so
for anything longer we first shrink the audio and cut it into 10-minute
pieces with ffmpeg, transcribe each piece, then glue the text together.
"""

import glob
import os
import subprocess
import tempfile

import imageio_ffmpeg
from openai import OpenAI

# Words Whisper might otherwise mishear. This is a hint, not a script.
VOCABULARY_HINT = (
    "Conversation at a banking recruiting event at UNC. "
    "Terms: analyst, associate, VP, MD, managing director, M&A, ECM, DCM, "
    "leveraged finance, restructuring, coverage group, superday, Kenan-Flagler, Charlotte."
)

PIECE_MINUTES = 10


def _transcribe_file(client, path):
    with open(path, "rb") as f:
        result = client.audio.transcriptions.create(
            model="whisper-1", file=f, prompt=VOCABULARY_HINT)
    return result.text


class TooLongError(Exception):
    """The recording is longer than allowed (checked before we pay for Whisper)."""


def transcribe(audio_file, max_minutes=None):
    """audio_file is what st.audio_input or st.file_uploader gives us.

    max_minutes: if given, recordings longer than this are refused BEFORE
    anything is sent to Whisper (so a too-long recording costs nothing).
    Returns (text, minutes of audio).
    """
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()  # a copy of ffmpeg that comes with the package

    with tempfile.TemporaryDirectory() as folder:
        # 1. Save the upload to a temporary file so ffmpeg can read it.
        extension = os.path.splitext(audio_file.name or "")[1] or ".wav"
        original = os.path.join(folder, "original" + extension)
        with open(original, "wb") as f:
            f.write(audio_file.getvalue())

        # 2. Shrink it (one channel, speech quality) and cut it into pieces.
        #    32 kbps speech is about 2.4 MB per 10 minutes, far under the limit.
        command = [
            ffmpeg, "-i", original, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k",
            "-f", "segment", "-segment_time", str(PIECE_MINUTES * 60),
            os.path.join(folder, "piece_%03d.mp3"),
        ]
        finished = subprocess.run(command, capture_output=True, text=True)
        if finished.returncode != 0:
            raise RuntimeError("Couldn't read that audio file. Try an m4a, mp3 or wav file.")

        pieces = sorted(glob.glob(os.path.join(folder, "piece_*.mp3")))
        seconds = _audio_seconds(finished.stderr)
        minutes = round(seconds / 60)
        # 15 seconds of grace, so "about 5 minutes" isn't refused over a few seconds.
        if max_minutes and seconds > max_minutes * 60 + 15:
            raise TooLongError(f"That recording is {int(seconds // 60)}:{int(seconds % 60):02d} long. "
                               f"Keep it under {max_minutes} minutes.")

        # 3. Transcribe each piece in order and join them.
        client = OpenAI()  # reads OPENAI_API_KEY from the environment
        texts = [_transcribe_file(client, piece) for piece in pieces]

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
