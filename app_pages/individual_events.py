"""Individual event converter page."""

from __future__ import annotations

import streamlit as st

import fencing_time_convert as converter
import fencing_time_utils as utils
import streamlit_shared as shared

PREFIX = "individual"


def main() -> None:
    shared.init_page_state(PREFIX)

    st.caption(
        "Upload a competitor CSV, edit values in the preview table if needed, "
        "then generate individual event XML files."
    )

    metadata = shared.render_metadata_form(
        include_xml_file_date=True,
        include_advanced_fields=True,
        default_categorie="C",
    )
    has_upload = shared.render_upload_preview(
        PREFIX,
        upload_title="Upload competitor list",
        required_columns_caption=(
            "Required CSV columns: id, first_name, chn_name, last_name, sex, club, birth, event"
        ),
        sample_csv_path=shared.SAMPLE_INDIVIDUAL_CSV,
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
        converter.write_event_xml(event_id, event_df, output_dir, header_config)

    shared.run_generation(
        PREFIX,
        has_upload=has_upload,
        competition_date=metadata.competition_date,
        zip_kind="events",
        process_rows=converter.process_rows,
        write_event_xml=write_event_xml,
        competitor_label="competitor",
    )
    shared.render_validation_errors(
        PREFIX,
        ["row_number", "error", "id", "full_name", "event"],
    )
    shared.render_download(PREFIX)


main()
