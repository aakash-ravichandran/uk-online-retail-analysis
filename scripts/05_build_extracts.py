"""Turn the chart-ready CSVs into Tableau extract files (.hyper), one per chart.
Tableau Public only publishes workbooks whose data is in extracts."""
from pathlib import Path
import datetime as dt

import pandas as pd
from tableauhyperapi import (HyperProcess, Telemetry, Connection, CreateMode, TableDefinition,
                             SqlType, TableName, Inserter)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "outputs" / "dashboard"
OUT = ROOT / "tableau" / "extracts"
TYPES = {"real": SqlType.double(), "integer": SqlType.big_int(),
         "string": SqlType.text(), "date": SqlType.date()}

from importlib.util import spec_from_file_location, module_from_spec
spec = spec_from_file_location("wb", ROOT / "scripts" / "04_build_tableau_workbook.py")
wb = module_from_spec(spec); spec.loader.exec_module(wb)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hyper:
        for name, cols in wb.SOURCES.items():
            df = pd.read_csv(SRC / f"{name}.csv")
            path = OUT / f"{name}.hyper"
            with Connection(hyper.endpoint, path, CreateMode.CREATE_AND_REPLACE) as con:
                con.catalog.create_schema("Extract")
                table = TableDefinition(TableName("Extract", "Extract"),
                                        [TableDefinition.Column(c, TYPES[t]) for c, t, _, _ in cols])
                con.catalog.create_table(table)
                rows = []
                for rec in df.itertuples(index=False):
                    row = []
                    for (c, t, _, _), v in zip(cols, rec):
                        if t == "date": v = dt.date.fromisoformat(str(v))
                        elif t == "integer": v = int(v)
                        elif t == "real": v = float(v)
                        row.append(v)
                    rows.append(row)
                with Inserter(con, table) as ins:
                    ins.add_rows(rows); ins.execute()
            print(path.name, len(rows), "rows")


if __name__ == "__main__":
    main()
