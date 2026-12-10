
"""Application entry point."""
from palmimo_sdk import Palmimo, HeadCamera, Speaker, SpeakerConfig, DynamixelDriver, Microphone, MicrophoneConfig

import argparse
import random

from issei_no_game.game import GameStatus, IsseiNoGame
from issei_no_game.hand_detector import MediaPipeThumbDetector
from issei_no_game.robot_controller import RobotController
#from issei_no_game.voice import ConsoleVoice
from issei_no_game.camera import PalmimoCamera
from issei_no_game.voice import PalmimoVoiceInput

def choose_legs(available: set[str]) -> set[str]:
    """Choose one or two available legs."""
    if not available:
        return set()
    count = random.randint(1, len(available))
    return set(random.sample(sorted(available), count))


def print_status(game: IsseiNoGame) -> None:
    """Print the current game status."""
    print("\n========== GAME STATUS ==========")
    print(f"ユーザーの残りの手: {sorted(game.state.user_hands)}")
    print(f"Palmimoの残りの足: {sorted(game.state.palmimo_legs)}")
    print(f"Palmimoの顔の数字: {game.state.palmimo_score}")
    print(f"次のターン: {game.state.turn.value}")
    print("=================================\n")

def main() -> None:
    robot = Palmimo(#driver=DynamixelDriver(),
                    camera=HeadCamera(),
                    speaker=Speaker(SpeakerConfig(lang="ja", device_name_hint="ReSpeaker")),
                    # マイクありだとdryrun不可だったのでひとまず外す
                    #mic=Microphone(MicrophoneConfig(device_name_hint="ReSpeaker"))
                    )
    robot.connect()

    camera = robot.camera  # 実際の公開属性名をSDKで確認
    speaker = robot.speaker
    #mic = robot.mic
    receiver = PalmimoCamera(camera)

    """Run the game."""
    parser = argparse.ArgumentParser(description="Issei no Game")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without connecting to Palmimo hardware.",
    )
    args = parser.parse_args()

    if not args.dry_run:
        parser.error(
            "Live hardware mode is not available yet. "
            "Use --dry-run until hardware controls are verified."
        )

    game = IsseiNoGame()
    detector = MediaPipeThumbDetector()
    voice_input = PalmimoVoiceInput(speaker)#, mic)
    robot = RobotController()

    print("いっせいのゲームへようこそ！")
    handle = speaker.say("Palmimo: いっせいのやろう！")
    if handle is not None:
        handle.join()
    robot.show_score(game.state.palmimo_score)

    game.start()

    try:
        while game.state.status == GameStatus.PLAYING:
            print_status(game)
            
            if game.state.turn.value == "user":
                print("########## ユーザのターン #############")
                handle = speaker.say("いっせいの！")
                if handle is not None:
                    handle.join()
                try:
                    frame, timestamp = receiver.get_frame()
                    observation = detector.process(frame, timestamp)
                    raised_hands = observation.raised_hands

                    print(f"左親指: {observation.left_thumb_up}")
                    print(f"右親指: {observation.right_thumb_up}")
                    print(f"立っている本数: {len(raised_hands)}")
                finally:
                    detector.close()

                raised = observation.raised_hands
                maximum = len(raised) + game.palmimo_remaining
                #declared = voice_input.listen_number(maximum=maximum,)
                declared = voice_input.choose_palmimo_number(maximum)
                handle = speaker.say(str(declared))
                if handle is not None:
                        handle.join()
                result = game.play_user_turn(declared, raised)

                print(
                    f"宣言: {result.declared_number}, "
                    f"実際の合計: {result.actual_number}"
                )

                if result.matched:
                    print(f"一致！ ユーザーの{result.removed}の手を下ろします。")
                    handle = speaker.say("当たり！")
                else:
                    print("はずれ！")
                    handle = speaker.say("残念！")
                if handle is not None:
                    handle.join()

            else:
                print("########## Palmimoのターン #############")
                handle = speaker.say("いっせいの！")
                if handle is not None:
                    handle.join()
                raised_legs = choose_legs(game.state.palmimo_legs)
                maximum = self_maximum = game.user_remaining + len(raised_legs)
                declared = voice_input.choose_palmimo_number(maximum)
                handle = speaker.say(str(declared))
                if handle is not None:
                    handle.join()
                try:
                    frame, timestamp = receiver.get_frame()
                    observation = detector.process(frame, timestamp)
                    raised_hands = observation.raised_hands

                    print(f"左親指: {observation.left_thumb_up}")
                    print(f"右親指: {observation.right_thumb_up}")
                    print(f"立っている本数: {len(raised_hands)}")
                finally:
                    detector.close()
                self_maximum = len(observation.raised_hands) + len(raised_legs)

                robot.raise_legs(raised_legs)
                print(
                    f"Palmimoの宣言: {declared}, "
                    f"実際の合計: {self_maximum}"
                )

                result = game.play_palmimo_turn(declared, raised_legs)

                if result.matched:
                    print(f"一致！ Palmimoの{result.removed}の足を下ろします。")
                    robot.show_score(game.state.palmimo_score)
                    handle = speaker.say("やった！")
                    if handle is not None:
                        handle.join()
                else:
                    handle = speaker.say("はずれ！")
                    if handle is not None:
                        handle.join()

        if game.state.status == GameStatus.USER_WON:
            handle = speaker.say("やったね！あなたの勝ち！")
            print("USER WINS")
        else:
            handle = speaker.say("ぼくの勝ち！また遊ぼうね！")
            print("PALMIMO WINS")
        if handle is not None:
            handle.join()

    except (KeyboardInterrupt, EOFError):
        print("\nゲームを中断します。")
    finally:
        robot.stop()


if __name__ == "__main__":
    main()
