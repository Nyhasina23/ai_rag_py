import pytest

from chatbot_rh.domain.models import Page
from chatbot_rh.infrastructure.chunking.fixed_size_chunker import FixedSizeChunker
from chatbot_rh.infrastructure.chunking.text_windows import TextWindows


def test_short_page_gives_one_chunk_with_its_page_number() -> None:
    chunks = FixedSizeChunker(TextWindows(100, 10)).split([Page("a.pdf", 4, "Short text.")])

    assert [(c.page, c.text) for c in chunks] == [(4, "Short text.")]


def test_long_page_is_split_with_overlap_and_without_cutting_words() -> None:
    text = " ".join(f"word{i:02d}" for i in range(30))  # 30 words of 6 chars

    chunks = FixedSizeChunker(TextWindows(50, 14)).split([Page("a.pdf", 1, text)])

    assert len(chunks) > 1
    assert all(len(c.text) <= 50 for c in chunks)
    assert all(w.startswith("word") and len(w) == 6 for c in chunks for w in c.text.split())
    first_words, second_words = chunks[0].text.split(), chunks[1].text.split()
    assert first_words[-1] in second_words


def test_chunks_never_span_two_pages() -> None:
    pages = [Page("a.pdf", 1, "alpha " * 20), Page("a.pdf", 2, "beta " * 20)]

    chunks = FixedSizeChunker(TextWindows(40, 5)).split(pages)

    assert {c.page for c in chunks if "alpha" in c.text} == {1}
    assert {c.page for c in chunks if "beta" in c.text} == {2}


def test_ids_are_stable_and_unique() -> None:
    pages = [Page("a.pdf", 1, "x " * 100)]
    chunker = FixedSizeChunker(TextWindows(30, 5))

    first, second = chunker.split(pages), chunker.split(pages)

    assert [c.id for c in first] == [c.id for c in second]
    assert len({c.id for c in first}) == len(first)


@pytest.mark.parametrize(("size", "overlap"), [(0, 0), (10, 10), (10, -1)])
def test_rejects_invalid_settings(size: int, overlap: int) -> None:
    with pytest.raises(ValueError, match="chunk_size"):
        TextWindows(size, overlap)
