
"""Japanese speech input and number recognition for Palmimo."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
import random
from faster_whisper import WhisperModel


NUMBER_WORDS = {
    "ゼロ": 0,
    "ぜろ": 0,
    "れい": 0,
    "いち": 1,
    "一": 1,
    "に": 2,
    "二": 2,
    "さん": 3,
    "三": 3,
    "よん": 4,
    "し": 4,
    "四": 4,
}


class JapaneseNumberRecognizer:
    """Record Japanese speech and extract a spoken number."""

    def __init__(
        self,
        model_size: str = "small",
        device: str = "cpu",
        compute_type: str = "int8",
    ) -> None:
        """Load the Japanese speech recognition model."""
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
        )

    def transcribe(self, wav_data: bytes) -> str:
        """Convert WAV audio bytes into Japanese text."""
        if not wav_data:
            raise ValueError("No audio data received")

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(wav_data)

        try:
            segments, _ = self.model.transcribe(
                str(temp_path),
                language="ja",
                beam_size=5,
                vad_filter=True,
            )

            return "".join(
                segment.text for segment in segments
            ).strip()

        finally:
            temp_path.unlink(missing_ok=True)

    @staticmethod
    def extract_number(text: str) -> int | None:
        """Extract a number from recognized Japanese text."""
        normalized = text.replace(" ", "").replace("、", "")

        # Prefer explicit Arabic numerals.
        arabic = re.search(r"(?<!\d)(\d+)(?!\d)", normalized)
        if arabic:
            return int(arabic.group(1))

        # Match Japanese number words.
        for word, number in sorted(
            NUMBER_WORDS.items(),
            key=lambda item: len(item[0]),
            reverse=True,
        ):
            if word in normalized:
                return number

        return None

    def recognize(self, wav_data: bytes) -> tuple[str, int | None]:
        """Transcribe audio and extract a number."""
        text = self.transcribe(wav_data)
        number = self.extract_number(text)
        return text, number


class PalmimoVoiceInput:
    """Capture speech through Palmimo and recognize numbers."""

    def __init__(
        self,
        speaker,
        mic=None,
        model_size: str = "small",
    ) -> None:
        """Initialize microphone input and recognition."""
        self.speaker = speaker
        self.recognizer = JapaneseNumberRecognizer(
            model_size=model_size,
        )

    def listen_number(
        self,
        maximum: int,
        recording_seconds: float = 4.0,
        max_attempts: int = 3,
    ) -> int:
        """Record speech and return a validated number."""
        for attempt in range(max_attempts):
            print("数字を言ってください。")

            wav_data = self.mic.record(
                recording_seconds
            )

            if wav_data is None:
                print("音声を取得できませんでした。")
                continue

            text, number = self.recognizer.recognize(wav_data)

            print(f"認識結果: {text}")
            print(f"抽出した数字: {number}")

            if number is None:
                self.speaker.say("数字が聞き取れませんでした。もう一度お願いします。", lang="ja")
                continue

            if not 0 <= number <= maximum:
                self.speaker.say(
                    f"0から{maximum}までの数字を言ってください。",
                    lang="ja",
                )
                continue

            return number

        raise RuntimeError("Failed to recognize a valid number")
    
    def choose_palmimo_number(self, maximum: int) -> int:
        """Choose a random number for Palmimo."""
        return random.randint(0, maximum)

