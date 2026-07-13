from dataclasses import replace

from toksobot.screens.group import (
    GroupBroadcaster,
    GroupMemberState,
    decide_group_targets,
)
from toksobot.screens.models import (
    NavigationCommand,
    NavigationKey,
    Orientation,
    SessionHealth,
)


def member(alias: str = "ready") -> GroupMemberState:
    return GroupMemberState(
        alias,
        SessionHealth(True, True, Orientation.PORTRAIT, "com.example.safe"),
    )


def test_group_skips_orientation_health_and_foreground_mismatch() -> None:
    leader = member("leader")
    candidates = [
        member(),
        replace(
            member("landscape"),
            health=replace(member().health, orientation=Orientation.LANDSCAPE),
        ),
        replace(member("offline"), health=replace(member().health, online=False)),
        replace(
            member("other-app"),
            health=replace(member().health, foreground_package="com.example.other"),
        ),
    ]

    decision = decide_group_targets(leader, candidates)

    assert [target.alias for target in decision.eligible] == ["ready"]
    assert dict(decision.skipped) == {
        "landscape": "orientation mismatch",
        "offline": "offline",
        "other-app": "foreground mismatch",
    }


class RecordingSink:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls = 0

    def send(self, command: object) -> None:
        self.calls += 1
        if self.fail:
            raise RuntimeError("private detail")


def test_broadcaster_isolates_failure_and_returns_categorical_result() -> None:
    ready = RecordingSink()
    broken = RecordingSink(fail=True)
    broadcaster = GroupBroadcaster({"ready": ready, "broken": broken})

    result = broadcaster.broadcast(
        (member("ready"), member("broken")),
        NavigationCommand(NavigationKey.HOME),
    )

    assert result.sent == ("ready",)
    assert dict(result.failed) == {"broken": "command failed"}
    assert ready.calls == broken.calls == 1
