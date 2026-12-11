import duckdb

with duckdb.connect("starbucks.duckdb") as con:
    # 1) 빈 테이블 생성
    con.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY,
            title VARCHAR,
            created_at DATE
        )
    """)

    # 2) CSV 파일을 바로 테이블로 적재
    con.execute("""
        CREATE OR REPLACE TABLE starbucks_comps AS
        SELECT * FROM read_csv_auto('starbucks_quarterly_comps.csv')
    """)