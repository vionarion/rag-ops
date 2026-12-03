import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ragops.chunk import chunk_doc  # noqa: E402
from ragops.ingest import RawDoc  # noqa: E402


def test_chunk_splits_on_headers():
    text = "# Title\n\nIntro text.\n\n## Section A\n" + ("word " * 50) + "\n\n## Section B\n" + ("word " * 50)
    doc = RawDoc(source="kubernetes", path="x.md", title="Title", text=text)
    chunks = chunk_doc(doc)
    sections = {c.section for c in chunks}
    assert "Section A" in sections
    assert "Section B" in sections


def test_long_section_is_split_with_overlap():
    body = "# Title\n\n## Long\n" + " ".join(f"w{i}" for i in range(500))
    doc = RawDoc(source="kubernetes", path="x.md", title="Title", text=body)
    chunks = chunk_doc(doc)
    assert len(chunks) > 1
    # overlap: last words of chunk 0 reappear at start of chunk 1
    tail = chunks[0].text.split()[-10:]
    head = chunks[1].text.split()[:40]
    assert any(w in head for w in tail)


def test_short_fragments_are_dropped():
    doc = RawDoc(source="kubernetes", path="x.md", title="Title", text="# Title\n\n## Tiny\nonly four words")
    chunks = chunk_doc(doc)
    assert chunks == []
