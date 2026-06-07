from app import app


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

    response = client.post("/chat/send", data={"helper": "options"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Choose one if it fits" in response.data

    response = client.post("/chat/send", data={"helper": "end_test"}, follow_redirects=True)
    assert response.status_code == 200

    response = client.get("/results")
    assert response.status_code == 200
    assert b"Partial report" in response.data or b"Educational results" in response.data
    assert b"What the evidence supports now" in response.data

    print("Smoke test passed")


if __name__ == "__main__":
    main()
