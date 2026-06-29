from __future__ import annotations

import queue
import threading
import wave
from dataclasses import dataclass
from io import BytesIO
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal


@dataclass(slots=True)
class RecordingProfile:
    sample_rate: int = 16000
    channels: int = 1
    device_index: int | None = None


class AudioRecorder(QObject):
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal(object)
    recording_error = pyqtSignal(str)
    chunk_recorded = pyqtSignal(bytes)

    def __init__(self, profile: RecordingProfile, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.profile = profile
        self._stream = None
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._frames: list[bytes] = []

    @property
    def is_recording(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.is_recording:
            return
        self._frames.clear()
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self.recording_started.emit()

    def stop(self) -> None:
        self._stop_event.set()
        stream = self._stream
        if stream is not None:
            try:
                stream.abort()
            except Exception:
                try:
                    stream.stop()
                except Exception:
                    pass
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.0)

    def _run(self) -> None:
        try:
            import sounddevice as sd
        except Exception as error:
            self.recording_error.emit(f"Sound device unavailable: {error}")
            return

        def callback(indata, frames, time_info, status) -> None:
            if status:
                pass
            if self._stop_event.is_set():
                raise sd.CallbackStop
            chunk = bytes(indata)
            self._frames.append(chunk)
            self.chunk_recorded.emit(chunk)

        try:
            self._stream = sd.InputStream(
                samplerate=self.profile.sample_rate,
                channels=self.profile.channels,
                dtype="int16",
                device=self.profile.device_index,
                callback=callback,
                blocksize=0,
            )
            with self._stream:
                while not self._stop_event.is_set():
                    sd.sleep(50)
        except Exception as error:
            self.recording_error.emit(f"Recording failed: {error}")
            self._stream = None
            self._thread = None
            return
        finally:
            self._stream = None

        audio_bytes = self._build_wav_bytes()
        self.recording_stopped.emit((audio_bytes, tuple(self._frames)))
        self._thread = None

    def _build_wav_bytes(self) -> bytes:
        buffer = BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(self.profile.channels)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.profile.sample_rate)
            wav_file.writeframes(b"".join(self._frames))
        return buffer.getvalue()
