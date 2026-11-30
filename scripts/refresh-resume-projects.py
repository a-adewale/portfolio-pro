"""Refresh the project text in the existing Word resume without changing its layout."""

from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.dom import minidom
from zipfile import ZipFile
import os


ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "Adewale_Adeogun_Software_Engineer.docx"
OUTPUT_DOCUMENT = ROOT / "Adewale_Adeogun_Software_Engineer_FullStack.docx"
WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

PROJECTS = [
    (
        "Northstar Banking Lab | React, TypeScript, NestJS, MongoDB",
        "Built a simulated banking application with authenticated accounts, atomic and idempotent ledger transfers, transaction receipts, Paystack test checkout and API integration tests.",
    ),
    (
        "DevBoard | React, TypeScript, ASP.NET Core, EF Core",
        "Built a collaborative workspace and issue board with project workflows, role-aware APIs, SQLite/PostgreSQL persistence, health checks, CI and integration tests.",
    ),
    (
        "ExpressGen | Python, Express.js, Prisma",
        "Developed a Python CLI that generates Express.js REST APIs from JSON schemas, including request validation, relational models and independent read/write role checks.",
    ),
    (
        "Digital Library System | Flask, SQLite, JavaScript",
        "Implemented a book-lending platform with catalogue search, loans, overdue tracking, an administrator dashboard and Paystack test fine payments.",
    ),
    (
        "RelayForge | C++20, concurrency, event ingestion",
        "Built an event-ingestion service with pooled buffers, bounded queues, topic routing, duplicate suppression and a WAL-like sink, backed by deterministic tests.",
    ),
    (
        "F1 Intelligence & Telemetry | Node.js, REST APIs, caching",
        "Built serverless APIs combining Jolpica results and OpenF1 historical timing and telemetry, with normalized responses, caching and visual summaries.",
    ),
]

REPLACEMENTS = {
    "Lead two developers delivering production automations": "Lead two developers delivering production automations and backend integrations using UiPath, VB.NET, Python, JavaScript, HTML/CSS, CMD, REST APIs, Selenium and Orchestrator; own tests, exception handling and runbooks.",
    "Built backend projects with": "Alongside the role, built independent React/TypeScript apps and NestJS, ASP.NET Core, Express.js and Flask APIs using MongoDB, PostgreSQL, SQLite, Prisma/EF Core, RBAC, idempotency, tests and CI; applied these patterns to automation design.",
    "Core Languages:": "Core Languages: Python, TypeScript, JavaScript, C#, VB.NET, SQL, C++",
    "Backend & APIs:": "Backend & APIs: NestJS, ASP.NET Core, Node.js, Express.js, FastAPI, Flask, Prisma, EF Core, REST APIs, MongoDB, PostgreSQL, SQLite3",
    "Web Engineering:": "Web Engineering: React, TypeScript, HTML5, CSS3, responsive UI, JavaScript DOM, Figma-to-code",
    "Additional:": "Additional: Java, UE5, microcontrollers, hardware/software integration",
}


def text_of(paragraph):
    return "".join(
        node.firstChild.data if node.firstChild else ""
        for node in paragraph.getElementsByTagNameNS(WORD_NS, "t")
    )


def set_text(paragraph, new_text):
    nodes = paragraph.getElementsByTagNameNS(WORD_NS, "t")
    if not nodes:
        raise ValueError("Resume paragraph has no text run")
    for node in nodes:
        while node.firstChild:
            node.removeChild(node.firstChild)
    nodes[0].appendChild(paragraph.ownerDocument.createTextNode(new_text))
    nodes[0].setAttribute("xml:space", "preserve")


def main():
    with ZipFile(DOCUMENT) as source:
        xml = minidom.parseString(source.read("word/document.xml"))
        body = xml.getElementsByTagNameNS(WORD_NS, "body")[0]
        paragraphs = [p for p in body.childNodes if p.nodeType == p.ELEMENT_NODE and p.localName == "p"]

        for prefix, updated in REPLACEMENTS.items():
            matches = [p for p in paragraphs if text_of(p).startswith(prefix)]
            if len(matches) != 1:
                raise ValueError(f"Expected one resume paragraph starting with {prefix!r}")
            set_text(matches[0], updated)

        start = next(i for i, p in enumerate(paragraphs) if text_of(p) == "SELECTED SOFTWARE ENGINEERING PROJECTS")
        end = next(i for i, p in enumerate(paragraphs) if text_of(p) == "OPEN SOURCE & TECHNICAL PORTFOLIO")
        old_entries = [p for p in paragraphs[start + 1 : end] if text_of(p).strip()]
        if len(old_entries) not in (10, len(PROJECTS) * 2):
            raise ValueError(f"Unexpected project paragraph count: {len(old_entries)}")

        title_template = old_entries[2]
        description_template = old_entries[3]
        insertion_point = paragraphs[end]
        for paragraph in old_entries:
            body.removeChild(paragraph)
        for title, description in PROJECTS:
            title_paragraph = title_template.cloneNode(deep=True)
            description_paragraph = description_template.cloneNode(deep=True)
            set_text(title_paragraph, title)
            set_text(description_paragraph, description)
            body.insertBefore(title_paragraph, insertion_point)
            body.insertBefore(description_paragraph, insertion_point)

        revised_xml = xml.toxml(encoding="utf-8")
        with NamedTemporaryFile(prefix="resume-", suffix=".docx", dir=ROOT, delete=False) as temp:
            temp_path = Path(temp.name)
        with ZipFile(temp_path, "w") as target:
            for item in source.infolist():
                target.writestr(item, revised_xml if item.filename == "word/document.xml" else source.read(item.filename))

    os.replace(temp_path, OUTPUT_DOCUMENT)
    print(f"Updated {OUTPUT_DOCUMENT} with {len(PROJECTS)} selected projects")


if __name__ == "__main__":
    main()
