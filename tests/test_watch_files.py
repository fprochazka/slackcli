"""The file `slack watch` writes itself, next to the changelog of cli-watch-kit."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from cli_watch_kit.client import Backend, WriterContext
from cli_watch_kit.events import Event
from cli_watch_kit.paths import ScratchpadMissing
from cli_watch_kit.sinks import StatusOutput
from cli_watch_kit.source import Target

from slackcli.watch.files import MessageRenderer, SlackWriter, resource_dir

TARGET = Target("thread", "C0123456789/1700000000.123456")


def writer(base: Path) -> SlackWriter:
    place = resource_dir("example")(base, TARGET)
    renderer = MessageRenderer(users_of=lambda ids: {}, channels={}, workspace_url=None)
    return SlackWriter(WriterContext(base, place, TARGET, cast(Backend, None), StatusOutput("")), renderer, False)


def test_the_snapshot_goes_into_a_new_dir_of_the_thread(tmp_path: Path) -> None:
    base = tmp_path / "scratchpad" / "slack-watch"
    base.mkdir(parents=True)

    writer(base).snapshot({"newest": "1700000100.000200"})

    assert (base / "example" / "threads" / "C0123456789-1700000000.123456" / "state.json").is_file()


def test_the_snapshot_never_creates_the_scratchpad(tmp_path: Path) -> None:
    """The scratchpad was deleted during the watch. cli-watch-kit moves the watch on this error."""
    scratchpad = tmp_path / "scratchpad"

    with pytest.raises(ScratchpadMissing):
        writer(scratchpad / "slack-watch").snapshot({"newest": "1700000100.000200"})

    assert not scratchpad.exists()


def test_the_event_that_names_the_new_dir_is_passed_on_unchanged(tmp_path: Path) -> None:
    data = {"reason": "dir_gone", "message": "moved", "dir": "/tmp/new", "changelog": "/tmp/new/events.jsonl"}
    event = Event("watch_degraded", TARGET.key, 4, "2026-01-10T10:00:30Z", data)

    assert writer(tmp_path).attach([event]) == [event]
