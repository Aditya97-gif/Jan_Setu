"""Unit tests — RAG chunker and citation verifier."""
from packages.platform.rag import clause_aware_chunker, verify_citation, MockRetriever


def test_chunker_basic():
    text = "Section 1: Introduction. This is the intro.\nSection 2: Eligibility. You must be 18+.\nSection 3: Benefits. You get ₹50,000."
    chunks = clause_aware_chunker(text, doc_id="test-001")
    assert len(chunks) >= 1
    for c in chunks:
        assert c.doc_id == "test-001"
        assert c.text


def test_chunker_clause_refs():
    text = "Section 3: Eligibility. Income must not exceed ₹8 lakh per annum as per Section 3(a)."
    chunks = clause_aware_chunker(text, doc_id="test-002")
    assert any("Section" in c.clause_ref for c in chunks)


def test_citation_verifier_pass():
    citation = {"quote_span": "income must not exceed ₹8 lakh"}
    source = "The applicant's annual family income must not exceed ₹8 lakh per annum."
    assert verify_citation(citation, source)


def test_citation_verifier_fail():
    citation = {"quote_span": "no such text exists in document abc"}
    source = "The applicant must be a resident of India."
    assert not verify_citation(citation, source)


def test_mock_retriever():
    chunks = clause_aware_chunker(
        "Section 1: Eligibility. Must be under 25 years old.", doc_id="test-003"
    )
    retriever = MockRetriever()
    retriever.index(chunks)
    results = retriever.retrieve("eligibility age")
    assert len(results) > 0

