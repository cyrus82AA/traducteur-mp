"""Enregistrement micro (16 kHz, mono, 16 bits) et fabrication du WAV.

L'import de sounddevice est différé pour que les tests puissent tourner
sur une machine sans micro ni PortAudio.
"""

from __future__ import annotations

import io
import wave

SAMPLE_RATE = 16000


def build_wav(frames: list[bytes], sample_rate: int = SAMPLE_RATE) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        for frame in frames:
            wav_file.writeframes(frame)
    return buffer.getvalue()


class Recorder:
    def __init__(self, sample_rate: int = SAMPLE_RATE):
        self.sample_rate = sample_rate
        self._frames: list[bytes] = []
        self._stream = None

    def start(self) -> None:
        import sounddevice as sd

        self._frames = []

        def callback(indata, frame_count, time_info, status):
            self._frames.append(bytes(indata))

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            callback=callback,
        )
        self._stream.start()

    def stop(self) -> bytes:
        if self._stream is None:
            raise RuntimeError("L'enregistrement n'a pas été démarré")
        self._stream.stop()
        self._stream.close()
        self._stream = None
        if not self._frames:
            raise RuntimeError("Aucun son capté : vérifie ton microphone")
        return build_wav(self._frames, self.sample_rate)
