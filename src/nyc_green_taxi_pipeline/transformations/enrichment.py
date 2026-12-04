from pyspark.sql import DataFrame


def join_dataframes(df1: DataFrame, df2: DataFrame) -> DataFrame:
    df1.createOrReplaceTempView("green_trips")
    df2.createOrReplaceTempView("zone_lookup")

    spark = df1.sparkSession

    result = spark.sql(
        """
        SELECT /*+ BROADCAST(pu, do) */
            t.*,
            pu.borough      AS pu_borough,
            pu.zone         AS pu_zone,
            pu.service_zone AS pu_service_zone,
            do.borough      AS do_borough,
            do.zone         AS do_zone,
            do.service_zone AS do_service_zone
        FROM green_trips AS t
        LEFT JOIN zone_lookup AS pu 
        ON t.pu_location_id = pu.location_id
        LEFT JOIN zone_lookup AS do 
        ON t.do_location_id = do.location_id;
        """
    )

    return result

