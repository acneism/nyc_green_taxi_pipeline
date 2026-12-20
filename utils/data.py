import duckdb

con = duckdb.connect("../data/dev.duckdb", read_only=True)

con.sql("select * from mart_kpi_daily limit 10").show()
