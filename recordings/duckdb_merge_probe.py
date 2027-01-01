"""The MERGE probe that recordings/duckdb.py runs inside each DuckDB environment. Prints one JSON object.

Two shapes. In `repeated`, one target row matches two source rows, and the ON condition is not unique. In `unique`,
each target row matches one source row (the control). The probe never prints which source row won: the result
depends on the table's shape, so only the error text and the count of matching rows are recorded.
"""
import json

import duckdb

MERGE = ("MERGE INTO target USING src ON target.id = src.id "
         "WHEN MATCHED THEN UPDATE SET v = src.v "
         "WHEN NOT MATCHED THEN INSERT (id, v) VALUES (src.id, src.v)")

SHAPES = {
    "repeated": [(1, "first"), (1, "second"), (3, "new")],
    "unique": [(1, "first"), (3, "new")],
}


def run(source_rows):
    con = duckdb.connect(":memory:")
    con.execute("CREATE TABLE target(id INTEGER, v VARCHAR)")
    con.execute("INSERT INTO target VALUES (1, 'old'), (2, 'keep')")
    con.execute("CREATE TABLE src(id INTEGER, v VARCHAR)")
    con.executemany("INSERT INTO src VALUES (?, ?)", source_rows)
    try:
        returned = con.execute(MERGE).fetchall()
    except duckdb.Error as error:
        return {"error": type(error).__name__, "message": str(error).splitlines()[0]}
    return {"error": None, "returned": returned[0][0], "target_rows": con.execute("SELECT count(*) FROM target").fetchone()[0]}


print(json.dumps({"duckdb": duckdb.__version__,
                  "shapes": {name: run(rows) for name, rows in sorted(SHAPES.items())}}, sort_keys=True))
