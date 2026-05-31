"""Convert team competitor CSV rows into Fencing Time team event XML files."""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from fencing_time_convert import XmlHeaderConfig, format_birth, require_text


def format_team_id(value) -> str:
    if pd.isna(value):
        raise ValueError("missing id")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()

TEAM_COLUMN_ALIASES = {
    "short_title": "titre_court",
    "long_title": "titre_long",
    "event_short_title": "titre_court",
    "event_long_title": "titre_long",
    "team_country": "team_nation",
}

TEAM_REQUIRED_COLUMNS = (
    "event",
    "team_id",
    "team_name",
    "team_nation",
    "team_club",
    "titre_court",
    "titre_long",
    "sex",
    "id",
    "last_name",
    "first_name",
    "chn_name",
    "nation",
    "licence",
    "birth",
)


def normalize_team_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Map user-friendly CSV column names to internal field names."""
    normalized = df.copy()
    rename_map = {
        column: TEAM_COLUMN_ALIASES[column.strip().lower()]
        for column in normalized.columns
        if column.strip().lower() in TEAM_COLUMN_ALIASES
    }
    if rename_map:
        normalized = normalized.rename(columns=rename_map)
    return normalized


@dataclass
class TeamEventHeader:
    config: XmlHeaderConfig
    sex: str
    titre_court: str
    titre_long: str


def build_team_header_line(event_id: str, header: TeamEventHeader) -> str:
    config = header.config
    return (
        " <!DOCTYPE BaseCompetitionParEquipes>\n"
        f' <BaseCompetitionParEquipes Annee="{config.year}" Arme="{config.arme}" '
        f'Categorie="{config.categorie}" Championnat="{config.championnat}" '
        f'Continent="{config.continent}" Date="{config.date}" '
        f'DateFichierXML="{config.file_date}" Domaine="{config.domaine}" '
        f'Federation="{config.federation}" ID="{event_id}" Lieu="{config.lieu}" '
        f'Sexe="{header.sex}" TitreCourt="{header.titre_court}" '
        f'TitreLong="{header.titre_long}">\n'
    )


def manipulate_team_row(row: pd.Series) -> pd.Series:
    processed = row.copy()
    processed["id"] = format_team_id(row["id"])
    processed["licence"] = format_team_id(row["licence"])
    processed["birth"] = format_birth(row["birth"])
    require_text(row["event"], "event")
    require_text(row["team_id"], "team_id")
    require_text(row["team_name"], "team_name")
    require_text(row["team_nation"], "team_nation")
    require_text(row["team_club"], "team_club")
    require_text(row["titre_court"], "titre_court")
    require_text(row["titre_long"], "titre_long")
    require_text(row["sex"], "sex")
    require_text(row["last_name"], "last_name")
    require_text(row["first_name"], "first_name")
    require_text(row["chn_name"], "chn_name")
    require_text(row["nation"], "nation")
    processed["prenom"] = (
        require_text(row["first_name"], "first_name")
        + " "
        + require_text(row["chn_name"], "chn_name")
    )
    return processed


def process_team_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = normalize_team_columns(df)
    missing_columns = [column for column in TEAM_REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        raise ValueError(f"Input file is missing required columns: {', '.join(missing_columns)}")

    success_rows: list[pd.Series] = []
    error_rows: list[dict] = []

    for row_number, (_, row) in enumerate(df.iterrows(), start=1):
        try:
            success_rows.append(manipulate_team_row(row))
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


def build_equipe_xml(team_id: str, row: pd.Series) -> str:
    return """
    <Equipe ID="{team_id}" Nom="{team_name}" Nation="{team_nation}" Club="{team_club}" Classement="" Point=""/>
    """.format(
        team_id=team_id,
        team_name=row.team_name,
        team_nation=row.team_nation,
        team_club=row.team_club,
    )


def build_team_tireur_xml(row: pd.Series) -> str:
    return """
    <Tireur ID="{id}" Equipe="{team_id}" Nom="{last_name}" Prenom="{prenom}" Nation="{nation}" Licence="{licence}" Sexe="{sex}" DateNaissance="{birth}" Lateralite="" Club="{club}" Classement="" Point=""/>
    """.format(
        id=row.id,
        team_id=row.team_id,
        last_name=row.last_name,
        prenom=row.prenom,
        nation=row.nation,
        licence=row.licence,
        sex=row.sex,
        birth=row.birth,
        club=row.team_club,
    )


TEAM_XML_FOOTER = "</Tireurs> \n<Arbitres/> \n</BaseCompetitionParEquipes>"


def build_team_event_xml(event_id: str, event_df: pd.DataFrame, header_config: XmlHeaderConfig) -> str:
    first_row = event_df.iloc[0]
    header = TeamEventHeader(
        config=header_config,
        sex=str(first_row.sex),
        titre_court=str(first_row.titre_court),
        titre_long=str(first_row.titre_long),
    )
    team_ids = event_df["team_id"].dropna().unique().tolist()
    equipes = "".join(
        build_equipe_xml(str(team_id), event_df.loc[event_df["team_id"] == team_id].iloc[0])
        for team_id in team_ids
    )
    tireurs = "".join(event_df.apply(build_team_tireur_xml, axis=1))
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f"{build_team_header_line(event_id, header)}"
        f" <Equipes>\n"
        f"\n"
        f"{equipes}"
        f"</Equipes> \n"
        f" <Tireurs>\n"
        f"\n"
        f"{tireurs}"
        f"{TEAM_XML_FOOTER}"
    )


def write_team_event_xml(
    event_id: str,
    event_df: pd.DataFrame,
    output_dir: Path,
    header_config: XmlHeaderConfig,
) -> None:
    content = build_team_event_xml(event_id, event_df, header_config)
    output_path = output_dir / f"{event_id}.xml"
    output_path.write_text(content, encoding="utf-8")


def create_xml_zip(output_dir: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for xml_path in sorted(output_dir.glob("*.xml")):
            archive.write(xml_path, arcname=xml_path.name)
    return buffer.getvalue()
