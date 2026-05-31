"""Team event converter page."""

from __future__ import annotations

import streamlit as st

import fencing_time_convert as converter
import fencing_time_team_convert as team_converter
import fencing_time_utils as utils
import streamlit_shared as shared

PREFIX = "team"


def main() -> None:
    shared.init_page_state(PREFIX)

    st.caption(
        "Upload a team CSV with one row per fencer, edit values in the preview table if needed, "
        "then generate team event XML files."
    )

    metadata = shared.render_metadata_form(
        include_xml_file_date=True,
        include_advanced_fields=True,
        default_categorie="S",
    )
    has_upload = shared.render_upload_preview(
        PREFIX,
        upload_title="Upload team list",
        required_columns_caption=(
            "Required CSV columns: event, team_id, team_name, team_country, team_club, "
            "short_title, long_title, sex, id, last_name, first_name, chn_name, nation, "
            "licence, birth"
        ),
        sample_csv_path=shared.SAMPLE_TEAM_CSV,
        normalize_df=team_converter.normalize_team_columns,
    )

    header_config = converter.XmlHeaderConfig(
        year=metadata.year,
        date=utils.format_fencing_xml_date(metadata.competition_date),
        file_date=utils.format_fencing_xml_date(metadata.xml_file_date or metadata.competition_date),
        arme=metadata.arme,
        categorie=metadata.categorie,
        championnat=metadata.championnat,
        continent=metadata.continent,
        domaine=metadata.domaine,
        federation=metadata.federation,
        lieu=metadata.lieu,
    )

    def write_event_xml(event_id: str, event_df, output_dir) -> None:
        team_converter.write_team_event_xml(event_id, event_df, output_dir, header_config)

    shared.run_generation(
        PREFIX,
        has_upload=has_upload,
        competition_date=metadata.competition_date,
        zip_kind="team_events",
        process_rows=team_converter.process_team_rows,
        write_event_xml=write_event_xml,
        competitor_label="row",
    )
    shared.render_validation_errors(
        PREFIX,
        ["row_number", "error", "team_id", "id", "last_name", "event"],
    )
    shared.render_download(PREFIX)


main()
