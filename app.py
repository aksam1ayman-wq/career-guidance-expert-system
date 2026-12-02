"""Flask application: routes only. All recommendation logic lives in expert_system/."""
import hmac
import json
import os
import secrets

from werkzeug.datastructures import MultiDict
from flask import (Flask, Response, abort, flash, redirect, render_template, request, session, url_for)

from config import Config
from database import db
from expert_system import knowledge_base as kb
from expert_system.explanation import explain_recommendation
from expert_system.inference_engine import run_inference, validate_profile
from expert_system.rules import describe_condition
from report_generator import build_report


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)
    app.config["DB_READY"] = False

    # ------------------------------------------------------------------ helpers
    def ensure_db():
        if not app.config["DB_READY"] or not os.path.exists(app.config["DATABASE"]):
            db.ensure_database(app.config["DATABASE"])
            app.config["DB_READY"] = True

    @app.before_request
    def _prepare():
        if request.endpoint != "static":
            ensure_db()

    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def _csrf_protect():
        if request.method == "POST":
            sent = request.form.get("_csrf", "")
            if not sent or not hmac.compare_digest(sent, session.get("_csrf", "")):
                abort(400, "Invalid or missing form token. Please go back, reload the page and try again.")

    def knowledge():
        with db.connect(app.config["DATABASE"]) as conn:
            return db.load_careers(conn), db.load_rules(conn)

    def analyse(profile):
        careers, rules = knowledge()
        result = run_inference(profile, careers=careers, rules=rules)
        for item in result["ranked"]:
            item["explanation"] = explain_recommendation(item)
        return result

    def parse_form(form):
        profile = {
            "full_name": form.get("full_name", "").strip(), "age": form.get("age", "").strip(),
            "education_level": form.get("education_level", ""), "university_major": form.get("university_major", "").strip(),
            "academic_year": form.get("academic_year", ""), "experience_level": form.get("experience_level", ""),
            "skills": {k: form.get("skill_" + k, "") for k in kb.ASSESSED_SKILLS},
            "interests": form.getlist("interests"),
            "personality": {k: form.get("pers_" + k, "") for k, _, _ in kb.PERSONALITY_QUESTIONS},
            "preferences": {k: form.get("pref_" + k, "") for k in ("environment", "category", "remote", "continue_learning", "balance")},
        }
        return profile

    def load_profile(assessment_id):
        """Profile from the database, or from the session when the database copy is gone (serverless)."""
        with db.connect(app.config["DATABASE"]) as conn:
            found = db.get_assessment(conn, assessment_id) if assessment_id else None
        if found:
            return found["profile"], found["id"]
        if session.get("profile"):
            return session["profile"], None
        return None, None

    app.jinja_env.globals.update(kb=kb, skill_label=kb.skill_label, describe_condition=describe_condition,
                                 levels=kb.SKILL_LEVELS)

    @app.template_filter("pct")
    def pct(value):
        return "%.0f" % (value or 0)

    # ------------------------------------------------------------------ public pages
    @app.route("/")
    def index():
        careers, _ = knowledge()
        categories = {}
        for c in careers.values():
            categories.setdefault(c["category"], []).append(c)
        with db.connect(app.config["DATABASE"]) as conn:
            stats = {"careers": db.count_rows(conn, "careers"), "rules": db.count_rows(conn, "rules"),
                     "assessments": db.count_rows(conn, "assessments")}
        return render_template("index.html", careers=list(careers.values()), categories=categories, stats=stats)

    @app.route("/about")
    def about():
        return render_template("about.html", derivation=__import__("expert_system.rules", fromlist=["x"]).DERIVATION_RULES)

    @app.route("/assessment", methods=["GET"])
    def assessment():
        return render_template("assessment.html", values=MultiDict(), errors={}, form_error_step=None)

    @app.route("/assessment/submit", methods=["POST"])
    def submit_assessment():
        profile = parse_form(request.form)
        errors = validate_profile(profile)
        if errors:
            step = 0
            groups = [("full_name", "age", "education_level", "university_major", "academic_year", "experience_level"),
                      ("skill_",), ("interests",), ("personality_",), ("pref_",)]
            for idx, prefixes in reversed(list(enumerate(groups))):
                if any(k.startswith(p) for k in errors for p in prefixes):
                    step = idx
            for idx, prefixes in enumerate(groups):
                if any(k.startswith(p) for k in errors for p in prefixes):
                    step = idx
                    break
            return render_template("assessment.html", values=request.form, errors=errors, form_error_step=step), 400
        result = analyse(profile)
        with db.connect(app.config["DATABASE"]) as conn:
            assessment_id = db.save_assessment(conn, profile, result)
        session["profile"] = profile
        session["assessment_id"] = assessment_id
        return redirect(url_for("results", assessment_id=assessment_id))

    @app.route("/results")
    @app.route("/results/<int:assessment_id>")
    def results(assessment_id=None):
        profile, aid = load_profile(assessment_id or session.get("assessment_id"))
        if not profile:
            flash("Complete the assessment first to see your recommendations.", "info")
            return redirect(url_for("assessment"))
        result = analyse(profile)
        return render_template("results.html", profile=profile, result=result, assessment_id=aid)

    @app.route("/career/<code>")
    def career_details(code):
        careers, _ = knowledge()
        career = careers.get(code)
        if not career:
            abort(404)
        profile, _aid = load_profile(request.args.get("a", type=int) or session.get("assessment_id"))
        item = None
        if profile:
            result = analyse(profile)
            item = next((r for r in result["ranked"] if r["career_id"] == code), None)
        return render_template("career_details.html", career=career, item=item, has_profile=bool(profile))

    @app.route("/report")
    @app.route("/report/<int:assessment_id>")
    def report(assessment_id=None):
        profile, aid = load_profile(assessment_id or session.get("assessment_id"))
        if not profile:
            flash("Complete the assessment first to download a report.", "info")
            return redirect(url_for("assessment"))
        result = analyse(profile)
        pdf = build_report(profile, result, [i["explanation"] for i in result["top"]])
        try:
            os.makedirs(app.config["REPORTS_DIR"], exist_ok=True)
            with open(os.path.join(app.config["REPORTS_DIR"], "career_report_%s.pdf" % (aid or "session")), "wb") as fh:
                fh.write(pdf)
        except OSError:
            pass  # saving a copy is optional
        return Response(pdf, mimetype="application/pdf",
                        headers={"Content-Disposition": "attachment; filename=career_report.pdf"})

    # ------------------------------------------------------------------ admin
    def admin_required(view):
        from functools import wraps

        @wraps(view)
        def wrapper(*args, **kwargs):
            if not session.get("is_admin"):
                return redirect(url_for("admin_login", next=request.path))
            return view(*args, **kwargs)
        return wrapper

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            password = app.config.get("ADMIN_PASSWORD")
            if not password:
                flash("Admin access is disabled: set the ADMIN_PASSWORD environment variable.", "danger")
            else:
                ok_user = hmac.compare_digest(request.form.get("username", ""), app.config["ADMIN_USERNAME"])
                ok_pass = hmac.compare_digest(request.form.get("password", ""), password)
                if ok_user and ok_pass:
                    session.clear()
                    session["is_admin"] = True
                    nxt = request.args.get("next", "")
                    return redirect(nxt if nxt.startswith("/admin") else url_for("admin_dashboard"))
                flash("Invalid username or password.", "danger")
        return render_template("admin_login.html")

    @app.route("/admin/logout", methods=["POST"])
    def admin_logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/admin")
    @admin_required
    def admin_dashboard():
        with db.connect(app.config["DATABASE"]) as conn:
            stats = {t: db.count_rows(conn, t) for t in ("assessments", "careers", "rules", "users")}
            recent = db.recent_assessments(conn)
        return render_template("dashboard.html", stats=stats, recent=recent)

    @app.route("/admin/careers")
    @admin_required
    def admin_careers():
        careers, rules = knowledge()
        counts = {}
        for r in rules:
            counts[r["career"]] = counts.get(r["career"], 0) + 1
        return render_template("admin_careers.html", careers=list(careers.values()), counts=counts)

    def career_from_form(form):
        errors = []
        name = form.get("name", "").strip()
        description = form.get("description", "").strip()
        category = form.get("category", "").strip()
        if not name:
            errors.append("Career name is required.")
        if not description:
            errors.append("Description is required.")
        if category not in kb.CATEGORIES:
            errors.append("Choose a valid category.")
        required, minimums = [], {}
        for key in list(kb.ASSESSED_SKILLS) + list(kb.DERIVED_SKILLS):
            if form.get("req_" + key):
                required.append(key)
                try:
                    level = int(form.get("min_" + key, 3))
                except ValueError:
                    level = 3
                minimums[key] = max(1, min(5, level))
        interests = [i.strip() for i in form.get("related_interests", "").split(",") if i.strip()]
        lines = lambda name: [l.strip() for l in form.get(name, "").splitlines() if l.strip()]  # noqa: E731
        extra = {"required_skills": required, "min_skill_levels": minimums, "related_interests": interests,
                 "icon": "bi-briefcase", "responsibilities": lines("responsibilities"), "courses": lines("courses"),
                 "job_roles": lines("job_roles"), "progression": lines("progression"),
                 "roadmap": [{"level": "Beginner", "steps": lines("roadmap_beginner")},
                             {"level": "Intermediate", "steps": lines("roadmap_intermediate")},
                             {"level": "Advanced", "steps": lines("roadmap_advanced")}],
                 "growth_skills": lines("growth_skills"), "learning_recommendations": {},
                 "personality": {}, "majors": [m.strip().lower() for m in form.get("majors", "").split(",") if m.strip()],
                 "environments": ["office", "hybrid", "remote"], "balance": "balanced", "remote_friendly": True}
        return name, description, category, extra, errors

    @app.route("/admin/careers/new", methods=["GET", "POST"])
    @admin_required
    def admin_career_new():
        if request.method == "POST":
            name, description, category, extra, errors = career_from_form(request.form)
            if not extra["required_skills"]:
                errors.append("Select at least one required skill.")
            if errors:
                for e in errors:
                    flash(e, "danger")
                return render_template("admin_career_form.html", career=None, form=request.form), 400
            career = dict(extra, name=name, description=description, category=category)
            with db.connect(app.config["DATABASE"]) as conn:
                code = db.add_career(conn, career)
            flash("Career %s added." % name, "success")
            return redirect(url_for("admin_careers"))
        return render_template("admin_career_form.html", career=None, form={})

    @app.route("/admin/careers/<code>/edit", methods=["GET", "POST"])
    @admin_required
    def admin_career_edit(code):
        careers, _ = knowledge()
        career = careers.get(code)
        if not career:
            abort(404)
        if request.method == "POST":
            name, description, category, extra, errors = career_from_form(request.form)
            if not extra["required_skills"]:
                errors.append("Select at least one required skill.")
            if errors:
                for e in errors:
                    flash(e, "danger")
                return render_template("admin_career_form.html", career=career, form=request.form), 400
            keep = {k: career.get(k) for k in ("personality", "learning_recommendations", "environments", "balance",
                                                "remote_friendly", "icon") if career.get(k) is not None}
            extra.update({k: v for k, v in keep.items()})
            with db.connect(app.config["DATABASE"]) as conn:
                db.update_career(conn, code, name, description, category, extra)
            flash("Career updated.", "success")
            return redirect(url_for("admin_careers"))
        return render_template("admin_career_form.html", career=career, form={})

    @app.route("/admin/rules")
    @admin_required
    def admin_rules():
        careers, rules = knowledge()
        return render_template("admin_rules.html", rules=rules, careers=careers)

    @app.route("/admin/rules/<rule_id>")
    @admin_required
    def admin_rule_detail(rule_id):
        careers, rules = knowledge()
        rule = next((r for r in rules if r["rule_id"] == rule_id), None)
        if not rule:
            abort(404)
        return render_template("admin_rule_detail.html", rule=rule, career=careers[rule["career"]])

    # ------------------------------------------------------------------ errors
    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, message="That page does not exist."), 404

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400, message=getattr(e, "description", "Bad request.")), 400

    @app.errorhandler(500)
    def server_error(_e):
        return render_template("error.html", code=500, message="Something went wrong on our side. Please try again."), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=bool(os.environ.get("FLASK_DEBUG")))
