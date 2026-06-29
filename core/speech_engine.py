from __future__ import annotations

import wave
from io import BytesIO
from dataclasses import dataclass
from typing import Iterable


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    confidence: float | None = None
    language_code: str = "en-US"


class GoogleSpeechEngine:
    def __init__(self, credentials_file: str = "", language_code: str = "en-US") -> None:
        self.credentials_file = credentials_file
        self.language_code = language_code
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client

        from google.cloud import speech

        if self.credentials_file:
            from google.oauth2 import service_account

            credentials = service_account.Credentials.from_service_account_file(self.credentials_file)
            self._client = speech.SpeechClient(credentials=credentials)
        else:
            self._client = speech.SpeechClient()
        return self._client

    def transcribe_wav(self, wav_bytes: bytes) -> TranscriptionResult:
        if self.credentials_file:
            try:
                from google.cloud import speech

                client = self._get_client()
                audio = speech.RecognitionAudio(content=wav_bytes)
                config = speech.RecognitionConfig(
                    encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                    sample_rate_hertz=16000,
                    language_code=self.language_code,
                    enable_automatic_punctuation=True,
                    model="latest_long",
                )
                response = client.recognize(config=config, audio=audio)
                transcripts: list[str] = []
                confidence: float | None = None
                for result in response.results:
                    if not result.alternatives:
                        continue
                    alternative = result.alternatives[0]
                    transcripts.append(alternative.transcript.strip())
                    confidence = float(getattr(alternative, "confidence", 0.0) or 0.0) or confidence
                return TranscriptionResult(text=" ".join(transcripts).strip(), confidence=confidence, language_code=self.language_code)
            except Exception:
                pass

        return self._transcribe_with_speech_recognition(wav_bytes)

    def transcribe_stream(self, audio_chunks: Iterable[bytes], sample_rate_hertz: int = 16000) -> TranscriptionResult:
        if self.credentials_file:
            try:
                from google.cloud import speech

                client = self._get_client()
                config = speech.RecognitionConfig(
                    encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                    sample_rate_hertz=sample_rate_hertz,
                    language_code=self.language_code,
                    enable_automatic_punctuation=True,
                    model="latest_long",
                )
                streaming_config = speech.StreamingRecognitionConfig(
                    config=config,
                    interim_results=False,
                    single_utterance=True,
                )

                def request_iter():
                    for chunk in audio_chunks:
                        if chunk:
                            yield speech.StreamingRecognizeRequest(audio_content=chunk)

                responses = client.streaming_recognize(streaming_config, request_iter())
                transcripts: list[str] = []
                confidence: float | None = None
                for response in responses:
                    for result in response.results:
                        if not result.alternatives:
                            continue
                        alternative = result.alternatives[0]
                        transcripts.append(alternative.transcript.strip())
                        confidence = float(getattr(alternative, "confidence", 0.0) or 0.0) or confidence
                return TranscriptionResult(text=" ".join(transcripts).strip(), confidence=confidence, language_code=self.language_code)
            except Exception:
                pass

        return self._transcribe_pcm_chunks_with_speech_recognition(audio_chunks, sample_rate_hertz)

    def _transcribe_with_speech_recognition(self, wav_bytes: bytes) -> TranscriptionResult:
        try:
            import speech_recognition as sr
        except Exception as error:
            raise RuntimeError("speech_recognition is not installed") from error

        recognizer = sr.Recognizer()
        with sr.AudioFile(BytesIO(wav_bytes)) as source:
            audio_data = recognizer.record(source)

        try:
            text = recognizer.recognize_google(audio_data, language=self.language_code)
        except sr.UnknownValueError:
            text = ""
        except sr.RequestError as error:
            raise RuntimeError(f"Speech recognition request failed: {error}") from error

        return TranscriptionResult(text=text.strip(), confidence=None, language_code=self.language_code)

    def _transcribe_pcm_chunks_with_speech_recognition(
        self,
        audio_chunks: Iterable[bytes],
        sample_rate_hertz: int,
    ) -> TranscriptionResult:
        pcm_bytes = b"".join(chunk for chunk in audio_chunks if chunk)
        wav_bytes = self._build_wav_bytes(pcm_bytes, sample_rate_hertz)
        return self._transcribe_with_speech_recognition(wav_bytes)

    def _build_wav_bytes(self, pcm_bytes: bytes, sample_rate_hertz: int) -> bytes:
        buffer = BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate_hertz)
            wav_file.writeframes(pcm_bytes)
        return buffer.getvalue()

    def transcribe_stream_live(
        self,
        audio_chunks: Iterable[bytes],
        callback,
        sample_rate_hertz: int = 16000,
    ) -> None:
        if not self.credentials_file:
            raise RuntimeError("Google Cloud Speech credentials file is required for live streaming.")

        from google.cloud import speech

        client = self._get_client()
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=sample_rate_hertz,
            language_code=self.language_code,
            enable_automatic_punctuation=True,
            model="latest_long",
        )
        streaming_config = speech.StreamingRecognitionConfig(
            config=config,
            interim_results=True,
            single_utterance=False,
        )

        def request_iter():
            for chunk in audio_chunks:
                if chunk:
                    yield speech.StreamingRecognizeRequest(audio_content=chunk)

        responses = client.streaming_recognize(streaming_config, request_iter())
        for response in responses:
            for result in response.results:
                if not result.alternatives:
                    continue
                alternative = result.alternatives[0]
                callback(alternative.transcript.strip(), bool(result.is_final))

