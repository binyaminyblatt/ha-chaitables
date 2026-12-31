<p align="center">
  <img src="custom_components/chaitables/brand/icon.png" alt="Chai Tables Zmanim" width="160" />
</p>

<h1 align="center">Chai Tables Zmanim for Home Assistant</h1>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=binyaminyblatt&repository=ha-chaitables&category=integration">
    <img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open a repository inside the Home Assistant Community Store." />
  </a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=chaitables">
    <img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Open your Home Assistant instance and start setting up a new integration." />
  </a>
</p>

A standalone Home Assistant custom integration that fetches and caches **Chai Tables** (`chaitables.com`) visible, *mishor*, and astronomical sunrise and sunset times **down to the second**—for **34 countries/metro areas** (including Jerusalem's topographical horizon) as well as **any coordinates worldwide**.

---

## One-Click Installation

1. Click **Open HACS Repository** above (or add `https://github.com/binyaminyblatt/ha-chaitables` as a **Custom repository** → **Integration** in HACS).
2. Click **Download** on **Chai Tables Zmanim**, then restart Home Assistant.
3. Click **Add Integration** above (or go to **Settings → Devices & Services → Add Integration → Chai Tables Zmanim**).

---

## Features

- **Exact to the Second (`HH:MM:SS`):** Supports Chai Tables' `-1` (default), `1s`, `5s`, `10s`, `15s`, `30s`, and `60s` rounding modes.
- **Two Calculation Modes:**
  - **Metro Area Mode:** Supports all 34 Chai Tables countries/regions (`Israel`, `Eretz Yisroel`, `USA`, `Canada`, `England`, etc.) with **6 sensors**: Visible Sunrise, Visible Sunset, Mishor Sunrise, Mishor Sunset, Astronomical Sunrise, and Astronomical Sunset.
  - **Worldwide Coordinates Mode:** Auto-fills from your Home Assistant `latitude`, `longitude`, `elevation`, and `time_zone` (automatically converting longitude sign for Chai Tables) with **4 sensors**: Mishor & Astronomical Sunrise/Sunset anywhere on Earth.
- **Gentle Yearly Caching + 60-Day Proactive Prefetch:**
  - Fetches an entire Hebrew year in a single request and caches it persistently in Home Assistant `.storage`.
  - Automatically prefetches the next Hebrew year **60 days before Rosh Hashanah** and prunes old years.
- **Future Forecast Service (`chaitables.get_times`):** Returns multi-day sunrise/sunset times for any `start_date` and `days` (`1–60`).

---

## Tzedakah-ware

This project is licensed under the **MIT License** (see `LICENSE`) — free to use, modify, and share with no obligations. That said, Chai Tables Zmanim is **tzedakah-ware**: if you enjoy using this integration, please consider giving some amount of money to *tzedakah* (charity).
