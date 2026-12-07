"""HTTP-level security configuration regression tests."""


def test_security_headers_are_present(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    assert response.headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert response.headers["X-Permitted-Cross-Domain-Policies"] == "none"


def test_guest_creation_is_not_available_over_get(client):
    response = client.get("/auth/guest")
    assert response.status_code == 405


def test_guest_creation_works_over_post(client):
    response = client.post("/auth/guest", follow_redirects=True)
    assert response.status_code == 200
    assert b"Guest Mode" in response.data or b"Dashboard" in response.data
