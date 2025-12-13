# app/ingestion/parse_documents.py
import os
import re
import csv
import json
import html
import tempfile
import tarfile
import zipfile
from pathlib import Path
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.utils.progress import tqdm

# Optional libs — handled gracefully
try:
    from PyPDF2 import PdfReader
    PDF_OK = True
except:
    PDF_OK = False

try:
    import docx
    DOCX_OK = True
except:
    DOCX_OK = False

try:
    import pptx
    PPTX_OK = True
except:
    PPTX_OK = False

try:
    import yaml
    YAML_OK = True
except:
    YAML_OK = False

try:
    import xlrd
    XLS_OK = True
except:
    XLS_OK = False

try:
    import openpyxl
    XLSX_OK = True
except:
    XLSX_OK = False

try:
    from odf import text as odf_text, teletype
    from odf.opendocument import load as odf_load
    ODF_OK = True
except:
    ODF_OK = False

try:
    from ebooklib import epub
    EPUB_OK = True
except:
    EPUB_OK = False

try:
    import py7zr
    SEVENZ_OK = True
except:
    SEVENZ_OK = False

try:
    import pytesseract
    from PIL import Image
    OCR_OK = True
except:
    OCR_OK = False

# Basic readers
def read_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")

def read_html(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    raw = html.unescape(raw)
    return re.sub(r"<[^>]+>", " ", raw)

def read_rtf(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    return re.sub(r"{\\.*?}|\\[A-Za-z]+\d* ?", " ", raw)

def read_csv_file(path: Path) -> str:
    lines = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        reader = csv.reader(f)
        for r in reader:
            lines.append(" | ".join(r))
    return "\n".join(lines)

def read_json_file(path: Path) -> str:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
        if isinstance(data, dict):
            return "\n".join(f"{k}: {v}" for k, v in data.items())
        if isinstance(data, list):
            return "\n".join(str(i) for i in data)
        return str(data)
    except:
        return ""

# Document readers
def read_pdf(path: Path) -> str:
    if not PDF_OK:
        print(f"[WARN] Skipping PDF (PyPDF2 missing): {path}")
        return ""
    try:
        reader = PdfReader(str(path))
        pages = []
        for p in reader.pages:
            try:
                pages.append(p.extract_text() or "")
            except:
                pages.append("")
        return "\n".join(pages)
    except:
        return ""

def read_docx(path: Path) -> str:
    if not DOCX_OK:
        print(f"[WARN] Skipping DOCX (python-docx missing): {path}")
        return ""
    try:
        doc = docx.Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    except:
        return ""

def read_doc(path: Path) -> str:
    if os.system("which antiword > /dev/null 2>&1") == 0:
        try:
            out = os.popen(f'antiword "{path}"').read()
            return out
        except:
            return ""
    print(f"[WARN] .doc skipped (antiword not available): {path}")
    return ""

def read_pptx(path: Path) -> str:
    if not PPTX_OK:
        print(f"[WARN] PPTX skipped (python-pptx missing): {path}")
        return ""
    try:
        pres = pptx.Presentation(str(path))
        slides = []
        for slide in pres.slides:
            txt = []
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    txt.append(shape.text)
            slides.append("\n".join(txt))
        return "\n".join(slides)
    except:
        return ""

def read_epub(path: Path) -> str:
    if not EPUB_OK:
        print(f"[WARN] EPUB skipped (ebooklib missing): {path}")
        return ""
    try:
        book = epub.read_epub(str(path))
        chunks = []
        for item in book.get_items():
            if item.get_type() == epub.ITEM_DOCUMENT:
                raw = item.get_body_content().decode("utf-8", errors="ignore")
                clean = re.sub(r"<[^>]+>", " ", raw)
                chunks.append(clean)
        return "\n".join(chunks)
    except:
        return ""

# Spreadsheets
def read_xls(path: Path) -> str:
    if not XLS_OK:
        print(f"[WARN] XLS skipped (xlrd missing): {path}")
        return ""
    try:
        book = xlrd.open_workbook(str(path))
        text = []
        for sheet in book.sheets():
            for row_idx in range(sheet.nrows):
                row = sheet.row_values(row_idx)
                text.append(" | ".join(map(str, row)))
        return "\n".join(text)
    except:
        return ""

def read_xlsx(path: Path) -> str:
    if not XLSX_OK:
        print(f"[WARN] XLSX skipped (openpyxl missing): {path}")
        return ""
    try:
        book = openpyxl.load_workbook(str(path))
        text = []
        for sheet in book:
            for row in sheet.iter_rows(values_only=True):
                text.append(" | ".join("" if v is None else str(v) for v in row))
        return "\n".join(text)
    except:
        return ""

# ODF
def read_odf(path: Path) -> str:
    if not ODF_OK:
        print(f"[WARN] ODF skipped (odfpy missing): {path}")
        return ""
    try:
        doc = odf_load(str(path))
        paragraphs = doc.getElementsByType(odf_text.P)
        return "\n".join(teletype.extractText(p) for p in paragraphs)
    except:
        return ""

# OCR for images
def read_image(path: Path) -> str:
    if not OCR_OK:
        print(f"[WARN] Image OCR skipped (pytesseract or pillow missing): {path}")
        return ""
    try:
        img = Image.open(str(path))
        return pytesseract.image_to_string(img)
    except:
        return ""

# Archives extraction
def extract_archive(temp_dir: Path, path: Path):
    extracted = []
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path, "r") as z:
            z.extractall(temp_dir)
        return list(Path(temp_dir).rglob("*"))
    if tarfile.is_tarfile(path):
        with tarfile.open(path, "r:*") as t:
            t.extractall(temp_dir)
        return list(Path(temp_dir).rglob("*"))
    if SEVENZ_OK and path.suffix.lower() == ".7z":
        with py7zr.SevenZipFile(path, "r") as z:
            z.extractall(path=temp_dir)
        return list(Path(temp_dir).rglob("*"))
    print(f"[WARN] Archive skipped (no extractor): {path}")
    return []

# Master loader
def load_documents(data_dir: str) -> List[dict]:
    p = Path(data_dir)
    if not p.exists():
        raise FileNotFoundError(f"Data dir not found: {data_dir}")
    docs = []
    for f in tqdm(list(p.rglob("*")), desc="Scanning files"):
        if f.is_dir():
            continue
        if f.suffix.lower() in [".zip", ".tar", ".gz", ".tgz", ".7z", ".tar.gz"]:
            temp = Path(tempfile.mkdtemp())
            extracted = extract_archive(temp, f)
            for nf in extracted:
                if nf.is_file():
                    # recursive: read extracted files; small wrapper to avoid infinite recursion complexity
                    try:
                        text_docs = load_documents(str(nf.parent))
                        docs.extend(text_docs)
                    except:
                        continue
            continue
        ext = f.suffix.lower()
        text = ""
        if ext in [".txt", ".md", ".log", ".ini", ".cfg"]:
            text = read_text_file(f)
        elif ext in [".html", ".htm"]:
            text = read_html(f)
        elif ext == ".rtf":
            text = read_rtf(f)
        elif ext == ".pdf":
            text = read_pdf(f)
        elif ext == ".docx":
            text = read_docx(f)
        elif ext == ".doc":
            text = read_doc(f)
        elif ext == ".epub":
            text = read_epub(f)
        elif ext == ".pptx":
            text = read_pptx(f)
        elif ext == ".xls":
            text = read_xls(f)
        elif ext == ".xlsx":
            text = read_xlsx(f)
        elif ext == ".csv" or ext == ".tsv":
            text = read_csv_file(f)
        elif ext == ".json":
            text = read_json_file(f)
        elif ext in [".yaml", ".yml"]:
            if YAML_OK:
                try:
                    import yaml as _yaml
                    obj = _yaml.safe_load(f.read_text(encoding="utf-8", errors="ignore"))
                    text = json.dumps(obj, indent=2)
                except:
                    text = ""
            else:
                print(f"[WARN] YAML skipped (PyYAML missing): {f}")
                text = ""
        elif ext in [".odt", ".ods", ".odp"]:
            text = read_odf(f)
        elif ext in [".png", ".jpg", ".jpeg", ".tiff"]:
            text = read_image(f)
        else:
            continue
        if text and text.strip():
            docs.append({"source": str(f), "text": text})
    return docs

def chunk_documents(docs: List[dict], chunk_size: int = 800, chunk_overlap: int = 100) -> List[dict]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    out = []
    for d in tqdm(docs, desc="Chunking"):
        chunks = splitter.split_text(d["text"])
        for i, c in enumerate(chunks):
            out.append({"text": c, "metadata": {"source": d["source"], "chunk": i}})
    return out


"""
#v1
import os
import json
from typing import List, Dict
from app.ingestion.metadata_extractor import extract_metadata

try:
    import docx
except:
    docx = None

try:
    from bs4 import BeautifulSoup
except:
    BeautifulSoup = None


# -------------------------
# BASIC TEXT LOADERS
# -------------------------

def load_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def load_pdf(path: str) -> str:
    try:
        import PyPDF2
    except:
        raise ImportError("PyPDF2 not installed. Install it or convert PDFs to text.")
    reader = PyPDF2.PdfReader(path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text


def load_docx(path: str) -> str:
    if docx is None:
        raise ImportError("python-docx not installed.")
    document = docx.Document(path)
    return "\n".join([p.text for p in document.paragraphs])


def load_html(path: str) -> str:
    if BeautifulSoup is None:
        raise ImportError("BeautifulSoup4 required for HTML parsing")
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        soup = BeautifulSoup(f.read(), "lxml")
    return soup.get_text(separator="\n")


def load_md(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def load_json_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        data = json.load(f)
    if isinstance(data, dict) and "text" in data:
        return data["text"]
    return json.dumps(data, indent=2)


# -------------------------
# MAIN LOADER
# -------------------------

def load_documents(data_dir: str) -> List[Dict]:
    docs = []
    for root, _, files in os.walk(data_dir):
        for fname in files:
            path = os.path.join(root, fname)
            ext = fname.lower().split(".")[-1]

            try:
                if ext == "txt":
                    text = load_txt(path)
                elif ext == "pdf":
                    text = load_pdf(path)
                elif ext == "docx":
                    text = load_docx(path)
                elif ext in ("html", "htm"):
                    text = load_html(path)
                elif ext == "md":
                    text = load_md(path)
                elif ext == "json":
                    text = load_json_text(path)
                else:
                    continue  # unsupported

                meta = extract_metadata(text, source=path)
                docs.append({"text": text, "metadata": meta})

            except Exception as e:
                print(f"[WARN] Failed to read {path}: {e}")

    return docs


# -------------------------
# CHUNKER
# -------------------------

def chunk_documents(docs: List[Dict], chunk_size=800, chunk_overlap=100) -> List[Dict]:
    chunks = []
    for d in docs:
        text = d["text"]
        meta = d["metadata"]

        words = text.split()
        i = 0
        chunk_id = 0

        while i < len(words):
            chunk_words = words[i:i + chunk_size]
            chunk_text = " ".join(chunk_words)

            new_meta = dict(meta)
            new_meta.update({"chunk": chunk_id})

            chunks.append({"text": chunk_text, "metadata": new_meta})
            chunk_id += 1
            i += chunk_size - chunk_overlap

    return chunks
"""

"""
from pathlib import Path
from typing import List
from tqdm import tqdm
try:
    from PyPDF2 import PdfReader
except Exception:
    PdfReader = None

def read_text_file(path: Path) -> str:
    return path.read_text(encoding='utf-8', errors='ignore')

def read_pdf(path: Path) -> str:
    if PdfReader is None:
        raise ImportError("PyPDF2 is required to read PDFs. Install it or use text files.")
    reader = PdfReader(str(path))
    pages = []
    for p in reader.pages:
        try:
            pages.append(p.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages)

def load_documents(data_dir: str) -> List[dict]:
    p = Path(data_dir)
    if not p.exists():
        raise FileNotFoundError(f"Data dir not found: {data_dir}")
    files = list(p.rglob('*'))
    docs = []
    for f in tqdm(files, desc='Scanning files'):
        if f.is_dir():
            continue
        if f.suffix.lower() in ['.txt', '.md']:
            text = read_text_file(f)
        elif f.suffix.lower() == '.pdf':
            text = read_pdf(f)
        elif f.suffix.lower() in ['.html', '.htm']:
            text = read_text_file(f)
        else:
            continue
        docs.append({'source': str(f), 'text': text})
    return docs

def chunk_documents(docs: List[dict], chunk_size: int = 800, chunk_overlap: int = 100) -> List[dict]:
    out = []
    for d in tqdm(docs, desc='Chunking'):
        text = d.get('text', '') or ''
        start = 0
        chunk_idx = 0
        while start < len(text):
            chunk = text[start:start+chunk_size]
            out.append({'text': chunk, 'metadata': {'source': d.get('source'), 'chunk': chunk_idx}})
            start += chunk_size - chunk_overlap
            chunk_idx += 1
    return out
"""
