"""Check the walkthrough against the sample without opening a browser."""

import json
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from qoe_workbench.excel import workbook
from qoe_workbench.report import Report

ROOT = Path(__file__).resolve().parents[1]
SCENES = json.loads((ROOT / "scripts/demo_narration.json").read_text())


def test_demo_scenario() -> None:
    """Run the same trial balance and settlement edit as the recorded tour."""
    assert 7 <= len(SCENES) <= 10
    captions = {s["id"]: s["caption"] for s in SCENES}
    assert len(captions) == len(SCENES)
    assert all(s["narration"] and 0 < len(s["caption"]) <= 65 for s in SCENES)
    assert SCENES[0]["id"] == "intro" and SCENES[-1]["id"] == "outro"

    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=15).run()
    for i in (0, 2):
        assert app.metric[i].value.removesuffix(".00") in captions["overview"]
    editor = app.get("data_editor")[0]
    item = editor.value.query("name == 'Legal settlement'").iloc[0]
    assert item.evidence == "GL line 304" and item.period == "2025-03"
    assert f"${item.amount:,.0f}" in captions["detail"] and "304" in captions["detail"]
    for enabled, scene in [(False, "toggle"), (True, "overview")]:
        app.session_state[editor.proto.id] = {
            "edited_rows": {int(item.name): {"enabled": enabled}},
            "added_rows": [], "deleted_rows": [],
        }
        app.run()
        assert app.metric[2].value.removesuffix(".00") in captions[scene]


@pytest.fixture
def demo(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The optional recording dependencies are separate from the application."""
    pytest.importorskip("playwright.sync_api")
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import record_demo

    return record_demo


def test_demo_timing_and_actions(demo: ModuleType) -> None:
    assert all(callable(getattr(demo.Walkthrough, s["action"])) for s in SCENES)
    assert demo.ass_time(0) == "0:00:00.00"
    assert demo.ass_time(59.997) == "0:01:00.00"
    assert demo.ass_time(72.673) == "0:01:12.67"


def test_workbook_card(demo: ModuleType, report: Report, tmp_path: Path) -> None:
    path = tmp_path / "qoe_report.xlsx"
    path.write_bytes(workbook(report))
    card = demo.workbook_card(path)
    for value in ("7 SHEETS", "$364,960.00", "-$9,300.00", "$355,660.00", "$1,600,470.00"):
        assert value in card
    report.summary["adjusted"] = 331660
    path.write_bytes(workbook(report))
    with pytest.raises(ValueError, match="original sample"):
        demo.workbook_card(path)


def test_settlement_position(demo: ModuleType, rows: pd.DataFrame) -> None:
    grid = Mock()
    grid.evaluate.return_value = 35
    top, y = demo.settlement_offset(grid)
    assert rows.iloc[(top + y) // 35 - 1]["name"] == "Legal settlement"

    strip = demo.Image.new("L", (200, 26), 255)
    strip.paste(100, (35, 0, 36, 26))
    with pytest.raises(RuntimeError, match="Include"):
        demo.checkbox_centre(strip)
    strip.paste(145, (79, 4, 97, 22))
    strip.paste(255, (83, 11, 93, 14))
    assert abs(demo.checkbox_centre(strip) - 88) <= 6


def test_narration_alignment(demo: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub synthesis and resampling to exercise frame rounding without any audio tools."""
    import shutil
    import wave

    def synthesise(command: list, **kwargs: object) -> None:
        folder = Path(command[command.index("-d") + 1])
        for i, _ in enumerate(SCENES):
            with wave.open(str(folder / f"{i}.wav"), "wb") as clip:
                clip.setparams((1, 2, 48000, 0, "NONE", ""))
                clip.writeframes(b"\x01\x00" * (7 * 48000 + 100))

    monkeypatch.setattr(demo, "WORK", tmp_path)
    monkeypatch.setattr(demo.subprocess, "run", synthesise)
    monkeypatch.setattr(demo, "duration", lambda path: 7.002)
    monkeypatch.setattr(demo, "ffmpeg", lambda *args: shutil.copyfile(args[1], args[-1]))
    scenes = demo.narrate("en_GB-alba-medium")
    assert scenes[0]["start"] == 0 and scenes[0]["end"] == 7.8
    with wave.open(str(tmp_path / "voice.wav")) as track:
        assert track.getnframes() == round(scenes[-1]["end"] * 48000)
        for scene in scenes:
            assert scene["start"] * demo.FPS == pytest.approx(round(scene["start"] * demo.FPS))
            track.setpos(round(scene["start"] * 48000))
            assert track.readframes(14400) == bytes(28800)
            assert track.readframes(1) == b"\x01\x00"
