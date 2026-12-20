import io

from docx import Document
from reportlab.pdfgen import canvas

from tests.conftest import SAMPLE_RESUME_TXT


def _make_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 780
    for line in text.splitlines():
        c.drawString(40, y, line[:95])
        y -= 14
        if y < 50:
            c.showPage()
            y = 780
    c.save()
    return buf.getvalue()


def _make_docx_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.save(buf)
    return buf.getvalue()


def test_upload_txt_and_skill_synonyms(client, auth_headers):
    resp = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("alice.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    names = {s["name"] for s in data["extracted_skills"]}
    assert "Python" in names
    assert "JavaScript" in names  # synonym JS -> JavaScript
    assert "Machine Learning" in names  # synonym ML -> Machine Learning
    assert "PostgreSQL" in names
    assert "Java" not in names  # JavaScript must not trigger Java
    assert data["personal_information"]["email"] == "alice@example.com"


def test_upload_pdf_parsing(client, auth_headers):
    pdf_bytes = _make_pdf_bytes(SAMPLE_RESUME_TXT)
    resp = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("alice.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 201, resp.text
    names = {s["name"] for s in resp.json()["extracted_skills"]}
    assert "Python" in names
    assert "FastAPI" in names


def test_upload_docx_parsing(client, auth_headers):
    docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TXT)
    resp = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={
            "file": (
                "alice.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert resp.status_code == 201, resp.text
    names = {s["name"] for s in resp.json()["extracted_skills"]}
    assert "React" in names
    assert "Docker" in names


def test_invalid_file_upload_rejected(client, auth_headers):
    bad_ext = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("malware.exe", b"MZbinary", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    fake_pdf = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")},
    )
    assert fake_pdf.status_code == 400


def test_resume_authorization_and_lifecycle(client, auth_headers, second_user_headers):
    upload = client.post(
        "/api/resume/upload",
        headers=auth_headers,
        files={"file": ("alice.txt", SAMPLE_RESUME_TXT.encode("utf-8"), "text/plain")},
    )
    resume_id = upload.json()["id"]

    # Second user cannot read or delete Alice's resume
    assert client.get(f"/api/resume/{resume_id}", headers=second_user_headers).status_code == 404
    assert client.delete(f"/api/resume/{resume_id}", headers=second_user_headers).status_code == 404

    # Reprocess & delete work for owner
    assert client.post(f"/api/resume/{resume_id}/reprocess", headers=auth_headers).status_code == 200
    assert client.delete(f"/api/resume/{resume_id}", headers=auth_headers).status_code == 200
    assert client.get(f"/api/resume/{resume_id}", headers=auth_headers).status_code == 404
