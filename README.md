# Chai Tables Zmanim for Home Assistant

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=binyaminyblatt&repository=ha-chaitables&category=integration)

A standalone Home Assistant custom integration that scrapes **Chai Tables** (`chaitables.com`) once per Hebrew year and caches visible sunrise (*Netz HaChama*) and visible sunset (*Shkia*) times **down to the second** for Eretz Yisroel (including Jerusalem neighborhoods/metro areas) and global cities.

## Features
- **Exact to the second (`HH:MM:SS`)** using Chai Tables' topographical horizon tables.
- **Yearly local cache** in Home Assistant `.storage` (only 1 request per Hebrew year per table type).
- **Today Sensors:** `sensor.chaitables_visible_sunrise` and `sensor.chaitables_visible_sunset` (`device_class: timestamp` with `formatted_time` attribute).
- **Forecast Service:** `chaitables.get_times` returns multi-day visible sunrise/sunset times for any date range.

## Installation (HACS)
1. Click the badge above or add `https://github.com/binyaminyblatt/ha-chaitables` as a **Custom repository** (Category: **Integration**) in HACS.
2. Install **Chai Tables Zmanim** and restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration → Chai Tables Zmanim**.
