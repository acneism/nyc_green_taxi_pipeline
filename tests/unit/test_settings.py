from nyc_green_taxi_pipeline.config import settings


def test_root_dir_points_to_project_root():
    assert (settings.ROOT_DIR / "pyproject.toml").is_file()


def test_data_directories_are_inside_project_root():
    assert settings.RAW_DIR == settings.ROOT_DIR / "data" / "raw"
    assert settings.SILVER_DIR == settings.ROOT_DIR / "data" / "silver"


def test_writer_mode_is_overwrite():
    assert settings.DATAFRAME_WRITER_MODE == "overwrite"
