from app.research import format_sources, normalize_citations, number_citations, number_sources

A = {"title": "Eiffel Tower", "url": "https://x/eiffel"}
B = {"title": "Eiffel (company)", "url": "https://x/company"}
 

def test_number_sources_keeps_order_and_removes_duplicates():
    notes = [{"sources": [A]}, {"sources": [A, B]}, {"sources": []}]
    assert number_sources(notes) == [A, B]


def test_number_sources_with_no_notes():
    assert number_sources([]) == []


def test_titles_become_numbers():
    text = "Tall [Eiffel Tower]. Built by [Eiffel (company)]."
    assert number_citations(text, [A, B]) == "Tall [1]. Built by [2]."


def test_an_unknown_title_is_left_alone_here():
    assert number_citations("See [Paris].", [A]) == "See [Paris]."


def test_fullwidth_brackets_become_ordinary_ones():
    assert normalize_citations("Tall 【1】.", 1) == "Tall [1]."


def test_markers_that_are_not_valid_numbers_are_removed():
    text = "A [1]. B [7]. C [Eiffel Tower]. D [0]."
    assert normalize_citations(text, 2) == "A [1]. B . C . D ."


def test_no_sources_gives_empty_text():
    assert format_sources([]) == ""


def test_sources_are_numbered_in_order():
    assert format_sources([A, B]) == (
        "\n\nSources:\n[1] Eiffel Tower: https://x/eiffel\n[2] Eiffel (company): https://x/company"
    )