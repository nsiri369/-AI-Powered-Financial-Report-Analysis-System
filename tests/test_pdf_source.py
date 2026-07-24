from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app_utils import resolve_pdf_source


def test_uploaded_file_takes_priority_over_default():
    assert resolve_pdf_source("uploads/abc.pdf", "financial_index") == "uploads/abc.pdf"


def test_defaults_to_existing_index_when_no_upload():
    assert resolve_pdf_source(None, "financial_index") == "financial_index"
