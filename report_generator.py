"""PDF career report built with ReportLab from real inference results."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak

from expert_system.knowledge_base import (
    EDUCATION_LEVELS, EXPERIENCE_LEVELS, SKILL_LEVELS, ASSESSED_SKILLS, skill_label,
)

PRIMARY = colors.HexColor("#4f46e5")
DARK = colors.HexColor("#1e1b4b")
MUTED = colors.HexColor("#64748b")


def _p(text, style):
    return Paragraph(escape(str(text)), style)


def build_report(profile, result, explanations):
    """Return PDF bytes. `explanations` is a list of explanation dicts aligned with result['top']."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="Career Report", author="CareerPath AI")
    base = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=base["Title"], textColor=DARK, fontSize=22, alignment=0, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=base["Heading2"], textColor=PRIMARY, fontSize=14, spaceBefore=12, spaceAfter=6)
    h3 = ParagraphStyle("h3", parent=base["Heading3"], textColor=DARK, fontSize=11, spaceBefore=6, spaceAfter=3)
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=MUTED)
    story = [_p("CareerPath AI - Career Report", h1),
             _p("Generated %s by a rule-based Expert System" % datetime.now().strftime("%Y-%m-%d %H:%M"), small), Spacer(1, 8)]

    story.append(_p("1. User profile", h2))
    rows = [["Name", profile.get("full_name", "")], ["Age", profile.get("age") or "Not provided"],
            ["Education level", EDUCATION_LEVELS.get(profile.get("education_level"), ("",))[0]],
            ["University major", profile.get("university_major", "")], ["Academic year", profile.get("academic_year", "")],
            ["Experience", EXPERIENCE_LEVELS.get(profile.get("experience_level"), ("",))[0]],
            ["Interests", ", ".join(profile.get("interests", []))]]
    t = Table([[_p(a, body), _p(b, body)] for a, b in rows], colWidths=[4 * cm, 13 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                           ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2ff")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(t)

    story.append(_p("2. Assessment summary", h2))
    skills = profile.get("skills", {})
    srows = [["Skill", "Rating"]] + [[skill_label(k), "%s (%s)" % (skills.get(k, "-"), SKILL_LEVELS.get(int(skills.get(k, 0) or 0), "-"))]
                                      for k in ASSESSED_SKILLS]
    st = Table(srows, colWidths=[8 * cm, 5 * cm])
    st.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), PRIMARY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
    story.append(st)
    story.append(Spacer(1, 6))
    story.append(_p("%d careers and %d production rules were evaluated; %d rules fully matched and %d partially matched." % (
        result["evaluated_careers"], len(result["rule_results"]), result["rule_counts"]["full"], result["rule_counts"]["partial"]), body))
    if result.get("message"):
        story.append(_p(result["message"], body))

    story.append(_p("3. Top career recommendations", h2))
    crows = [["Rank", "Career", "Category", "Compatibility"]]
    for i, item in enumerate(result["top"], 1):
        crows.append([str(i), item["career"]["name"], item["career"]["category"], "%.1f%% (%s)" % (item["score"], item["label"])])
    ct = Table([[_p(c, body) for c in r] for r in crows], colWidths=[1.5 * cm, 5.5 * cm, 5 * cm, 5 * cm])
    ct.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2ff")),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0"))]))
    story.append(ct)

    for i, (item, exp) in enumerate(zip(result["top"], explanations), 1):
        career = item["career"]
        story.append(PageBreak() if i > 1 else Spacer(1, 4))
        story.append(_p("%d. %s - %.1f%%" % (i, career["name"], item["score"]), h2))
        story.append(_p(career["description"], body))
        story.append(_p("Explanation", h3))
        story.append(_p(exp["why"], body))
        story.append(_p("Matching skills: " + (", ".join(exp["matching_skills"]) or "none yet"), body))
        story.append(_p("Matching interests: " + (", ".join(exp["matching_interests"]) or "none"), body))
        story.append(_p("Matching rules", h3))
        if exp["matched_rules"]:
            for r in exp["matched_rules"]:
                story.append(_p("%s (%s): %s" % (r["rule_id"], r["status"], r["explanation"]), body))
        else:
            story.append(_p("No production rule matched.", body))
        story.append(_p("Skills to improve", h3))
        if exp["skills_to_improve"]:
            for s in exp["skills_to_improve"]:
                cur = s["current"] if s["current"] is not None else "n/a"
                story.append(_p("%s: current %s, needed %s. %s" % (s["skill"], cur, s["needed"], s["tip"]), body))
        else:
            story.append(_p("All required skills meet the minimum level.", body))
        story.append(_p("Learning roadmap", h3))
        for stage in career.get("roadmap", []):
            story.append(_p("%s: %s" % (stage["level"], "; ".join(stage["steps"])), body))
        story.append(_p("Suggested courses: " + "; ".join(career.get("courses", [])), body))

    story.append(Spacer(1, 14))
    story.append(_p("Compatibility scores come from a rule-based heuristic and are not scientifically validated "
                    "predictions of career success. Use them as guidance alongside advice from mentors and your own research.", small))
    doc.build(story)
    return buf.getvalue()
