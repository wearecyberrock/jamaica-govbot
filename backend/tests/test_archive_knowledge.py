"""Master Archive V2 as knowledge: names stay separate, relevant passages are found, the assistant gets them."""
from types import SimpleNamespace

from app.services import archive_knowledge as ak


def test_own_files_need_the_last_name():
    assert ak.client_files("Sanjaye Lowe") == ["Sanjay_Lowe_Client_Assessment.docx", "Sanjay_Lowe_Internal_Agency_Notes.docx"]
    assert ak.client_files("Shanice Allen") == ["Shanice_Allen_Visa_Readiness_Assessment_Editable.docx"]
    assert ak.client_files("Marcus Campbell") == []  # Brithania Campbell is a different person
    assert ak.client_files("Timar") == []           # a first name alone never links


def test_profile_search_returns_cited_passages():
    student = SimpleNamespace(visa_class="F1", occupation="Student", employer_name="", purpose_of_trip="study",
                              us_destination="", marital_status="single", us_relatives_details="",
                              prior_us_refusals=0, has_us_relatives=False, children_count=0, full_name="Richard Brock")
    block = ak.client_context(student, k=4)
    assert "Jahtaria archive evidence" in block
    assert "S036" in block  # Richard Brock's own student screening report comes first
    assert ak.client_context(None) == ""
