from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def date_columns(df: DataFrame) -> DataFrame:
    return df.withColumn("pickup_year", F.year("lpep_pickup_datetime")).withColumn(
        "pickup_month", F.month("lpep_pickup_datetime")
    )
