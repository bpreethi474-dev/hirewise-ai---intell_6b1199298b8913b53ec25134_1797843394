"""PDF (pypdf) and DOCX (python-docx) text extraction (Subtask 2.1.2).

Extracts selectable text only. OCR is explicitly out of scope and is never
silently invoked; empty or scanned documents return clear warnings/errors.
"""

from __future__ import annotations

import io
import logging
import zipfile
from dataclasses import dataclass, field
from typing import Iterator

from docx import Document
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader
from pypdf.errors import EmptyFileError, FileNotDecryptedError, PdfReadError

from .schemas import SupportedFileType
from .upload_handler import UploadValidationError

logger = logging.getLogger(__name__)

OCR_UNAVAILABLE_MESSAGE = (
    "No selectable text could be extracted from this PDF. "
    "Scanned or image-only resumes require OCR, which is not enabled."
)


@dataclass(frozen=True)
class ExtractedDocument:
    """Raw extracted text and non-PII metadata from a resume file."""

    file_type: SupportedFileType
    raw_text: str
    unit_count: int  # Page count for PDF, block/paragraph+table count for DOCX
    warnings: list[str] = field(default_factory=list)


def _extract_pdf_text(content: bytes) -> ExtractedDocument:
    warnings: list[str] = []
    try:
        reader = PdfReader(io.BytesIO(content))
    except EmptyFileError as exc:
        raise UploadValidationError(
            code="EMPTY_FILE",
            message="The PDF document is empty.",
        ) from exc
    except PdfReadError as exc:
        raise UploadValidationError(
            code="CORRUPT_FILE",
            message="The PDF document could not be read or appears corrupted.",
            details=[type(exc).__name__],
        ) from exc
    except Exception as exc:
        raise UploadValidationError(
            code="EXTRACTION_FAILED",
            message="Unexpected error while opening the PDF document.",
            details=[type(exc).__name__],
        ) from exc

    if reader.is_encrypted:
        try:
            decrypt_result = reader.decrypt("")
            if not decrypt_result:
                raise UploadValidationError(
                    code="ENCRYPTED_FILE",
                    message="The PDF document is password-protected and cannot be parsed.",
                )
        except UploadValidationError:
            raise
        except Exception as exc:
            raise UploadValidationError(
                code="ENCRYPTED_FILE",
                message="The PDF document is password-protected and cannot be parsed.",
                details=[type(exc).__name__],
            ) from exc

    page_texts: list[str] = []
    failed_pages = 0
    for page_index, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except FileNotDecryptedError as exc:
            raise UploadValidationError(
                code="ENCRYPTED_FILE",
                message="The PDF document is encrypted and cannot be extracted.",
            ) from exc
        except Exception:
            failed_pages += 1
            logger.warning("Failed to extract text from PDF page index %d", page_index)
            text = ""
        cleaned_page = text.strip()
        if cleaned_page:
            page_texts.append(cleaned_page)

    if failed_pages:
        warnings.append(f"partial_pdf_extraction:{failed_pages}_pages_unreadable")

    combined = "\n\n".join(page_texts).strip()
    if not combined:
        raise UploadValidationError(
            code="NO_EXTRACTABLE_TEXT",
            message=OCR_UNAVAILABLE_MESSAGE,
            details=["ocr_not_enabled"],
        )

    logger.info(
        "Extracted PDF document: pages=%d extracted_pages=%d chars=%d",
        len(reader.pages),
        len(page_texts),
        len(combined),
    )
    return ExtractedDocument(
        file_type="pdf",
        raw_text=combined,
        unit_count=len(reader.pages),
        warnings=warnings,
    )


def _iter_docx_body_blocks(doc: DocxDocument) -> Iterator[Paragraph | Table]:
    """Yield paragraphs and tables in visual document order."""
    parent_elm = doc.element.body
    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, doc)
        elif isinstance(child, CT_Tbl):
            yield Table(child, doc)


def _extract_docx_table_lines(table: Table) -> list[str]:
    """Extract table rows while deduplicating horizontally merged cells."""
    lines: list[str] = []
    for row in table.rows:
        seen_cell_ids: set[int] = set()
        cells: list[str] = []
        for cell in row.cells:
            cell_id = id(cell._tc)
            if cell_id in seen_cell_ids:
                continue
            seen_cell_ids.add(cell_id)
            text = " ".join(
                part.strip() for part in cell.text.splitlines() if part.strip()
            )
            if text:
                cells.append(text)
        if cells:
            lines.append(" | ".join(cells))
    return lines


def _extract_docx_header_lines(doc: DocxDocument) -> list[str]:
    """Capture contact details placed inside DOCX headers (deduplicated)."""
    header_lines: list[str] = []
    seen: set[str] = set()
    for section in doc.sections:
        header = section.header
        if header is None:
            continue
        for para in header.paragraphs:
            text = para.text.strip()
            if text and text not in seen:
                seen.add(text)
                header_lines.append(text)
    return header_lines


def _extract_docx_text(content: bytes) -> ExtractedDocument:
    warnings: list[str] = []
    try:
        doc = Document(io.BytesIO(content))
    except (PackageNotFoundError, zipfile.BadZipFile, ValueError, KeyError) as exc:
        raise UploadValidationError(
            code="CORRUPT_FILE",
            message="The DOCX document could not be read or appears corrupted.",
            details=[type(exc).__name__],
        ) from exc
    except Exception as exc:
        raise UploadValidationError(
            code="EXTRACTION_FAILED",
            message="Unexpected error while opening the DOCX document.",
            details=[type(exc).__name__],
        ) from exc

    blocks: list[str] = []
    header_lines = _extract_docx_header_lines(doc)
    if header_lines:
        blocks.extend(header_lines)

    unit_count = 0
    for block in _iter_docx_body_blocks(doc):
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if text:
                blocks.append(text)
                unit_count += 1
        elif isinstance(block, Table):
            table_lines = _extract_docx_table_lines(block)
            if table_lines:
                blocks.extend(table_lines)
                unit_count += 1

    combined = "\n".join(blocks).strip()
    if not combined:
        raise UploadValidationError(
            code="NO_EXTRACTABLE_TEXT",
            message="No readable text was found in the DOCX document.",
        )

    logger.info(
        "Extracted DOCX document: blocks=%d chars=%d",
        unit_count,
        len(combined),
    )
    return ExtractedDocument(
        file_type="docx",
        raw_text=combined,
        unit_count=unit_count,
        warnings=warnings,
    )


def extract_document_text(content: bytes, file_type: SupportedFileType) -> ExtractedDocument:
    """Dispatch text extraction to pypdf (PDF) or python-docx (DOCX)."""
    if file_type == "pdf":
        return _extract_pdf_text(content)
    if file_type == "docx":
        return _extract_docx_text(content)
    raise UploadValidationError(
        code="UNSUPPORTED_FILE_TYPE",
        message=f"Unsupported file type '{file_type}'.",
    )
