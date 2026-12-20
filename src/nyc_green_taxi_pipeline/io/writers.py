from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import DataFrame

from nyc_green_taxi_pipeline.config.settings import DATAFRAME_WRITER_MODE


def write_green_taxi_trips(
    df: DataFrame, output_path: Path, mode: str = DATAFRAME_WRITER_MODE
) -> None:
    writer = df.write.mode(mode).partitionBy("pickup_year", "pickup_month")
    if mode != "overwrite":
        writer.parquet(str(output_path))
        return

    # Keep the previous local dataset intact until Spark has finished writing.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    backup = output_path.with_suffix(".previous")
    if backup.exists():
        raise FileExistsError(f"Resolve interrupted publication first: {backup}")
    with TemporaryDirectory(dir=output_path.parent) as temp:
        staged = Path(temp) / "silver"
        writer.parquet(str(staged))
        if not any(staged.glob("pickup_year=*/pickup_month=*/*.parquet")):
            raise ValueError("Refusing to publish empty silver dataset")
        if output_path.exists():
            output_path.rename(backup)
        try:
            staged.rename(output_path)
        except OSError:
            if backup.exists():
                backup.rename(output_path)
            raise
        if backup.exists():
            backup.rename(Path(temp) / "previous")
