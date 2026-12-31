"""Tests for Chai Tables HTML scraper (including leap-year Adar I / Adar II and hdate Months)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest

HDATE_MONTH_NAMES = {
    "TISHREI",
    "MARCHESHVAN",
    "KISLEV",
    "TEVET",
    "SHVAT",
    "ADAR",
    "ADAR_I",
    "ADAR_II",
    "NISAN",
    "IYYAR",
    "SIVAN",
    "TAMMUZ",
    "AV",
    "ELUL",
}


def _load_scraper_module():
    """Load scraper.py without requiring a full Home Assistant runtime."""
    repo_root = Path(__file__).resolve().parents[1]
    pkg_dir = repo_root / "custom_components" / "chaitables"

    for name in (
        "aiohttp",
        "homeassistant",
        "homeassistant.core",
        "homeassistant.helpers",
        "homeassistant.helpers.aiohttp_client",
    ):
        if name not in sys.modules:
            sys.modules[name] = types.ModuleType(name)

    sys.modules["aiohttp"].ClientError = Exception
    sys.modules["homeassistant.core"].HomeAssistant = object
    sys.modules["homeassistant.helpers.aiohttp_client"].async_get_clientsession = lambda _hass: None

    cc_pkg = types.ModuleType("custom_components")
    cc_pkg.__path__ = [str(repo_root / "custom_components")]
    sys.modules.setdefault("custom_components", cc_pkg)

    ct_pkg = types.ModuleType("custom_components.chaitables")
    ct_pkg.__path__ = [str(pkg_dir)]
    sys.modules.setdefault("custom_components.chaitables", ct_pkg)

    const_spec = importlib.util.spec_from_file_location(
        "custom_components.chaitables.const", pkg_dir / "const.py"
    )
    const_mod = importlib.util.module_from_spec(const_spec)
    sys.modules["custom_components.chaitables.const"] = const_mod
    const_spec.loader.exec_module(const_mod)

    scraper_spec = importlib.util.spec_from_file_location(
        "custom_components.chaitables.scraper", pkg_dir / "scraper.py"
    )
    scraper_mod = importlib.util.module_from_spec(scraper_spec)
    sys.modules["custom_components.chaitables.scraper"] = scraper_mod
    scraper_spec.loader.exec_module(scraper_mod)
    return scraper_mod


scraper = _load_scraper_module()


def _build_table_html(headers: list[str], rows: int = 30) -> str:
    header_cells = "".join(f"<th>{h}</th>" for h in headers)
    body_rows = []
    for day in range(1, rows + 1):
        cells = f"<td>{day}</td>" + "".join(
            f"<td>06:{(day + idx) % 60:02d}:{(idx * 7) % 60:02d}</td>"
            for idx in range(len(headers))
        )
        body_rows.append(f"<tr>{cells}</tr>")
    return f"<html><body><table><tr><th>Day</th>{header_cells}</tr>{''.join(body_rows)}</table></body></html>"


class TestScraperLeapYear(unittest.TestCase):
    """Verify leap-year, regular-year, and hdate.Months header mapping."""

    def test_month_map_values_match_hdate_months(self) -> None:
        try:
            from hdate.hebrew_date import Months

            expected_names = {m.name for m in Months}
        except ImportError:
            expected_names = HDATE_MONTH_NAMES

        mapped_values = set(scraper.MONTH_MAP.values())
        self.assertEqual(mapped_values, expected_names)

    def test_english_leap_year_adar_i_and_adar_ii(self) -> None:
        headers = [
            "Tishrey", "Chesvan", "Kislev", "Teves", "Shvat",
            "Adar I", "Adar II", "Nisan", "Iyar", "Sivan", "Tamuz", "Av", "Elul",
        ]
        parsed = scraper.parse_chaitables_html(_build_table_html(headers))
        self.assertIn("ADAR_I", parsed)
        self.assertIn("ADAR_II", parsed)
        self.assertIn("IYYAR", parsed)
        self.assertNotIn("ADAR", parsed)
        self.assertNotIn("IYAR", parsed)
        self.assertEqual(parsed["ADAR_I"]["1"], "06:06:35")
        self.assertEqual(parsed["ADAR_II"]["1"], "06:07:42")

    def test_hebrew_leap_year_adar_i_and_adar_ii(self) -> None:
        headers = [
            "תשרי", "מרחשון", "כסלו", "טבת", "שבט",
            "אדר א", "אדר ב", "ניסן", "אייר", "סיון", "תמוז", "אב", "אלול",
        ]
        parsed = scraper.parse_chaitables_html(_build_table_html(headers))
        self.assertIn("ADAR_I", parsed)
        self.assertIn("ADAR_II", parsed)
        self.assertIn("IYYAR", parsed)
        self.assertNotIn("ADAR", parsed)
        self.assertEqual(len(parsed["ADAR_I"]), 30)
        self.assertEqual(len(parsed["ADAR_II"]), 30)

    def test_non_leap_year_adar(self) -> None:
        headers = [
            "Tishrey", "Chesvan", "Kislev", "Teves", "Shvat",
            "Adar", "Nisan", "Iyyar", "Sivan", "Tamuz", "Av", "Elul",
        ]
        parsed = scraper.parse_chaitables_html(_build_table_html(headers))
        self.assertIn("ADAR", parsed)
        self.assertIn("IYYAR", parsed)
        self.assertNotIn("ADAR_I", parsed)
        self.assertNotIn("ADAR_II", parsed)


if __name__ == "__main__":
    unittest.main()
