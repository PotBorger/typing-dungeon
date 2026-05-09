"""Lightweight audio engine using macOS afplay (no pip dependencies).

Provides non-blocking sound effect playback and looping background music.
Falls back silently if afplay is unavailable or files are missing.
"""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path
from typing import Optional

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# Background music state
_music_proc: Optional[subprocess.Popen[bytes]] = None
_music_thread: Optional[threading.Thread] = None
_music_stop_event = threading.Event()

# Sound effect processes (keyed by name so we can cap concurrent plays)
_sfx_procs: dict[str, subprocess.Popen[bytes]] = {}


def _afplay_available() -> bool:
    try:
        subprocess.run(["afplay", "--help"], capture_output=True, timeout=2)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


_HAS_AFPLAY: bool | None = None


def _check_afplay() -> bool:
    global _HAS_AFPLAY
    if _HAS_AFPLAY is None:
        _HAS_AFPLAY = _afplay_available()
    return _HAS_AFPLAY


def _music_loop(path: str, volume: float) -> None:
    """Background thread that restarts the track whenever it ends."""
    global _music_proc
    while not _music_stop_event.is_set():
        _music_proc = subprocess.Popen(
            ["afplay", "-v", str(volume), path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _music_proc.wait()
        # If we were asked to stop, don't restart
        if _music_stop_event.is_set():
            break


def play_music(filename: str = "theme.mp3", volume: float = 0.3) -> None:
    """Start looping background music. Replaces any currently playing music."""
    if not _check_afplay():
        return
    stop_music()
    path = _ASSETS_DIR / filename
    if not path.exists():
        return
    global _music_thread
    _music_stop_event.clear()
    _music_thread = threading.Thread(
        target=_music_loop, args=(str(path), volume), daemon=True
    )
    _music_thread.start()


def stop_music() -> None:
    """Stop the currently playing background music."""
    global _music_proc, _music_thread
    _music_stop_event.set()
    if _music_proc is not None:
        try:
            _music_proc.terminate()
            _music_proc.wait(timeout=1)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            try:
                _music_proc.kill()
            except ProcessLookupError:
                pass
        _music_proc = None
    if _music_thread is not None:
        _music_thread.join(timeout=2)
        _music_thread = None


def music_playing() -> bool:
    """Return True if background music is currently playing."""
    return _music_thread is not None and _music_thread.is_alive()


def restart_music_if_stopped(filename: str = "theme.mp3", volume: float = 0.3) -> None:
    """Re-start music if it stopped (safety net — loop thread handles this now)."""
    if not music_playing():
        play_music(filename, volume)


def play_sfx(name: str, volume: float = 0.5) -> None:
    """Play a sound effect by name (without .mp3 extension). Non-blocking."""
    if not _check_afplay():
        return
    # Clean up finished processes
    finished = [k for k, p in _sfx_procs.items() if p.poll() is not None]
    for k in finished:
        del _sfx_procs[k]
    # Don't stack the same sound
    if name in _sfx_procs:
        return
    path = _ASSETS_DIR / f"{name}.mp3"
    if not path.exists():
        return
    _sfx_procs[name] = subprocess.Popen(
        ["afplay", "-v", str(volume), str(path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def cleanup() -> None:
    """Stop all audio. Call on game exit."""
    stop_music()
    for proc in _sfx_procs.values():
        try:
            proc.terminate()
        except ProcessLookupError:
            pass
    _sfx_procs.clear()
