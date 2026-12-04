from pyspark.sql import SparkSession

from nyc_green_taxi_pipeline.session.spark import get_spark


def test_get_spark_returns_configured_session(spark):
    assert isinstance(spark, SparkSession)
    assert spark.sparkContext.master == "local[*]"
    assert spark.conf.get("spark.sql.shuffle.partitions") == "8"
    assert spark.conf.get("spark.ui.enabled") == "false"
    assert spark.conf.get("spark.driver.memory") == "4g"


def test_get_spark_reuses_existing_session(spark):
    assert get_spark("another_app") is spark
