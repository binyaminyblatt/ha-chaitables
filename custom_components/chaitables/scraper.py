"""Chai Tables HTML scraper and parser (zero external dependencies)."""

from __future__ import annotations

from html.parser import HTMLParser
import logging
import re

from aiohttp import ClientError

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import MODE_COORDS

_LOGGER = logging.getLogger(__name__)

CHAI_URL = "https://chaitables.com/cgi-bin/ChaiTables.cgi/"

MONTH_MAP = {
    "Tishrey": "TISHREI", "Chesvan": "MARCHESHVAN", "Kislev": "KISLEV",
    "Teves": "TEVET", "Shvat": "SHVAT", "Adar": "ADAR",
    "Adar I": "ADAR_I", "Adar II": "ADAR_II", "Nisan": "NISAN",
    "Iyar": "IYYAR", "Iyyar": "IYYAR", "Sivan": "SIVAN",
    "Tamuz": "TAMMUZ", "Av": "AV", "Elul": "ELUL",
    "תשרי": "TISHREI", "מרחשון": "MARCHESHVAN", "חשוון": "MARCHESHVAN",
    "כסלו": "KISLEV", "טבת": "TEVET", "שבט": "SHVAT", "אדר": "ADAR",
    "אדר א": "ADAR_I", "אדר ב": "ADAR_II", "ניסן": "NISAN",
    "אייר": "IYYAR", "סיון": "SIVAN", "סיוון": "SIVAN",
    "תמוז": "TAMMUZ", "אב": "AV", "אלול": "ELUL",
}
SORTED_MONTH_ITEMS = sorted(MONTH_MAP.items(), key=lambda kv: len(kv[0]), reverse=True)

TIME_RE = re.compile(r"^\d{1,2}:\d{2}(?::\d{2})?$")


