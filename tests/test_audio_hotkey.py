import io
import unittest
import wave

from audio import build_wav
from hotkey import (
    MOD_ALT,
    MOD_CONTROL,
    MOD_NOREPEAT,
    MOD_SHIFT,
    MOD_WIN,
    parse_hotkey,
)


class BuildWavTest(unittest.TestCase):
    def test_valid_wav_header(self):
        frames = [b"\x01\x00" * 160, b"\x02\x00" * 160]
        data = build_wav(frames, sample_rate=16000)
        with wave.open(io.BytesIO(data), "rb") as wav_file:
            self.assertEqual(wav_file.getnchannels(), 1)
            self.assertEqual(wav_file.getsampwidth(), 2)
            self.assertEqual(wav_file.getframerate(), 16000)
            self.assertEqual(wav_file.getnframes(), 320)
            self.assertEqual(wav_file.readframes(320), b"".join(frames))

    def test_empty_frames_still_valid(self):
        data = build_wav([])
        with wave.open(io.BytesIO(data), "rb") as wav_file:
            self.assertEqual(wav_file.getnframes(), 0)


class ParseHotkeyTest(unittest.TestCase):
    def test_default_hotkey(self):
        modifiers, vk = parse_hotkey("win+alt+h")
        self.assertEqual(modifiers, MOD_WIN | MOD_ALT | MOD_NOREPEAT)
        self.assertEqual(vk, ord("H"))

    def test_ctrl_shift_letter(self):
        modifiers, vk = parse_hotkey("Ctrl+Shift+D")
        self.assertEqual(
            modifiers, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT
        )
        self.assertEqual(vk, ord("D"))

    def test_function_key(self):
        _, vk = parse_hotkey("ctrl+f5")
        self.assertEqual(vk, 0x70 + 4)

    def test_invalid_hotkeys(self):
        for bad in ("h", "win+", "win+super+h", "ctrl+xyz", ""):
            with self.assertRaises(ValueError, msg=bad):
                parse_hotkey(bad)


if __name__ == "__main__":
    unittest.main()
