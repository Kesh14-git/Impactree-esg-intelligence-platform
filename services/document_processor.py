
import pymupdf
import pandas as pd
from docx import Document
from pathlib import Path


def extract_pdf(file_path):
    """Extract text from PDF with page references."""

    results = []

    pdf = pymupdf.open(file_path)

    for page_number, page in enumerate(pdf, start=1):
        text = page.get_text()

        if text.strip():
            results.append({
                "page": page_number,
                "content": text.strip()
            })

    pdf.close()

    return results


def extract_excel(file_path):
    """Extract data from all Excel sheets."""

    results = []

    sheets = pd.read_excel(
        file_path,
        sheet_name=None,
        header=None
    )

    for sheet_name, dataframe in sheets.items():
        dataframe = dataframe.fillna("")

        for row_number, row in dataframe.iterrows():
            values = [
                str(value).strip()
                for value in row.tolist()
                if str(value).strip()
            ]

            if values:
                results.append({
                    "sheet": sheet_name,
                    "row": row_number + 1,
                    "content": " | ".join(values)
                })

    return results


def extract_word(file_path):
    """Extract paragraphs and tables from Word documents."""

    results = []

    document = Document(file_path)

    for index, paragraph in enumerate(document.paragraphs, start=1):
        text = paragraph.text.strip()

        if text:
            results.append({
                "type": "paragraph",
                "reference": f"Paragraph {index}",
                "content": text
            })

    for table_number, table in enumerate(document.tables, start=1):
        for row_number, row in enumerate(table.rows, start=1):
            values = [
                cell.text.strip()
                for cell in row.cells
            ]

            if any(values):
                results.append({
                    "type": "table",
                    "reference": f"Table {table_number}, Row {row_number}",
                    "content": " | ".join(values)
                })

    return results


def extract_document(file_path):
    """Identify the file type and extract its contents."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = path.suffix.lower()

    if extension == ".pdf":
        extracted_data = extract_pdf(path)

    elif extension in [".xlsx", ".xls"]:
        extracted_data = extract_excel(path)

    elif extension == ".docx":
        extracted_data = extract_word(path)

    else:
        raise ValueError(
            "Unsupported file format. Upload PDF, XLSX or DOCX."
        )

    return {
        "filename": path.name,
        "file_type": extension,
        "total_sections": len(extracted_data),
        "extracted_data": extracted_data
    }
