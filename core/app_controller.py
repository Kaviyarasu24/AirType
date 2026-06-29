from __future__ import annotations

import queue
import threading

from PyQt6.QtCore import QObject, QPoint, pyqtSignal

from core.config_manager import AppSettings, SettingsManager
from core.focus_detector import FocusDetector, FocusTarget
from core.global_mouse import GlobalMouseMonitor
from core.hotkeys import HotkeyManager
from core.recorder import AudioRecorder, RecordingProfile
from core.speech_engine import GoogleSpeechEngine
from core.text_injector import TextInjector
from ui.floating_mic import FloatingMicWidget


class AppController(QObject):
    transcription_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    live_transcript_received = pyqtSignal(str, bool)

    def __init__(self, settings: AppSettings, settings_manager: SettingsManager, logger, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.settings_manager = settings_manager
        self.logger = logger
        self.overlay = FloatingMicWidget()
        self.focus_detector = FocusDetector(settings.focus_poll_interval_ms)
        self.hotkeys = HotkeyManager(settings.hotkey)
        self.mouse_monitor = GlobalMouseMonitor()
        self.recorder = AudioRecorder(
            RecordingProfile(
                sample_rate=settings.sample_rate,
                channels=settings.recording_channels,
                device_index=settings.preferred_input_device_index,
            )
        )
        self.speech_engine = GoogleSpeechEngine(settings.credentials_file, settings.language_code)
        self.text_injector = TextInjector()
        self._focus_target: FocusTarget | None = None
        self._speech_queue: queue.Queue | None = None
        self._speech_stop_event: threading.Event | None = None
        self._speech_thread: threading.Thread | None = None
        self._streaming_failed: bool = False
        self._current_interim_text: str = ""
        self._wire_signals()

    def _wire_signals(self) -> None:
        self.focus_detector.focus_changed.connect(self._handle_focus_changed)
        self.hotkeys.triggered.connect(self._handle_hotkey_triggered)
        self.hotkeys.error.connect(self._handle_error)
        self.mouse_monitor.clicked.connect(self._handle_global_mouse_click)
        self.mouse_monitor.error.connect(self._handle_error)
        self.recorder.recording_started.connect(self._handle_recording_started)
        self.recorder.recording_stopped.connect(self._handle_recording_finished)
        self.recorder.recording_error.connect(self._handle_error)
        self.live_transcript_received.connect(self._handle_live_transcript)
        self.overlay.clicked.connect(self.toggle_recording)

    def start(self) -> None:
        self.focus_detector.start()
        self.hotkeys.start()
        self.mouse_monitor.start()
        self.status_changed.emit("ready")
        self.logger.info("Controller started")

    def stop(self) -> None:
        self.focus_detector.stop()
        self.hotkeys.stop()
        self.mouse_monitor.stop()
        if self.recorder.is_recording:
            self.recorder.stop()
        self.overlay.hide_overlay()
        self.logger.info("Controller stopped")

    def apply_settings(self, settings: AppSettings) -> None:
        self.settings = settings
        self.focus_detector.stop()
        self.focus_detector = FocusDetector(settings.focus_poll_interval_ms)
        self.focus_detector.focus_changed.connect(self._handle_focus_changed)
        self.speech_engine = GoogleSpeechEngine(settings.credentials_file, settings.language_code)
        self.recorder.profile = RecordingProfile(
            sample_rate=settings.sample_rate,
            channels=settings.recording_channels,
            device_index=settings.preferred_input_device_index,
        )
        self.hotkeys.update_hotkey(settings.hotkey)
        if settings.enable_floating_icon and self._focus_target is not None:
            self.overlay.show_near(self._focus_target.bounding_rect)
        elif not settings.enable_floating_icon:
            self.overlay.hide_overlay()
        self.focus_detector.start()

    def toggle_recording(self) -> None:
        if self.recorder.is_recording:
            self.logger.info("Stopping recording")
            self.status_changed.emit("processing")
            self.overlay.set_state("processing")
            self.recorder.stop()
            return

        if not self._focus_target or not self._focus_target.is_text_input:
            self._handle_error("No focused text field is available")
            return

        self.logger.info("Starting recording")
        self._current_interim_text = ""
        self.overlay.set_state("recording")
        self.recorder.start()

    def _handle_focus_changed(self, target: object) -> None:
        if not isinstance(target, FocusTarget):
            self._focus_target = None
            self.overlay.hide_overlay()
            return

        self._focus_target = target
        if not self.settings.enable_floating_icon:
            return
        self.overlay.show_near(target.bounding_rect)
        self.overlay.set_state("idle")

    def _handle_hotkey_triggered(self, hotkey: str) -> None:
        self.logger.info("Hotkey triggered: %s", hotkey)
        self.toggle_recording()

    def _handle_global_mouse_click(self, point: QPoint) -> None:
        # Keep the floating icon in its current position when the user clicks outside.
        pass

    def _handle_recording_started(self) -> None:
        self.status_changed.emit("recording")
        self.overlay.set_state("recording")
        if self.settings.use_streaming_recognition and self.settings.credentials_file:
            self._start_live_transcription()

    def _handle_recording_finished(self, payload: object) -> None:
        self.overlay.set_state("processing")
        self.status_changed.emit("processing")

        was_streaming = (self._speech_thread is not None) and (not self._streaming_failed)
        if was_streaming:
            try:
                self.recorder.chunk_recorded.disconnect(self._handle_chunk_recorded)
            except Exception:
                pass
            if self._speech_stop_event is not None:
                self._speech_stop_event.set()

            def wait_worker() -> None:
                if self._speech_thread is not None:
                    self._speech_thread.join(timeout=3.0)
                self._speech_thread = None
                self._speech_queue = None
                self._speech_stop_event = None
                self.status_changed.emit("ready")
                self.overlay.set_state("idle")

            threading.Thread(target=wait_worker, daemon=True).start()
            return

        try:
            self.recorder.chunk_recorded.disconnect(self._handle_chunk_recorded)
        except Exception:
            pass
        self._speech_thread = None
        self._speech_queue = None
        self._speech_stop_event = None

        def worker() -> None:
            try:
                audio_bytes = payload
                audio_chunks: tuple[bytes, ...] = tuple()
                if isinstance(payload, tuple) and len(payload) == 2:
                    audio_bytes = payload[0]
                    audio_chunks = tuple(payload[1] or ())

                if self.settings.use_streaming_recognition and audio_chunks:
                    result = self.speech_engine.transcribe_stream(audio_chunks, self.settings.sample_rate)
                else:
                    result = self.speech_engine.transcribe_wav(audio_bytes if isinstance(audio_bytes, bytes) else b"")
                text = result.text.strip()
                if not text:
                    self.logger.info("No transcription returned")
                    self.status_changed.emit("ready")
                    self.overlay.set_state("idle")
                    return
                self.logger.info("Transcription result: %s", text)
                injection = self.text_injector.inject_in_chunks(text)
                if not injection.success:
                    self._handle_error(injection.message)
                else:
                    self.transcription_ready.emit(text)
                self.status_changed.emit("ready")
            except Exception as error:
                self._handle_error(f"Speech processing failed: {error}")
            finally:
                self.overlay.set_state("idle")

        threading.Thread(target=worker, daemon=True).start()

    def _start_live_transcription(self) -> None:
        self._speech_queue = queue.Queue()
        self._speech_stop_event = threading.Event()
        self._streaming_failed = False
        self._current_interim_text = ""
        self.recorder.chunk_recorded.connect(self._handle_chunk_recorded)

        def generator():
            while not self._speech_stop_event.is_set() or not self._speech_queue.empty():
                try:
                    chunk = self._speech_queue.get(timeout=0.05)
                    yield chunk
                except queue.Empty:
                    continue

        def thread_target():
            try:
                self.speech_engine.transcribe_stream_live(
                    audio_chunks=generator(),
                    callback=self._on_live_transcript_result,
                    sample_rate_hertz=self.settings.sample_rate
                )
            except Exception as error:
                self.logger.error("Live streaming speech error: %s", error)
                self._streaming_failed = True
                self.error_occurred.emit(f"Streaming error: {error}")

        self._speech_thread = threading.Thread(target=thread_target, daemon=True)
        self._speech_thread.start()

    def _handle_chunk_recorded(self, chunk: bytes) -> None:
        if self._speech_queue is not None:
            self._speech_queue.put(chunk)

    def _on_live_transcript_result(self, text: str, is_final: bool) -> None:
        self.live_transcript_received.emit(text, is_final)

    def _handle_live_transcript(self, text: str, is_final: bool) -> None:
        if not text:
            return

        if is_final:
            self.logger.info("Live transcription final: %s", text)
            self.overlay.tooltip.clear_text()
            if self._current_interim_text:
                self.text_injector.inject_backspaces(len(self._current_interim_text))
            injection_text = text + " "
            injection = self.text_injector.inject_in_chunks(injection_text)
            self._current_interim_text = ""
            if not injection.success:
                self._handle_error(injection.message)
            else:
                self.transcription_ready.emit(text)
        else:
            self.logger.debug("Live transcription interim: %s", text)
            self.overlay.show_preview_text(text)
            if self._current_interim_text:
                self.text_injector.inject_backspaces(len(self._current_interim_text))
            injection = self.text_injector.inject(text)
            if injection.success:
                self._current_interim_text = text

    def _handle_error(self, message: str) -> None:
        self.logger.error(message)
        self.error_occurred.emit(message)
        self.status_changed.emit("error")
        self.overlay.set_state("idle")
        self._current_interim_text = ""