class _TableParser(HTMLParser):
    """Extract HTML tables as lists of rows of cell strings."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._in_table = False
        self._in_row = False
        self._in_cell = False
        self._cur_table: list[list[str]] = []
        self._cur_row: list[str] = []
        self._cur_cell: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "table":
            self._in_table = True
            self._cur_table = []
        elif t == "tr" and self._in_table:
            self._in_row = True
            self._cur_row = []
        elif t in ("td", "th") and self._in_row:
            self._in_cell = True
            self._cur_cell = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("td", "th") and self._in_cell:
            self._in_cell = False
            self._cur_row.append("".join(self._cur_cell).strip())
        elif t == "tr" and self._in_row:
            self._in_row = False
            if self._cur_row:
                self._cur_table.append(self._cur_row)
        elif t == "table" and self._in_table:
            self._in_table = False
            if self._cur_table:
                self.tables.append(self._cur_table)

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cur_cell.append(data)


def _match_month_header(cell: str) -> str | None:
    """Match a table header cell to a canonical month key, checking exact/longest labels first."""
    clean = cell.replace('"', "").replace("'", "").strip()
    for label, month_key in SORTED_MONTH_ITEMS:
        if label == clean:
            return month_key
    for label, month_key in SORTED_MONTH_ITEMS:
        if label in clean:
            return month_key
    return None


def parse_chaitables_html(html_text: str) -> dict[str, dict[str, str]]:
    """Parse a Chai Tables HTML page into {MONTH_KEY: {day_str: HH:MM:SS}}."""
    parser = _TableParser()
    parser.feed(html_text)

    for table in parser.tables:
        col_to_month: dict[int, str] = {}
        start_row = 0

        for r_idx, row in enumerate(table):
            for c_idx, cell in enumerate(row):
                month_key = _match_month_header(cell)
                if month_key is not None:
                    col_to_month[c_idx] = month_key
            if len(col_to_month) >= 6:
                start_row = r_idx + 1
                break

        if not col_to_month:
            continue

        parsed: dict[str, dict[str, str]] = {m: {} for m in col_to_month.values()}
        for day_offset, row in enumerate(table[start_row:], start=1):
            if len(row) < 3:
                continue
            day_num = int(row[0]) if row[0].isdigit() else day_offset
            if not (1 <= day_num <= 30):
                continue
            for c_idx, month_key in col_to_month.items():
                if c_idx >= len(row):
                    continue
                val = row[c_idx].strip()
                if TIME_RE.match(val):
                    parts = val.split(":")
                    hh = parts[0].zfill(2)
                    mm = parts[1].zfill(2)
                    ss = parts[2].zfill(2) if len(parts) == 3 else "00"
                    parsed[month_key][str(day_num)] = f"{hh}:{mm}:{ss}"

        if sum(len(v) for v in parsed.values()) > 200:
            return parsed

    return {}


def build_chaitables_params(
    *,
    hebrew_year: int,
    cgi_type: str,
    mode: str,
    country: str,
    metro_area: str,
    table_type: str,
    city_group: str,
    neighborhood_id: str,
    search_radius: str,
    latitude: float,
    longitude: float,
    elevation: float,
    timezone_offset: float,
    round_second: str,
    add_cushion: str,
    dst: bool,
) -> dict[str, str]:
    """Build ChaiTables CGI query parameters for Metro Area/Neighborhood or Worldwide Coordinates."""
    base: dict[str, str] = {
        "cgi_types": cgi_type,
        "cgi_RoundSecond": round_second,
        "cgi_AddCushion": add_cushion,
        "cgi_24hr": "ON",
        "cgi_DST": "ON" if dst else "OFF",
        "cgi_typezman": "-1",
        "cgi_yrheb": str(hebrew_year),
        "cgi_optionheb": "1",
        "cgi_UserNumber": "295698",
        "cgi_Language": "English",
        "cgi_AllowShaving": "OFF",
    }
    if mode == MODE_COORDS:
        chai_lon = -float(longitude)
        return {
            **base,
            "cgi_TableType": "Astr",
            "cgi_country": "Astro",
            "cgi_DTMs": "2",
            "cgi_ignoretiles": "ON",
            "cgi_exactcoord": "ON",
            "cgi_eroslatitude": str(latitude),
            "cgi_eroslongitude": str(chai_lon),
            "cgi_eroshgt": str(elevation),
            "cgi_erosaprn": "0.5",
            "cgi_erosdiflat": "1",
            "cgi_erosdiflon": "1",
            "cgi_geotz": str(timezone_offset),
            "cgi_MetroArea": "",
        }
    return {
        **base,
        "cgi_TableType": table_type,
        "cgi_country": country,
        "cgi_USAcities1": city_group,
        "cgi_USAcities2": neighborhood_id,
        "cgi_searchradius": search_radius,
        "cgi_Placename": "?",
        "cgi_eroslatitude": "0.0",
        "cgi_eroslongitude": "0.0",
        "cgi_eroshgt": "0.0",
        "cgi_geotz": "2",
        "cgi_exactcoord": "OFF",
        "cgi_MetroArea": metro_area,
    }


async def async_fetch_year_table(
    hass: HomeAssistant,
    *,
    hebrew_year: int,
    cgi_type: str,
    mode: str,
    country: str,
    metro_area: str,
    table_type: str,
    city_group: str,
    neighborhood_id: str,
    search_radius: str,
    latitude: float,
    longitude: float,
    elevation: float,
    timezone_offset: float,
    round_second: str,
    add_cushion: str,
    dst: bool,
) -> dict[str, dict[str, str]]:
    """Fetch and parse one Hebrew year's Chai Tables grid over HTTPS."""
    session = async_get_clientsession(hass)
    params = build_chaitables_params(
        hebrew_year=hebrew_year,
        cgi_type=cgi_type,
        mode=mode,
        country=country,
        metro_area=metro_area,
        table_type=table_type,
        city_group=city_group,
        neighborhood_id=neighborhood_id,
        search_radius=search_radius,
        latitude=latitude,
        longitude=longitude,
        elevation=elevation,
        timezone_offset=timezone_offset,
        round_second=round_second,
        add_cushion=add_cushion,
        dst=dst,
    )
    headers = {"User-Agent": "Mozilla/5.0 (compatible; HomeAssistant-ChaiTables/1.1)"}

    try:
        async with session.get(CHAI_URL, params=params, headers=headers, timeout=45) as resp:
            resp.raise_for_status()
            text = await resp.text(errors="replace")
            parsed = await hass.async_add_executor_job(parse_chaitables_html, text)
            if parsed:
                return parsed
    except (ClientError, TimeoutError, ValueError) as err:
        _LOGGER.warning("Unable to fetch ChaiTables year %s (type=%s): %s", hebrew_year, cgi_type, err)

    return {}
