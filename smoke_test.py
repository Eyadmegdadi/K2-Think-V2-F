from app import app
from k2think.engine import append_assistant_message, bootstrap_session, build_construct_aware_english_followup, fallback_english_question
from k2think.k2_adapter import clean_visible_assistant_text, is_weak_english_prompt, sanitize_k2_output


def main():
    client = app.test_client()

    response = client.get("/")
    assert response.status_code == 200

    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["ok"] is True

    response = client.post("/api/k2/test")
    assert response.status_code == 200
    api_payload = response.get_json()
    assert api_payload is not None
    assert api_payload["ok"] in (False, True)
    assert "response_json" not in api_payload
    assert "response_text" not in api_payload

    response = client.post("/start", data={"name": "Smoke Test", "lang": "en"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"K2-led educational interview" in response.data

    rich_answers = [
        "I usually plan early with a checklist, but I also compare creative options before choosing a project approach.",
        "In group work I listen to classmates, help people agree, and I like presenting when the group needs someone.",
        "Before tests I get tense at first, then I break the work into small steps and recover my focus.",
    ]
    for answer in rich_answers:
        response = client.post("/chat/send", data={"message": answer}, follow_redirects=True)
        assert response.status_code == 200

    page_text = response.get_data(as_text=True)
    assert page_text.count('<article class="bubble') >= 4
    assert "I usually plan early with a checklist" in page_text
    with client.session_transaction() as sess:
        state = sess["k2_state"]
        assert any("I usually plan early with a checklist" in message.get("text", "") for message in state["messages"])

    response = client.post("/chat/send", data={"helper": "options"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Choose one if it fits" in response.data

    response = client.post("/chat/send", data={"helper": "end_test"}, follow_redirects=True)
    assert response.status_code == 200

    response = client.get("/results")
    assert response.status_code == 200
    assert b"Partial report" in response.data or b"Educational results" in response.data
    assert b"What the evidence supports now" in response.data

    assert clean_visible_assistant_text('The user is asking: {"target_construct":"Extraversion"}') is None
    assert clean_visible_assistant_text("What usually helps you most during school projects?") == "What usually helps you most during school projects?"
    mixed = 'The user is asking: {"target_construct":"Extraversion","base_question":"x"} When you work in a group, what helps you participate?'
    assert clean_visible_assistant_text(mixed) == "When you work in a group, what helps you participate?"
    leaked = "Write exactly one student-friendly open-ended school-life question. Do not mention scores."
    assert sanitize_k2_output(leaked, fallback_question="When you have several tasks, how do you organize yourself?") == "When you have several tasks, how do you organize yourself?"
    assert sanitize_k2_output("<think></think>", fallback_question="When you have several tasks, how do you organize yourself?") == "When you have several tasks, how do you organize yourself?"
    assert is_weak_english_prompt("Tell me about one real school situation so we can continue.")
    assert is_weak_english_prompt("Can you say more?")
    assert not is_weak_english_prompt("Can you describe a time when you had several school tasks due close together?")
    assert "classmates" in fallback_english_question("Extraversion").lower()
    assert "disagreement" in build_construct_aware_english_followup("Agreeableness", "").lower()
    assert "You mentioned" in build_construct_aware_english_followup("Conscientiousness", "I plan early")
    state = bootstrap_session("Fallback Test", "en")
    before_count = len(state["messages"])
    append_assistant_message(state, {"kind": "question", "text": "", "spoken_text": "", "current_construct": "Agreeableness"})
    assert len(state["messages"]) == before_count + 1
    assert state["messages"][-1]["text"]
    assert state["messages"][-1]["spoken_text"]
    assert "classmates" in state["messages"][-1]["text"].lower()
    append_assistant_message(state, {"kind": "followup", "text": "Can you say more?", "current_construct": "Conscientiousness"})
    assert "several school tasks" in state["messages"][-1]["text"].lower()

    print("Smoke test passed")


if __name__ == "__main__":
    main()
