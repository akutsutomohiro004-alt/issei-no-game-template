
"""Palmimo output controller."""

from typing import Any


class RobotController:
    """Control Palmimo outputs."""

    def __init__(self, robot: Any | None = None) -> None:
        """Initialize the controller."""
        self.robot = robot

    def speak(self, text: str) -> None:
        """Speak Japanese text."""
        if self.robot is None:
            print(f"[Palmimo speech] {text}")
            return

        handle = self.robot.say(text, lang="ja")
        if handle is not None:
            handle.join()
            if handle.error is not None:
                raise RuntimeError("Palmimo speech failed") from handle.error

    def show_score(self, score: int) -> None:
        """Display the current score."""
        if not 0 <= score <= 2:
            raise ValueError("Score must be between 0 and 2")

        if self.robot is None:
            print(f"[Palmimo face] Score: {score}")
            return

        print(
            "[Palmimo face] Numeric display requires a compatible "
            "custom display renderer."
        )

    def raise_legs(self, legs: set[str]) -> None:
        """Request a leg gesture."""
        if not legs.issubset({"left", "right"}):
            raise ValueError("Only left and right legs are supported")

        if self.robot is None:
            print(f"[Palmimo legs] Raise: {sorted(legs)}")
            return

        raise NotImplementedError(
            "Independent left/right leg gestures are not wired yet. "
            "Use dry-run until a verified motion implementation is available."
        )

    def stop(self) -> None:
        """Return Palmimo to a neutral motion state."""
        if self.robot is not None:
            self.robot.stop()
