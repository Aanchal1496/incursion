"""Extract distinct corrigendum row references without retaining free text."""
import csv
import io
import json
from zipfile import ZipFile
from sqlalchemy import select
from . import db
from .clean import blank

PATH = db.ROOT / "data/build/amendments.json"


def references(data):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig", "replace")))
    header = next(reader)
    if "Corrigendum Title" not in header:
        return None
    indices = [header.index(k) for k in ("Corrigendum Title","Corrigendum Type") if k in header]
    seen = {}
    for n,row in enumerate(reader,2):
        key = tuple(" ".join(row[i].casefold().split()) if i < len(row) else "" for i in indices)
        if not blank(key[0]):
            seen.setdefault(key,[]).append(n)
    return list(seen.values())


def build():
    path = db.ROOT / "data/raw/assam_raw/raw_data_fy_2016_2022.zip"
    r = db.records.c
    with db.engine().connect() as conn, ZipFile(path) as archive:
        result = {tid: references(archive.read(name.split("/",1)[1]))
                  for tid,name in conn.execute(select(r.tender_id,r.file).where(r.source=="assam_raw"))}
    temp = PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(result),encoding="utf8")
    temp.replace(PATH)
    print(len(result), "files reviewed,",sum(v is not None for v in result.values()),"with a title column,",
          sum(len(group)-1 for v in result.values() if v for group in v),"duplicates collapsed")


if __name__ == "__main__":
    build()
