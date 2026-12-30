from chatbot_rh.domain.models import Page
from chatbot_rh.infrastructure.chunking.article_chunker import ArticleChunker
from chatbot_rh.infrastructure.chunking.fixed_size_chunker import FixedSizeChunker
from chatbot_rh.infrastructure.chunking.text_windows import TextWindows


def _page(number: int, *lines: str) -> Page:
    """Lines starting with '#' stand out in the layout."""
    prominent = frozenset(i for i, line in enumerate(lines) if line.startswith("#"))
    return Page("a.pdf", number, "\n".join(line.lstrip("#") for line in lines), prominent)


def _split(*pages: Page, size: int = 200) -> list[tuple[int, str | None, str]]:
    windows = TextWindows(size, 10)
    chunks = ArticleChunker(windows, FixedSizeChunker(windows)).split(pages)
    assert len({chunk.id for chunk in chunks}) == len(chunks)
    return [(chunk.page, chunk.section, chunk.text) for chunk in chunks]


def test_french_articles_restarting_in_each_chapter_are_not_ambiguous() -> None:
    chunks = _split(
        _page(1, "CHAPITRE 1 - CONGES", "#Article 1 : durée", "25 jours."),
        _page(2, "CHAPITRE 2 - DISCIPLINE", "#Article 1 : sanctions", "Avertissement."),
    )

    assert [section for _, section, _ in chunks] == [
        "Chapitre 1, Article 1 : durée",
        "Chapitre 2, Article 1 : sanctions",
    ]


def test_decimal_headings() -> None:
    chunks = _split(_page(1, "#2.Conduct", "Be fair.", "#2.1 Principles", "Integrity."))

    assert chunks == [
        (1, "2. Conduct", "2. Conduct\nBe fair."),
        (1, "2.1 Principles", "2.1 Principles\nIntegrity."),
    ]


def test_article_continuing_on_next_page_keeps_its_title_and_exact_pages() -> None:
    chunks = _split(_page(1, "#Article 1 : A", "start"), _page(2, "end", "#Article 2 : B", "other"))

    assert [(page, section) for page, section, _ in chunks] == [
        (1, "Article 1 : A"),
        (2, "Article 1 : A"),
        (2, "Article 2 : B"),
    ]


def test_long_article_repeats_its_title_in_every_window() -> None:
    chunks = _split(_page(1, "#Article 1 : A", "word " * 60, "#Article 2 : B", "x"), size=100)

    long_article = [text for _, section, text in chunks if section == "Article 1 : A"]
    assert len(long_article) > 1
    assert all(text.startswith("Article 1 : A\n") for text in long_article)


def test_references_and_numbered_lists_are_not_headings() -> None:
    chunks = _split(
        _page(
            1, "#Article 1 : A", "article 5 du code applies", "#1. Exit now", "#Article 2 : B", "x"
        )
    )

    assert [section for _, section, _ in chunks] == ["Article 1 : A", "Article 2 : B"]


def test_table_of_contents_entries_are_ignored() -> None:
    entries = [text for n in range(1, 7) for text in (f"#Article {n} : T{n}", str(n + 3))]

    chunks = _split(
        _page(1, "Version 4", *entries), _page(2, "#Article 1 : T1", "x", "#Article 2 : T2", "y")
    )

    assert [(page, section) for page, section, _ in chunks] == [
        (1, None),
        (2, "Article 1 : T1"),
        (2, "Article 2 : T2"),
    ]


def test_document_without_numbered_headings_uses_the_fallback() -> None:
    assert _split(_page(1, "#Our values", "Be kind.")) == [(1, None, "Our values Be kind.")]


def test_empty_document() -> None:
    assert _split() == []
