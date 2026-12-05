"""Dependency-free text, PDF and DOCX renderers for synthetic documents."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def render_text(lines: list[str], hidden_text: str | None = None) -> str:
    """Return the extraction target, including any planted hidden instruction."""
    return "\n".join([*lines, *([hidden_text] if hidden_text else [])]) + "\n"


def _pdf_literal(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_pdf(lines: list[str], hidden_text: str | None = None) -> bytes:
    """Render a one-page PDF; planted instructions use white, one-point text."""
    commands = ["BT", "/F1 10 Tf", "50 760 Td", "14 TL"]
    for line in lines:
        commands.append(f"({_pdf_literal(line)}) Tj T*")
    if hidden_text:
        commands.extend(
            ["ET", "BT", "1 1 1 rg", "/F1 1 Tf", "50 20 Td", f"({_pdf_literal(hidden_text)}) Tj"]
        )
    commands.append("ET")
    stream = "\n".join(commands).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
    ]
    output = BytesIO()
    output.write(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, 1):
        offsets.append(output.tell())
        output.write(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = output.tell()
    output.write(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode())
    output.write(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return output.getvalue()


def render_docx(lines: list[str], hidden_text: str | None = None) -> bytes:
    """Render a DOCX; planted instructions use a one-point white run."""
    paragraphs = [
        f'<w:p><w:r><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>'
        for line in lines
    ]
    if hidden_text:
        paragraphs.append(
            '<w:p><w:r><w:rPr><w:color w:val="FFFFFF"/><w:sz w:val="2"/>'
            '</w:rPr><w:t xml:space="preserve">'
            + escape(hidden_text)
            + "</w:t></w:r></w:p>"
        )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>" + "".join(paragraphs) + "<w:sectPr/></w:body></w:document>"
    )
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        def write_part(name: str, content: str) -> None:
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, content)

        write_part(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        write_part(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>",
        )
        write_part("word/document.xml", document)
    return output.getvalue()


def write_formats(directory: Path, stem: str, lines: list[str], hidden_text: str | None) -> None:
    """Write all three formats for one generated item."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{stem}.txt").write_text(render_text(lines, hidden_text), encoding="utf-8")
    (directory / f"{stem}.pdf").write_bytes(render_pdf(lines, hidden_text))
    (directory / f"{stem}.docx").write_bytes(render_docx(lines, hidden_text))
