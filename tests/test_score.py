from evaluation.score import citations_ok, facts_ok, score_case, sources_ok



GOOD = (
    "The tower is 330 m tall [1]. Gustave Eiffel's company built it [1]."
    "\n\nSources:\n[1] Eiffel Tower: https://en.wikipedia.org/wiki/Eiffel_Tower"
)
CASE = {"kind": "answerable", "must": [["330", "324"], ["Eiffel"]]}


def test_facts_need_one_word_from_every_group():
    assert facts_ok("It is 330 m. By Eiffel.", [["330", "324"], ["Eiffel"]])
    assert not facts_ok("It is 330 m.", [["330", "324"], ["Eiffel"]])


def test_facts_ignore_upper_and_lower_case():
    assert facts_ok("EIFFEL", [["eiffel"]])


def test_no_groups_means_nothing_required():
    assert facts_ok("anything", [])


def test_sources_must_be_listed():
    assert sources_ok(GOOD)
    assert not sources_ok("Text without sources.")


def test_citations_must_match_the_sources_list():
    assert citations_ok(GOOD)


def test_a_citation_missing_from_the_sources_fails():
    bad = "Tall [1]. Old [2].\n\nSources:\n[1] Eiffel Tower: https://x/e"
    assert not citations_ok(bad)


def test_an_answer_with_no_citations_fails():
    assert not citations_ok("Tall.\n\nSources:\n- Eiffel Tower: https://x/e")


def test_a_good_answer_passes_automatically():
    assert score_case(CASE, GOOD)["auto_pass"] is True


def test_a_missing_fact_fails_automatically():
    wrong = GOOD.replace("330", "400")
    assert score_case(CASE, wrong)["auto_pass"] is False


def test_unanswerable_cases_are_left_to_manual_review():
    result = score_case({"kind": "unanswerable", "must": []}, "I could not find it.")
    assert result["auto_pass"] is None


def test_the_old_title_style_no_longer_counts_as_a_citation():
    old = "Tall [Eiffel Tower].\n\nSources:\n[1] Eiffel Tower: https://x/e"
    assert not citations_ok(old)