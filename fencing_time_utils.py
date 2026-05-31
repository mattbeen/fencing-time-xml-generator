"""Shared date and filename helpers for Fencing Time converters."""

from __future__ import annotations

from datetime import date


def format_fencing_xml_date(value: date) -> str:
    """Format a date for Fencing Time XML fields (DD.MM.YYYY)."""
    return value.strftime("%d.%m.%Y")


def format_zip_date_suffix(value: date) -> str:
    """Format a date for ZIP filenames (YYYYMMDD)."""
    return value.strftime("%Y%m%d")


def build_zip_file_name(competition_date: date, *, kind: str = "events") -> str:
    return f"fencing_time_{kind}_{format_zip_date_suffix(competition_date)}.zip"
