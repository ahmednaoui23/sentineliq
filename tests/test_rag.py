from app.rag.knowledge_base import KnowledgeBase

KB = KnowledgeBase("knowledge-base")


def test_chunks_have_citable_ids():
    assert len(KB) >= 20
    assert "outer_race_fault#3" in KB.ids
    assert set(KB.doc_names) == {"ball_fault", "healthy", "inner_race_fault", "outer_race_fault", "system-reference"}


def test_search_finds_the_right_document():
    top = KB.search("bandes latérales modulation BPFI bague intérieure", k=3)
    assert any(p.doc == "inner_race_fault" for p in top)


def test_retrieval_for_ambiguous_case_covers_both_classes_and_reference():
    docs = {p.doc for p in KB.retrieve_for_classification("outer_race_fault", "ball_fault", True)}
    assert {"outer_race_fault", "ball_fault", "system-reference"} <= docs


def test_retrieval_for_clear_case_stays_on_predicted_class():
    docs = {p.doc for p in KB.retrieve_for_classification("inner_race_fault", "healthy", False)}
    assert docs == {"inner_race_fault", "system-reference"}
