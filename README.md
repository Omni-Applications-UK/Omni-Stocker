# Omni-Stocker

A lightweight, mobile-friendly inventory and stock ledger system built with **Python**, **Flask**, and **SQLite**—designed for UK SMEs, trades, workshops, and independent retailers.

## Features

- **Real-Time Stock Dashboard:** View total SKUs, physical units on hand, total inventory valuation (`£`), and low-stock alerts at a glance.
- **Immutable Stock Movement Ledger:** Every stock addition (`IN`), sale/job allocation (`OUT`), and physical stocktake count (`ADJUST`) is recorded with a timestamp and reference number.
- **Low-Stock Thresholds & Filtering:** Automatically highlights items at or below their reorder level, with instant search and low-stock filtering.
- **LAN & Mobile Ready:** Runs cleanly over local Wi-Fi so staff can update stock from phones or tablets on the shop floor or in a van.

## Project Structure

```text
Omni-Stocker/
├── app.py              # Flask web server, routes, and atomic stock ledger logic
├── database.py         # SQLite connection helper and schema initialization
├── requirements.txt    # Python dependencies
├── stock.db            # SQLite database (auto-created on first run)
├── static/
│   └── style.css       # Responsive Flexbox stylesheet
└── templates/
    ├── base.html       # Shared layout and flash alert handling
    └── index.html      # Main inventory dashboard and forms