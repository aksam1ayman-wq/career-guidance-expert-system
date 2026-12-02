import json
import re
import pytest

from app import create_app
from database import db
from expert_system.inference_engine import run_inference
from report_generator import build_report
from expert_system.explanation import explain_recommendation
from tests.helpers import make_profile


@pytest.fixture()
def app(tmp_path):
    return create_app({"DATABASE": str(tmp_path / "t.db"), "TESTING": True, "REPORTS_DIR": str(tmp_path / "r"),
                       "ADMIN_PASSWORD": "s3cret-test", "SECRET_KEY": "test"})


@pytest.fixture()
def client(app):
    return app.test_client()


def token(client, url="/assessment"):
    html = client.get(url).get_data(as_text=True)
    return re.search(r'name="_csrf" value="([^"]+)"', html).group(1)


def form_data(profile, csrf):
    data = {"_csrf": csrf, "full_name": profile["full_name"], "age": profile["age"], "education_level": profile["education_level"],
            "university_major": profile["university_major"], "academic_year": profile["academic_year"],
            "experience_level": profile["experience_level"], "interests": profile["interests"]}
    for k, v in profile["skills"].items():
        data["skill_" + k] = str(v)
    for k, v in profile["personality"].items():
        data["pers_" + k] = v
    for k, v in profile["preferences"].items():
        data["pref_" + k] = v
    return data


def test_database_seed_and_operations(tmp_path):
    path = str(tmp_path / "d.db")
    db.ensure_database(path)
    db.ensure_database(path)  # idempotent
    with db.connect(path) as conn:
        assert db.count_rows(conn, "careers") == 10 and db.count_rows(conn, "rules") >= 30
        careers, rules = db.load_careers(conn), db.load_rules(conn)
        profile = make_profile(skills={"programming": 5})
        result = run_inference(profile, careers=careers, rules=rules)
        for i in result["top"]:
            i["explanation"] = explain_recommendation(i)
        aid = db.save_assessment(conn, profile, result)
        assert db.get_assessment(conn, aid)["profile"]["full_name"] == "Test User"
        assert db.count_rows(conn, "recommendations") == 3
        assert db.recent_assessments(conn)[0]["id"] == aid
        # foreign keys are enforced
        with pytest.raises(Exception):
            conn.execute("INSERT INTO assessments (user_id, answers_json) VALUES (999, '{}')")


def test_parameterised_queries_resist_injection(tmp_path):
    path = str(tmp_path / "d.db")
    db.ensure_database(path)
    with db.connect(path) as conn:
        evil = make_profile(full_name="x'); DROP TABLE users;--")
        db.save_assessment(conn, evil, run_inference(evil))
        assert db.count_rows(conn, "users") == 1


def test_pdf_generation():
    profile = make_profile(skills={"programming": 5, "mathematics": 4})
    result = run_inference(profile)
    pdf = build_report(profile, result, [explain_recommendation(i) for i in result["top"]])
    assert pdf.startswith(b"%PDF") and len(pdf) > 2000


def test_pages_render(client):
    for url in ["/", "/about", "/assessment", "/career/C1", "/career/C10"]:
        assert client.get(url).status_code == 200
    assert client.get("/career/NOPE").status_code == 404
    assert client.get("/results").status_code == 302


def test_full_assessment_flow_and_pdf(client):
    profile = make_profile(skills={"networking": 5, "linux": 5, "cloud_computing": 5, "programming": 3}, interests=["Cloud Computing"])
    resp = client.post("/assessment/submit", data=form_data(profile, token(client)), follow_redirects=True)
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200 and "Your Career Recommendations" in html and "Cloud Engineer" in html
    pdf = client.get("/report")
    assert pdf.status_code == 200 and pdf.mimetype == "application/pdf" and pdf.data.startswith(b"%PDF")
    assert client.get("/career/C10").status_code == 200


def test_submit_with_missing_answers_shows_friendly_errors(client):
    profile = make_profile()
    data = form_data(profile, token(client))
    data["full_name"] = ""
    del data["skill_linux"]
    resp = client.post("/assessment/submit", data=data)
    html = resp.get_data(as_text=True)
    assert resp.status_code == 400 and "Full name is required" in html and "Please rate your Linux skill" in html


def test_csrf_required(client):
    assert client.post("/assessment/submit", data={"full_name": "x"}).status_code == 400


def test_admin_requires_login_and_works(client, app):
    assert client.get("/admin").status_code == 302
    assert client.get("/admin/rules").status_code == 302
    bad = client.post("/admin/login", data={"_csrf": token(client, "/admin/login"), "username": "admin", "password": "wrong"})
    assert "Invalid username or password" in bad.get_data(as_text=True)
    ok = client.post("/admin/login", data={"_csrf": token(client, "/admin/login"), "username": "admin", "password": "s3cret-test"})
    assert ok.status_code == 302
    assert client.get("/admin").status_code == 200
    assert b"Production rules" in client.get("/admin/rules").data
    assert client.get("/admin/rules/R1").status_code == 200
    csrf = token(client, "/admin/careers/new")
    resp = client.post("/admin/careers/new", data={"_csrf": csrf, "name": "Game Developer", "description": "Builds games.",
                                                   "category": "Software & Development", "req_programming": "1", "min_programming": "4",
                                                   "related_interests": "Software Development"}, follow_redirects=True)
    assert b"Game Developer" in resp.data
    assert b"Game Developer" in client.get("/admin/careers").data
    resp = client.post("/admin/careers/C1/edit", data={"_csrf": csrf, "name": "Software Engineer", "description": "Edited.",
                                                       "category": "Software & Development", "req_programming": "1", "min_programming": "4"}, follow_redirects=True)
    assert b"Software Engineer" in resp.data


def test_admin_disabled_without_password(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "x.db"), "TESTING": True, "ADMIN_PASSWORD": None})
    c = app.test_client()
    csrf = token(c, "/admin/login")
    r = c.post("/admin/login", data={"_csrf": csrf, "username": "admin", "password": ""})
    assert b"Admin access is disabled" in r.data and c.get("/admin").status_code == 302
