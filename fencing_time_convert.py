#!/usr/bin/env python3
"""Convert competitor list (CSV/Excel) to Fencing Time XML files."""

from __future__ import annotations

import argparse
import io
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from fencing_time_utils import build_zip_file_name, format_fencing_xml_date, format_zip_date_suffix

REQUIRED_COLUMNS = (
    "id",
    "first_name",
    "chn_name",
    "last_name",
    "sex",
    "club",
    "birth",
    "event",
)

XML_FOOTER = "</Tireurs> \n<Arbitres/> \n</BaseCompetitionIndividuelle>"


@dataclass
class XmlHeaderConfig:
    year: str = "2022"
    date: str = "11.12.2022"
    file_date: str = "06.12.2022"
    arme: str = "F"
    categorie: str = "C"
    championnat: str = "HKG"
    continent: str = "as"
    domaine: str = "Z"
    federation: str = "HKG"
    lieu: str = "Hong Kong"


__all__ = [
    "REQUIRED_COLUMNS",
    "XmlHeaderConfig",
    "build_xml_header",
    "build_zip_file_name",
    "convert_row",
    "create_xml_zip",
    "format_fencing_xml_date",
    "format_zip_date_suffix",
    "manipulate_row",
    "process_rows",
    "read_competitor_file",
    "write_event_xml",
    "write_xml_files",
]


def build_xml_header(config: XmlHeaderConfig, event_id: str, sex: str) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        " <!DOCTYPE BaseCompetitionIndividuelle>\n"
        f' <BaseCompetitionIndividuelle Annee="{config.year}" Arme="{config.arme}" '
        f'Categorie="{config.categorie}" Championnat="{config.championnat}" '
        f'Continent="{config.continent}" Date="{config.date}" '
        f'DateFichierXML="{config.file_date}" Domaine="{config.domaine}" '
        f'Federation="{config.federation}" ID="{event_id}" Lieu="{config.lieu}" '
        f'Sexe="{sex}" TitreCourt="" TitreLong="">\n'
        " <Tireurs>\n"
    )


def read_competitor_file(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    raise ValueError(f"Unsupported input format: {path.suffix}")


def format_id(value) -> str:
    if pd.isna(value):
        raise ValueError("missing id")
    return "{0:0>5}".format(str(value))


def format_birth(value) -> str:
    if pd.isna(value) or str(value).strip() == "":
        raise ValueError("missing birth date")

    birth = pd.to_datetime(value, dayfirst=True, errors="coerce")
    if pd.isna(birth):
        raise ValueError(f"invalid birth date: {value!r}")

    return birth.strftime("%d.%m.%Y")


def require_text(value, field_name: str) -> str:
    if pd.isna(value) or str(value).strip() == "":
        raise ValueError(f"missing {field_name}")
    return str(value)


def manipulate_row(row: pd.Series) -> pd.Series:
    """Apply the notebook's manipulate_excel transformations to one row."""
    processed = row.copy()
    processed["id"] = format_id(row["id"])
    processed["birth"] = format_birth(row["birth"])
    processed["second_name"] = (
        require_text(row["first_name"], "first_name")
        + " "
        + require_text(row["chn_name"], "chn_name")
    )
    require_text(row["last_name"], "last_name")
    require_text(row["sex"], "sex")
    require_text(row["club"], "club")
    require_text(row["event"], "event")
    return processed


def convert_row(row: pd.Series) -> str:
    return """
    <Tireur ID="{id}" Nom="{last_name}" Prenom="{second_name}" Nation="HKG" Licence="{id}" Sexe="{sex}" DateNaissance="{birth}" Lateralite="" Club="{club}" Classement="" Point=""/>
    """.format(
        id=row.id,
        last_name=row.last_name,
        second_name=row.second_name,
        sex=row.sex,
        birth=row.birth,
        club=row.club,
    )


def process_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        raise ValueError(f"Input file is missing required columns: {', '.join(missing_columns)}")

    success_rows: list[pd.Series] = []
    error_rows: list[dict] = []

    for row_number, (_, row) in enumerate(df.iterrows(), start=1):
        try:
            success_rows.append(manipulate_row(row))
        except Exception as exc:
            error_rows.append(
                {
                    "row_number": row_number,
                    "error": str(exc),
                    **row.to_dict(),
                }
            )

    success_df = pd.DataFrame(success_rows) if success_rows else pd.DataFrame(columns=df.columns)
    error_df = pd.DataFrame(error_rows)
    return success_df, error_df


def write_event_xml(
    event_id: str,
    event_df: pd.DataFrame,
    output_dir: Path,
    header_config: XmlHeaderConfig,
) -> None:
    header = build_xml_header(
        header_config,
        event_id,
        event_df["sex"].unique().tolist()[0],
    )
    body = "".join(event_df.apply(convert_row, axis=1))
    content = header + body[:-4] + XML_FOOTER

    output_path = output_dir / f"{event_id}.xml"
    output_path.write_text(content, encoding="utf-8")


def write_xml_files(
    success_df: pd.DataFrame,
    output_dir: Path,
    header_config: XmlHeaderConfig,
) -> list[str]:
    if success_df.empty:
        return []

    output_dir.mkdir(parents=True, exist_ok=True)
    created_events: list[str] = []

    for event_id in success_df["event"].dropna().unique().tolist():
        event_df = success_df.loc[success_df["event"] == event_id]
        write_event_xml(event_id, event_df, output_dir, header_config)
        created_events.append(str(event_id))

    return created_events


def create_xml_zip(output_dir: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for xml_path in sorted(output_dir.glob("*.xml")):
            archive.write(xml_path, arcname=xml_path.name)
    return buffer.getvalue()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert competitor list rows into Fencing Time XML files."
    )
    parser.add_argument(
        "input_file",
        nargs="?",
        default="competitor_list_20241208.csv",
        help="CSV or Excel competitor list",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default=".",
        help="Directory for generated XML files",
    )
    parser.add_argument(
        "--errors-file",
        default="competitor_errors.csv",
        help="CSV file for rows that failed processing",
    )
    parser.add_argument("--year", default="2022")
    parser.add_argument("--date", default="11.12.2022")
    parser.add_argument("--file-date", default="06.12.2022")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path = Path(args.input_file)
    output_dir = Path(args.output_dir)
    errors_path = Path(args.errors_file)

    if not input_path.exists():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 1

    df = read_competitor_file(input_path)
    success_df, error_df = process_rows(df)

    header_config = XmlHeaderConfig(
        year=args.year,
        date=args.date,
        file_date=args.file_date,
    )
    write_xml_files(success_df, output_dir, header_config)

    if not error_df.empty:
        error_df.to_csv(errors_path, index=False)
        print(f"Wrote {len(error_df)} error row(s) to {errors_path}", file=sys.stderr)
        print(error_df[["row_number", "error", "id", "full_name", "event"]].to_string(index=False))
        return 1

    print(f"Processed {len(success_df)} row(s) successfully.")
    print(f"Wrote XML files to {output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
