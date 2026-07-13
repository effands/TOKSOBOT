from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Protocol

from toksobot.screens.models import DeviceCommand, SessionHealth


@dataclass(frozen=True, slots=True)
class GroupMemberState:
    alias: str
    health: SessionHealth

    def __post_init__(self) -> None:
        if not self.alias.strip():
            raise ValueError("group alias cannot be blank")


@dataclass(frozen=True, slots=True)
class GroupDecision:
    eligible: tuple[GroupMemberState, ...]
    skipped: Mapping[str, str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "skipped", MappingProxyType(dict(self.skipped)))


def decide_group_targets(
    leader: GroupMemberState,
    candidates: Sequence[GroupMemberState],
) -> GroupDecision:
    eligible: list[GroupMemberState] = []
    skipped: dict[str, str] = {}
    for candidate in candidates:
        reason = _ineligibility_reason(leader.health, candidate.health)
        if reason is None:
            eligible.append(candidate)
        else:
            skipped[candidate.alias] = reason
    return GroupDecision(tuple(eligible), skipped)


def _ineligibility_reason(leader: SessionHealth, follower: SessionHealth) -> str | None:
    if not follower.online:
        return "offline"
    if not follower.controllable:
        return "not controllable"
    if follower.orientation is not leader.orientation:
        return "orientation mismatch"
    if (
        leader.foreground_package is not None
        and follower.foreground_package is not None
        and follower.foreground_package != leader.foreground_package
    ):
        return "foreground mismatch"
    return None


class CommandSink(Protocol):
    def send(self, command: DeviceCommand) -> None: ...


@dataclass(frozen=True, slots=True)
class BroadcastResult:
    sent: tuple[str, ...]
    failed: Mapping[str, str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "failed", MappingProxyType(dict(self.failed)))


class GroupBroadcaster:
    def __init__(self, sinks: Mapping[str, CommandSink]) -> None:
        self._sinks = dict(sinks)

    def broadcast(
        self,
        targets: Sequence[GroupMemberState],
        command: DeviceCommand,
    ) -> BroadcastResult:
        sent: list[str] = []
        failed: dict[str, str] = {}
        for target in targets:
            sink = self._sinks.get(target.alias)
            if sink is None:
                failed[target.alias] = "session unavailable"
                continue
            try:
                sink.send(command)
            except Exception:
                failed[target.alias] = "command failed"
            else:
                sent.append(target.alias)
        return BroadcastResult(tuple(sent), failed)
