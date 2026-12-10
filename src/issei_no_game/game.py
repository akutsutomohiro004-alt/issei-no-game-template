
"""Core game logic."""

from dataclasses import dataclass
from enum import Enum

from issei_no_game.config import GameConfig


class Turn(str, Enum):
    """Current player."""

    USER = "user"
    PALMIMO = "palmimo"


class GameStatus(str, Enum):
    """Game lifecycle."""

    WAITING = "waiting"
    PLAYING = "playing"
    USER_WON = "user_won"
    PALMIMO_WON = "palmimo_won"


@dataclass
class GameState:
    """Mutable game state."""

    user_hands: set[str]
    palmimo_legs: set[str]
    palmimo_score: int
    turn: Turn = Turn.USER
    status: GameStatus = GameStatus.WAITING


@dataclass(frozen=True)
class TurnResult:
    """Result of one turn."""

    declared_number: int
    actual_number: int
    matched: bool
    removed: str | None
    status: GameStatus
    next_turn: Turn


class IsseiNoGame:
    """Manage an Issei no Game session."""

    HANDS = ("left", "right")
    LEGS = ("left", "right")

    def __init__(self, config: GameConfig | None = None) -> None:
        """Initialize a new game."""
        self.config = config or GameConfig()
        self.state = GameState(
            user_hands=set(self.HANDS[:self.config.initial_user_hands]),
            palmimo_legs=set(self.LEGS[:self.config.initial_palmimo_legs]),
            palmimo_score=self.config.initial_palmimo_score,
        )

    @property
    def user_remaining(self) -> int:
        """Return the number of remaining user hands."""
        return len(self.state.user_hands)

    @property
    def palmimo_remaining(self) -> int:
        """Return the number of remaining Palmimo legs."""
        return len(self.state.palmimo_legs)

    @property
    def max_declaration(self) -> int:
        """Return the maximum possible declaration."""
        return self.user_remaining + self.palmimo_remaining

    def start(self) -> None:
        """Start the game."""
        if self.state.status != GameStatus.WAITING:
            raise RuntimeError("Game has already started")
        self.state.status = GameStatus.PLAYING

    def play_user_turn(
        self,
        declared_number: int,
        raised_hands: set[str],
    ) -> TurnResult:
        """Resolve the user's turn."""
        self._validate_turn(Turn.USER)
        self._validate_raised_hands(raised_hands, self.state.user_hands)
        self._validate_declaration(declared_number)

        actual = len(raised_hands) + self.palmimo_remaining
        matched = declared_number == actual
        removed: str | None = None

        if matched:
            if not raised_hands:
                raise ValueError("A matching user turn must have at least one raised thumb")
            removed = sorted(raised_hands)[0]
            self.state.user_hands.remove(removed)

        self._update_result()
        if self.state.status == GameStatus.PLAYING:
            self.state.turn = Turn.PALMIMO

        return TurnResult(
            declared_number=declared_number,
            actual_number=actual,
            matched=matched,
            removed=removed,
            status=self.state.status,
            next_turn=self.state.turn,
        )

    def play_palmimo_turn(
        self,
        declared_number: int,
        raised_legs: set[str],
    ) -> TurnResult:
        """Resolve Palmimo's turn."""
        self._validate_turn(Turn.PALMIMO)
        self._validate_raised_hands(raised_legs, self.state.palmimo_legs)
        self._validate_declaration(declared_number)

        actual = self.user_remaining + len(raised_legs)
        matched = declared_number == actual
        removed: str | None = None

        if matched:
            if not raised_legs:
                raise ValueError("A matching Palmimo turn must have at least one raised leg")
            removed = sorted(raised_legs)[0]
            self.state.palmimo_legs.remove(removed)
            self.state.palmimo_score = max(0, self.state.palmimo_score - 1)

        self._update_result()
        if self.state.status == GameStatus.PLAYING:
            self.state.turn = Turn.USER

        return TurnResult(
            declared_number=declared_number,
            actual_number=actual,
            matched=matched,
            removed=removed,
            status=self.state.status,
            next_turn=self.state.turn,
        )

    def _validate_turn(self, expected: Turn) -> None:
        """Check whether the requested player can act."""
        if self.state.status != GameStatus.PLAYING:
            raise RuntimeError("Game is not playing")
        if self.state.turn != expected:
            raise RuntimeError(f"Expected {self.state.turn.value} turn")

    def _validate_declaration(self, number: int) -> None:
        """Validate a declared number."""
        if not 0 <= number <= self.max_declaration:
            raise ValueError(
                f"Declaration must be between 0 and {self.max_declaration}"
            )

    @staticmethod
    def _validate_raised_hands(
        raised: set[str],
        available: set[str],
    ) -> None:
        """Validate raised hand or leg identifiers."""
        if not raised.issubset(available):
            raise ValueError("A removed hand or leg cannot be raised again")

    def _update_result(self) -> None:
        """Update the game result."""
        if self.user_remaining == 0:
            self.state.status = GameStatus.USER_WON
        elif self.state.palmimo_score == 0:
            self.state.status = GameStatus.PALMIMO_WON
