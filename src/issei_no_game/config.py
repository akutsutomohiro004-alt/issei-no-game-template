
"""Game configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GameConfig:
    """Configuration for a game session."""

    initial_user_hands: int = 2
    initial_palmimo_legs: int = 2
    initial_palmimo_score: int = 2
    minimum_servo_tick: int = 200
    maximum_servo_tick: int = 3900

    def __post_init__(self) -> None:
        """Validate configuration values."""
        if self.initial_user_hands < 0:
            raise ValueError("initial_user_hands must be non-negative")
        if self.initial_palmimo_legs < 0:
            raise ValueError("initial_palmimo_legs must be non-negative")
        if self.initial_palmimo_score < 0:
            raise ValueError("initial_palmimo_score must be non-negative")
        if self.minimum_servo_tick >= self.maximum_servo_tick:
            raise ValueError("Invalid servo range")
