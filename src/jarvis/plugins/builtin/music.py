"""
==========================================================================
  MUSIC CONTROL PLUGIN — Venom Edition
  ──────────────────────────────────────
  Plays music via YouTube (no API key) and controls media playback
  via Windows keyboard media keys.

  Trigger phrases:
    "play lofi hip hop"
    "play something relaxing"
    "pause music" / "pause"
    "resume music" / "play" (without a song name)
    "next track" / "skip"
    "previous track" / "go back"
    "stop music"
    "volume up" / "volume down"  (handled by system_control already)
==========================================================================
"""

import re
import webbrowser
import subprocess
from jarvis.plugins.base import JarvisPlugin


# ── Words to strip from play commands ──
_STRIP_WORDS = [
    "play", "put on", "start playing", "i want to listen to",
    "let's listen to", "play me", "play some", "play a",
    "something like", "music", "song", "track", "audio",
    "jarvis", "venom"
]

_MEDIA_KEY_CODES = {
    "pause":    0xB3,   # VK_MEDIA_PLAY_PAUSE
    "play":     0xB3,
    "next":     0xB0,   # VK_MEDIA_NEXT_TRACK
    "prev":     0xB1,   # VK_MEDIA_PREV_TRACK
    "stop":     0xB2,   # VK_MEDIA_STOP
}


def _send_media_key(action: str):
    """Send a Windows virtual media key press."""
    try:
        import ctypes
        code = _MEDIA_KEY_CODES.get(action)
        if code:
            ctypes.windll.user32.keybd_event(code, 0, 0, 0)
            ctypes.windll.user32.keybd_event(code, 0, 2, 0)
            return True
    except Exception:
        pass
    return False


def _extract_song_query(query: str) -> str:
    """Strip command words and return the actual song/artist name."""
    q = query.lower()
    for word in sorted(_STRIP_WORDS, key=len, reverse=True):
        q = q.replace(word, " ")
    return " ".join(q.split()).strip()


def _open_youtube(search: str):
    """Open YouTube search in default browser."""
    import urllib.parse
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(search)}"
    webbrowser.open(url)


class MusicPlugin(JarvisPlugin):
    """Control music playback — play on YouTube or control media keys."""

    permissions = ["desktop_automation", "network"]
    risk_level = "medium"

    def __init__(self):
        super().__init__(
            name="Music Control",
            keywords=[
                "play", "put on", "i want to listen",
                "pause music", "pause the music", "pause song",
                "resume music", "resume the music",
                "next track", "next song", "skip song", "skip track",
                "previous track", "previous song", "go back song",
                "stop music", "stop the music",
                "play some music", "play something",
                "play lofi", "play jazz", "play rap", "play rock",
                "play a song", "play me a song"
            ],
            description="Play music on YouTube or control media playback via keys"
        )

    def can_handle(self, query: str) -> bool:
        """Custom can_handle — play commands need extra care to not steal 'play youtube'."""
        q = query.lower()

        # Media control commands — always handle these
        media_controls = [
            "pause music", "pause the music", "pause song",
            "resume music", "stop music", "stop the music",
            "next track", "next song", "skip", "previous track", "previous song"
        ]
        if any(k in q for k in media_controls):
            return True

        # "play X" — only if X is a music-related term or general enough
        if q.startswith("play ") or "put on " in q or "i want to listen" in q:
            # Don't intercept "play on youtube" (handled by features.py)
            if "youtube" in q or "video" in q:
                return False
            return True

        return False

    def execute(self, query: str) -> str:
        q = query.lower().strip()

        # ── PAUSE ──
        if any(k in q for k in ["pause music", "pause the", "pause song"]):
            success = _send_media_key("pause")
            return "Music paused." if success else "Sending media pause key."

        # ── RESUME ──
        if any(k in q for k in ["resume music", "resume the", "resume song",
                                   "continue music", "unpause"]):
            success = _send_media_key("play")
            return "Music resumed." if success else "Sending media play key."

        # ── NEXT ──
        if any(k in q for k in ["next track", "next song", "skip", "skip track", "skip song"]):
            success = _send_media_key("next")
            return "Skipping to next track." if success else "Next track."

        # ── PREVIOUS ──
        if any(k in q for k in ["previous track", "previous song", "go back", "last song"]):
            success = _send_media_key("prev")
            return "Going back to previous track." if success else "Previous track."

        # ── STOP ──
        if any(k in q for k in ["stop music", "stop the music", "stop song", "stop playing"]):
            success = _send_media_key("stop")
            return "Music stopped." if success else "Stopping music."

        # ── PLAY SOMETHING (open YouTube) ──
        song_query = _extract_song_query(query)

        if not song_query or len(song_query) < 2:
            # Generic "play music" command
            _open_youtube("best music mix 2025")
            return "Opening YouTube with a music mix for you, Sir."

        _open_youtube(song_query)
        return f"Opening YouTube for: {song_query}. Enjoy the music, Sir."
