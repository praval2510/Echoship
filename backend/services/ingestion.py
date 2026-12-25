"""Bounded in-memory readers for schema definitions, crosswalks and source previews."""

import csv
import io
import zipfile
from itertools import islice
from pathlib import Path

from fastapi import HTTPException, UploadFile

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
MAX_COLS = 200


def read_upload(file: UploadFile):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Maximum file size is 5 MiB")
    if not data:
        raise HTTPException(422, "File is empty")
    return data, Path(file.filename or "").suffix.lower()


def _spreadsheet(data, ext):
    if ext == ".xlsx":
        import openpyxl

        stream = io.BytesIO(data)
        with zipfile.ZipFile(stream) as archive:
            if len(archive.infolist()) > 500 or sum(x.file_size for x in archive.infolist()) > 32 * 1024**2:
                raise HTTPException(413, "Expanded workbook exceeds limits")
        book = openpyxl.load_workbook(stream, read_only=True, data_only=True, keep_links=False)
        try:
            sheet = book.worksheets[0]
            if (sheet.max_column or 0) > MAX_COLS or (sheet.max_row or 0) > MAX_ROWS + 1:
                raise HTTPException(413, "Workbook exceeds dimension limits")
            yield from sheet.iter_rows(values_only=True)
        finally:
            book.close()
    else:
        import xlrd

        book = xlrd.open_workbook(file_contents=data, on_demand=True)
        try:
            sheet = book.sheet_by_index(0)
            if sheet.ncols > MAX_COLS or sheet.nrows > MAX_ROWS + 1:
                raise HTTPException(413, "Workbook exceeds dimension limits")
            for i in range(sheet.nrows):
                yield sheet.row_values(i)
        finally:
            book.release_resources()


def table(data, ext, *, preview=False):
    if ext not in {".csv", ".xlsx", ".xls"}:
        raise HTTPException(422, "Choose a CSV, XLSX or XLS file")
    try:
        reader = (
            csv.reader(io.TextIOWrapper(io.BytesIO(data), encoding="utf-8-sig", newline=""), strict=True)
            if ext == ".csv"
            else _spreadsheet(data, ext)
        )
        rows = []
        for row in islice(reader, 51 if preview else MAX_ROWS + 2):
            if len(row) > MAX_COLS or len(rows) > MAX_ROWS:
                raise HTTPException(413, "Limit is 200 columns and 5,000 imported records")
            cells = [str(v) if v is not None else "" for v in row]
            if not rows and (not cells or any(not v.strip() or len(v) > 200 for v in cells)):
                raise HTTPException(422, "Supply nonempty headers of at most 200 characters")
            if rows and not any(v.strip() for v in cells):
                continue
            if rows and len(cells) != len(rows[0]):
                raise HTTPException(422, f"Wrong column count on row {len(rows) + 1}")
            rows.append(cells)
        if not rows:
            raise HTTPException(422, "Missing header row")
        return rows[0], rows[1:]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, "Cannot parse file. Use UTF-8 CSV or a valid Excel workbook.") from exc


def records(data, ext):
    headers, rows = table(data, ext)
    keys = [h.strip().casefold().replace(" ", "_") for h in headers]
    if len(set(keys)) != len(keys):
        raise HTTPException(422, "Duplicate metadata headers")
    return [dict(zip(keys, row, strict=True)) for row in rows]
