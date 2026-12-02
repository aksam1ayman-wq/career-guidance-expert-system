# Career Guidance Expert System (CareerPath AI)

A web-based, rule-based **Expert System** that recommends career paths to university students and graduates. It is an academic Artificial Intelligence project (intermediate level) built with Python, Flask and SQLite.

> The system does **not** use machine learning. Recommendations come from a knowledge base, IF-THEN production rules, a forward chaining inference engine and a documented weighted scoring formula. Scores are heuristic guidance, not scientifically validated probabilities of career success.

## 1. Project objectives
* Demonstrate Knowledge Base, Knowledge Representation, Production Rules, Inference Engine, Forward Chaining, Rule Matching, Weighted Scoring, Explanation Facility and Ranking.
* Produce the top 3 careers with compatibility scores, reasons, matching and unmet rules, missing skills and a learning roadmap, all computed from the user's real answers.

## 2. Features
* Landing page, five-step assessment (progress bar, validation, saved answers), results dashboard, career detail pages, About page.
* 10 careers and 38 production rules plus 6 derivation rules.
* PDF report download (ReportLab).
* Admin dashboard (login required): totals, careers (add/edit), rules and rule details, recent assessments.
* SQLite storage with parameterised queries, CSRF protection and no hard-coded secrets.
* 38 automated tests.

## 3. Technologies
Python 3, Flask, Jinja2, SQLite, ReportLab, HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons. No React.

## 4. Architecture
```
Browser  ->  Flask routes (app.py)  ->  expert_system/  (no Flask imports)
                  |                          knowledge_base.py  careers, vocabulary
                  |                          rules.py           derivation + recommendation rules
                  v                          inference_engine.py forward chaining, rule matching, ranking
              database/ (SQLite)             scoring.py         weighted scoring
              report_generator.py (PDF)      explanation.py     explanation facility
```
`app.py` only handles HTTP. All recommendation logic lives in `expert_system/` and can be tested without Flask.

## 5. Knowledge base
`expert_system/knowledge_base.py` holds each career as a dictionary: ID, name, description, category, required skills, minimum skill levels, related interests, personality preferences, learning recommendations, courses, job roles, progression and a beginner-to-advanced roadmap. The same records are stored in the SQLite `careers` table (editable from the admin dashboard).

## 6. Production rules
`expert_system/rules.py` defines rules as data, not as repeated `if` statements.

```
RULE R3: IF Networking >= 4 AND Cybersecurity >= 3 AND Interest in Cybersecurity is selected
         THEN Recommend Cybersecurity Specialist   (weight 9)
```
Each rule has a unique ID, target career, conditions, description, human-readable explanation and weight. Rule families: core skills (R1-R10), interest combinations, personality, work preferences and alternative combinations (R11-R38).

## 7. Inference engine
`inference_engine.run_inference(profile)` performs: receive profile, convert answers to facts, load rules, forward chain, evaluate every rule (full / partial / none), generate career evidence, score, rank, return the top 3 and a reasoning trace.

## 8. Forward chaining
Answers become facts in a working memory. Derivation rules (D1-D6) assert new facts, for example `logical_thinking` from Mathematics, enjoyment of complex problems and analytical preference. The engine loops over the rules until a pass adds no new fact (a fixed point). Derived facts can feed other derived facts (Marketing uses the derived Creativity fact). The recommendation rules are then matched against the final working memory. A rule is **full** if all conditions are met, **partial** if at least half are met (it counts half as much), otherwise **none**.

## 9. Scoring methodology
Each career gets five normalised components:

| Component | Weight | Calculation |
|---|---|---|
| Technical | 40 | 0.65 x skill compatibility + 0.35 x rule evidence |
| Interests | 25 | matched related interests / related interests |
| Personality | 15 | mean closeness to the career's personality profile |
| Education | 10 | 0.60 major match + 0.25 education level + 0.15 experience |
| Work preferences | 10 | mean of category, environment and technical/creative balance |

* Skill compatibility only uses the career's required skills: `clamp((level - 1) / (minimum - 1), 0, 1)`. Unrelated skills earn nothing.
* Rule evidence = `clamp(sum(weight x activation) / (0.5 x total career rule weight), 0, 1)`.
* Final score = `100 x sum(weight x ratio) / sum(weight)` over the components that could be evaluated.
* Missing answers are excluded and the remaining weights are renormalised, so they never count as zero. The denominator can never be zero. Scores are clamped to 0..100.
* A top score below 45 shows a "no strong match" message. 65 and above is a Strong match.

## 10. Database design
Tables: `users`, `assessments`, `careers`, `rules`, `recommendations` (see `database/schema.sql`). Foreign keys are enforced. `careers.profile_json` stores the full knowledge-base record and `rules.conditions_json` the rule conditions.

## 11. Installation
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 12. Run
```bash
python database/init_db.py
export ADMIN_PASSWORD='choose-a-strong-password'   # enables the admin area; Windows: set ADMIN_PASSWORD=...
export SECRET_KEY='long-random-string'             # optional locally
python app.py
```
Open http://127.0.0.1:5000. Admin: http://127.0.0.1:5000/admin (username `admin` unless `ADMIN_USERNAME` is set). Without `ADMIN_PASSWORD` the admin area is disabled; there is no default password.

## 13. Tests
```bash
python -m pytest -q
```
Covers: the eight required scenarios (strong programming, statistics, networking and security, design, cloud, incomplete profile, no strong match, multiple matches), invalid input, missing values, database operations, PDF generation, rule evaluation, scoring boundaries, CSRF and admin access.

## 14. Deploying to Vercel
The app exposes `app` in `app.py`, which Vercel's Flask support detects. Set `SECRET_KEY`, `ADMIN_USERNAME` and `ADMIN_PASSWORD` as Vercel environment variables. On Vercel the SQLite file lives in `/tmp`, which is temporary per instance, so stored assessments and admin edits are not durable there. Results and the PDF are still recomputed from the answers kept in the user's session. Use a persistent database for a production deployment.

## 15. Example screenshots
Screenshots are in `docs/screenshots/`.

![Home](docs/screenshots/home.png)
![Assessment](docs/screenshots/assessment.png)
![Results](docs/screenshots/results.png)
![PDF report](docs/screenshots/pdf_report.png)

Live demo: https://career-guidance-expert-system-zeta.vercel.app

## Example profiles
| Profile | Key answers | Top result | Rules fired |
|---|---|---|---|
| Backend learner | Programming 5, Maths 4, Database 4, interest Software Development | Software Developer | R1, R11, R17, R32 (R23, R38 partial) |
| Infrastructure | Linux 5, Networking 5, Cloud 5, interest Cloud Computing | Cloud Engineer | R10, R16, R36 (partial) |
| Designer | Graphic Design 5, UI/UX 5, Communication 4, interest Graphic Design | UI/UX Designer | R5, R15, R20, R34 |

Run `python -c "from tests.helpers import make_profile; from expert_system.inference_engine import run_inference; r = run_inference(make_profile(skills={'programming':5})); print([t['text'] for t in r['trace']])"` to print a reasoning trace.
