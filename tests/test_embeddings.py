"""Tests for spec 060: comparable earlier evaluations (embeddings). Invented names and texts; a fake
embedding model turns words into a vector, so texts with the same words lie close together."""

import json
import re
import sqlite3
import tempfile
import unittest
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from dashboard.skills import SKILLS
from dashboard import ai_advice, create_app, embeddings, reset

TODAY = date.today()
START, END = TODAY - timedelta(days=120), TODAY + timedelta(days=60)
ME = "Mila de Vries"


def iso(days_ago: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()


def day(days_ago: int) -> str:
    return (TODAY - timedelta(days=days_ago)).isoformat()


def vector(text: str) -> list[float]:
    v = [0.0] * 64
    for word in re.findall(r"\w+", text.lower()):
        if len(word) > 3:
            v[zlib.crc32(word.encode()) % 64] += 1.0
    v[0] += 0.01
    return v


class FakeModel:
    def __init__(self):
        self.calls = []

    def embed(self, url, model, texts, num_thread=None):
        self.calls.append(list(texts))
        return [vector(t) for t in texts]

    def chat(self, url, model, system, question, schema, **kwargs):
        return {"naam": "Afstemming met de opdrachtgever"}


EVIDENCE = {   # evidence id -> text (from the fake Portflow)
    601: "Sprintplanning met burndown en schattingen voor de opdrachtgever",
    602: "Sprintplanning met burndown en schattingen voor de opdrachtgever",   # the same text, later again (F7)
    603: "Klantgesprek over wensen van de opdrachtgever",
    604: "Presentatie voor de squad over het ontwerp",
}


def fake_detail(conn, student_id, evidence_id, token):
    return {"text": f"<p>{EVIDENCE[evidence_id]}</p>", "description": "", "files": [], "portfolio_id": 1}, None


class EmbeddingCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "test.sqlite3")
        self.app = create_app(self.db_path)
        self.client = self.app.test_client()
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        q = self.conn.execute
        with self.conn:
            q("INSERT INTO settings (key, value) VALUES ('semester_start', ?), ('semester_end', ?), ('portflow_user_name', ?)",
              (START.isoformat(), END.isoformat(), ME))
            q("INSERT INTO students (id, name, portflow_user_id) VALUES (1, 'Lotte Bakker', 11), (2, 'Daan Visser', 12), "
              "(3, 'Sem de Wit', 13)")
            q("INSERT INTO student_portfolios (student_id, portfolio_id) VALUES (1, 101), (2, 202), (3, 303)")
            self.evaluation(10, 2, "PL", "Ik maak een sprintplanning met burndown voor de opdrachtgever", 90,
                            ME, "2", "Planning met burndown is zichtbaar, afstemming met opdrachtgever ontbreekt nog")
            self.evaluation(11, 3, "PL", "Ik heb gepresenteerd over het ontwerp aan de squad", 80,
                            ME, "1", "Presentatie gaat niet over plannen")
            self.evaluation(12, 3, "BD", "Ik maak een sprintplanning met burndown", 80,
                            ME, "3", "Bewust van de eigen planning")
            self.evaluation(13, 2, "PL", "Sprintplanning met burndown", 70,
                            "Noor Smit", "2", "Beoordeeld door een ander")
            # Lotte: an earlier PL assessment by the user, then a new request to the user (open, 3B).
            self.evaluation(20, 1, "PL", "Mijn eerste sprintplanning met burndown en schattingen", 60,
                            ME, "1", "Goed begin met plannen")
            self.evaluation(30, 1, "PL", "Sprintplanning met burndown en schattingen voor de opdrachtgever", 5)
            q("INSERT INTO received_requests (review_request_id, title, student_name, student_portflow_id, portfolio_id, "
              "status, created_at) VALUES (30, 'PL 2e evaluatie', 'Lotte Bakker', 11, 101, 'not_started', ?)", (iso(5),))
            for eid, student, skills, days in ((601, 1, "PL", 62), (602, 1, "PL", 6), (603, 2, "PL", 91), (604, 3, "PL,BD", 81)):
                q("INSERT INTO evidence_items (student_id, evidence_id, name, kind, created_at, updated_at, collections, skills) "
                  "VALUES (?, ?, ?, 'free_text', ?, ?, '', ?)", (student, eid, f"Bewijsstuk {eid}", iso(days), iso(days), skills))
        self.model = FakeModel()
        self.fetches = []
        self.indexer = self.make_indexer()

    def make_indexer(self, token="token"):
        return embeddings.Indexer(self.db_path, lambda: token, embed=self.model.embed, chat=self.model.chat,
                                  has_model=lambda url, model: True, detail=fake_detail,
                                  fetch=lambda conn, sid, token, period=None: self.fetches.append(sid),
                                  spawn=lambda target: target())

    def evaluation(self, request_id, student_id, skill, self_text, days_ago, assessor=None, level=None, text=None):
        q = self.conn.execute
        q("INSERT INTO evaluations (student_id, skill, kind, level, date, review_request_id, review_request_title, "
          "review_request_status, text) VALUES (?, ?, 'self', ?, ?, ?, 'Evaluatie', ?, ?)",
          (student_id, skill, level, day(days_ago), request_id, "scored" if assessor else "not_started", f"<p>{self_text}</p>"))
        if assessor:
            q("INSERT INTO evaluations (student_id, skill, kind, level, date, assessor, review_request_id, review_request_title, "
              "review_request_status, text) VALUES (?, ?, 'assessed', ?, ?, ?, ?, 'Evaluatie', 'scored', ?)",
              (student_id, skill, level, day(days_ago - 1), assessor, request_id, f"<p>{text}</p>"))

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def run_round(self, only=None):
        self.assertTrue(self.indexer.start(only=only))
        status = self.indexer.status()
        self.assertEqual(status["error"], "", status)
        return status

    def rows(self):
        return {(r["review_request_id"], r["skill"]): r for r in self.conn.execute("SELECT * FROM emb_evaluations")}

    # F1 ----------------------------------------------------------------------------------------------

    def test_only_own_assessments_and_open_requests(self):   # F1, 3B
        self.run_round()
        rows = self.rows()
        self.assertEqual(set(rows), {(10, "PL"), (11, "PL"), (12, "BD"), (20, "PL"), (30, "PL")})   # not 13 (someone else)
        self.assertEqual(rows[(30, "PL")]["assessed"], 0)
        self.assertEqual(rows[(10, "PL")]["level"], 2)
        self.assertEqual(sorted(set(self.fetches)), [1, 2, 3])   # first everything fetched, once per student
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM emb_evidence").fetchone()[0], 4)
        sources = {r[0] for r in self.conn.execute("SELECT DISTINCT source FROM emb_chunks")}
        self.assertEqual(sources, {"evidence", "self", "assessment"})
        self.assertEqual(rows[(12, "BD")]["evidence_ids"], "604")   # the evidence of this skill, in its period
        self.assertIsNotNone(self.conn.execute("SELECT value FROM settings WHERE key = ?", (embeddings.S_UPDATED,)).fetchone())

    def test_no_eindassessments(self):   # Wat wordt er ge-embed: not a request with all ten skills
        # Request 40 starts as a PL evaluation by the user and is embedded ...
        self.evaluation(40, 2, "PL", "Sprintplanning met burndown voor het eindassessment", 20,
                        ME, "2", "Eindniveau plannen")
        self.conn.commit()
        self.run_round()
        self.assertIn((40, "PL"), self.rows())
        # ... then it turns out to be an eindassessment: the other nine skills are in it too.
        with self.conn:
            for code in SKILLS:
                if code != "PL":
                    self.conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, review_request_id, "
                                      "review_request_title, review_request_status, text) "
                                      "VALUES (2, ?, 'self', '2', ?, 40, 'Assessment', 'scored', '<p>x</p>')", (code, day(20)))
        self.assertEqual(embeddings.full_assessments(self.conn), {40})
        found = embeddings.similar(self.conn, 30, "PL")   # embedded before: not shown as comparable work
        self.assertNotIn(40, [i["request_id"] for i in found["items"]])
        self.assertIsNone(embeddings.page(self.conn, 40, list(SKILLS), 2))   # nothing to compare on its page
        self.run_round()   # the next full round removes it
        self.assertNotIn((40, "PL"), self.rows())
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM emb_chunks WHERE review_request_id = 40").fetchone()[0], 0)
        self.assertNotIn(40, {k[0] for k in embeddings.targets(self.conn, ME)})

    def test_an_open_eindassessment_is_not_embedded(self):   # 3B: also not while it is open
        with self.conn:
            for code in SKILLS:
                self.conn.execute("INSERT INTO evaluations (student_id, skill, kind, date, review_request_id, review_request_title, "
                                  "review_request_status, text) VALUES (3, ?, 'self', ?, 50, 'Assessment', 'submitted', '<p>x</p>')",
                                  (code, day(3)))
            self.conn.execute("INSERT INTO received_requests (review_request_id, title, student_name, student_portflow_id, "
                              "portfolio_id, status, created_at) VALUES (50, 'Assessment', 'Sem de Wit', 13, 303, 'submitted', ?)",
                              (iso(3),))
        self.run_round()
        self.assertFalse([k for k in self.rows() if k[0] == 50])
        html = self.client.get("/evaluaties/50").get_data(as_text=True)
        self.assertNotIn('data-tab="vergelijkbaar"', html)

    def test_names_are_replaced_before_embedding(self):   # Privacy
        with self.conn:
            self.conn.execute("UPDATE evaluations SET text = '<p>Lotte Bakker plant goed</p>' WHERE review_request_id = 20 "
                              "AND kind = 'assessed'")
        self.run_round()
        sent = " ".join(t for call in self.model.calls for t in call)
        self.assertNotIn("Lotte", sent)
        self.assertIn("Student plant goed", sent)

    def test_second_round_embeds_nothing_new(self):   # F2
        self.run_round()
        first = len(self.model.calls)
        self.fetches.clear()
        self.run_round()
        new = [t for call in self.model.calls[first:] for t in call]
        # Only the open request (3B) is looked at again; its evidence is reused.
        self.assertTrue(all("schattingen voor de opdrachtgever" in t for t in new), new)
        self.assertEqual(self.fetches, [1])

    def test_without_portflow_it_is_done_again_later(self):
        self.indexer = self.make_indexer(token=None)
        self.run_round()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM emb_evidence").fetchone()[0], 0)
        self.indexer = self.make_indexer()
        self.run_round()
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM emb_evidence").fetchone()[0], 4)

    def test_assessed_by_someone_else_is_removed(self):   # 3B
        self.run_round()
        with self.conn:
            self.conn.execute("UPDATE received_requests SET status = 'scored' WHERE review_request_id = 30")
        self.run_round()
        self.assertNotIn((30, "PL"), self.rows())
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM emb_chunks WHERE review_request_id = 30").fetchone()[0], 0)
        self.assertIsNone(self.conn.execute("SELECT 1 FROM emb_evidence WHERE evidence_id = 602").fetchone())

    def test_stop(self):   # F1
        def stopping_embed(url, model, texts, num_thread=None):
            self.indexer.stop()
            return [vector(t) for t in texts]
        self.indexer.embed = stopping_embed
        self.indexer.start()
        self.assertIn("Gestopt", self.indexer.status()["error"])
        self.assertFalse(self.indexer.status()["running"])

    def test_model_missing(self):   # F9
        self.indexer.has_model = lambda url, model: False
        self.indexer.start()
        self.assertIn("staat niet in Ollama", self.indexer.status()["error"])

    def test_quiet_start_only_after_the_first_round(self):   # F2
        self.assertFalse(self.indexer.start(quiet=True))
        self.run_round()
        self.assertTrue(self.indexer.start(quiet=True))

    # F3, F4, F7 ---------------------------------------------------------------------------------------

    def test_similar_work_of_the_same_skill(self):   # F3, F4
        self.run_round()
        found = embeddings.similar(self.conn, 30, "PL")
        ids = [i["request_id"] for i in found["items"]]
        self.assertEqual(set(ids), {10, 11, 20})          # PL only, own, assessed; not the request itself
        self.assertEqual(ids[-1], 11)                      # the presentation is least alike
        self.assertEqual(found["items"][0]["text"][:5], "Goed " if ids[0] == 20 else "Plann")
        self.assertEqual(dict(found["levels"]), {1: 2, 2: 1})

    def test_python_distance_matches_sqlite_vec(self):
        a, b = embeddings.pack([1, 2, 3]), embeddings.pack([3, 1, 0])
        conn = sqlite3.connect(":memory:")
        embeddings.use_vectors(conn)
        self.assertAlmostEqual(conn.execute("SELECT vec_distance_cosine(?, ?)", (a, b)).fetchone()[0],
                               embeddings._py_distance(a, b), places=5)
        conn.close()

    def test_history_and_lookalike(self):   # F7
        self.run_round()
        history = embeddings.history(self.conn, 30, "PL", 1)
        self.assertEqual([h["request_id"] for h in history], [20])
        marks = embeddings.lookalikes(self.conn, 30, "PL")
        self.assertEqual(marks[602]["request_id"], 20)      # the same text as 601, handed in at request 20
        self.assertEqual(marks[602]["name"], "Bewijsstuk 601")

    def test_page_without_and_with_embeddings(self):   # F3, F10
        html = self.client.get("/evaluaties/30").get_data(as_text=True)
        self.assertIn("is nog niet beschikbaar", html)
        self.run_round()
        html = self.client.get("/evaluaties/30").get_data(as_text=True)
        self.assertIn("Vergelijkbaar werk dat jij eerder beoordeelde", html)
        self.assertIn("Van de 3 meest vergelijkbare", html)
        self.assertIn("Eerder bij deze student (door jou)", html)
        self.assertNotIn("lijkt op", html)   # F7 has no place since spec 055 removed the evidence list (vraag 10)
        self.assertIn('data-tab="vergelijkbaar"', html)
        self.assertIn("Thema's in jouw toelichtingen bij PL", html)

    # F5, F6 (dropped by spec 061, F8) ----------------------------------------------------------------

    def test_similar_assessments_no_longer_go_to_the_model(self):   # spec 061, F8
        self.run_round()
        material = ai_advice.collect(self.conn, self.db_path, "token", 30, TODAY, detail=fake_detail)
        text, _, counts = ai_advice.prompt(material, ai_advice.replacements(self.conn, material["student"]))
        self.assertNotIn("afstemming met opdrachtgever ontbreekt nog", text)
        self.assertNotIn("similar", counts)
        html = self.client.get("/evaluaties/30").get_data(as_text=True)
        self.assertNotIn("Jouw toelichtingen bij vergelijkbaar werk", html)
        self.assertNotIn("vergelijkbare beoordelingen van jou", html)
        self.assertIn("afstemming met opdrachtgever ontbreekt nog", html)   # still on the page (spec 060, F3)

    # F8 -----------------------------------------------------------------------------------------------

    def test_themes(self):   # F8
        with self.conn:
            for n in range(12):
                topic = "afstemming opdrachtgever wensen" if n % 2 else "schattingen burndown sprint"
                self.evaluation(100 + n, 2, "PL", f"Werk {n}", 50 - n, ME, "2", f"Toelichting over {topic}")
        self.run_round()
        found = embeddings.themes(self.conn, "PL")
        self.assertTrue(found["enough"])
        self.assertGreaterEqual(len(found["themes"]), 2)
        self.assertEqual(sum(len(t["items"]) for t in found["themes"]), found["count"])
        self.assertEqual(found["themes"][0]["name"], "Afstemming met de opdrachtgever")
        self.assertFalse(embeddings.themes(self.conn, "BD")["enough"])

    # Spec 062: the user's own themes -------------------------------------------------------------------

    def twelve_and_a_mix(self):
        with self.conn:
            for n in range(12):
                topic = "afstemming opdrachtgever wensen" if n % 2 else "schattingen burndown sprint"
                self.evaluation(100 + n, 2, "PL", f"Werk {n}", 50 - n, ME, "2", f"Toelichting over {topic}")
            self.evaluation(130, 3, "PL", "Werk mix", 20, ME, "3", "Toelichting over afstemming opdrachtgever wensen en schattingen burndown sprint")
        self.app.extensions["embeddings"] = self.indexer

    def theme(self, skill, name):
        return next(t for t in embeddings.themes(self.conn, skill)["themes"] if t["name"] == name)

    def test_auto_themes_are_ranked(self):   # 062, F8
        self.twelve_and_a_mix()
        self.run_round()
        found = embeddings.themes(self.conn, "PL")
        self.assertFalse(found["own"])
        for t in found["themes"]:
            scores = [i["similarity"] for i in t["items"]]
            self.assertEqual(scores, sorted(scores, reverse=True))

    def test_edit_add_delete_and_regroup(self):   # 062, F2-F5 acceptance, F6
        self.twelve_and_a_mix()
        self.run_round()
        numbers = [t["number"] for t in embeddings.themes(self.conn, "PL")["themes"]]
        self.client.post(f"/themas/PL/{numbers[0]}", data={"naam": "Afstemming", "omschrijving": "afstemming opdrachtgever wensen"})
        self.assertTrue(embeddings.is_own(self.db_path, "PL"))
        self.assertTrue(self.theme("PL", "Afstemming")["pending"])
        self.client.post("/themas/PL/toevoegen", data={"naam": "Schattingen", "omschrijving": "schattingen burndown sprint"})
        for number in numbers[1:]:
            self.client.post(f"/themas/PL/{number}/verwijderen")
        self.assertEqual([t["name"] for t in embeddings.themes(self.conn, "PL")["themes"]], ["Afstemming", "Schattingen"])
        self.client.post("/themas/indelen")
        self.assertEqual(self.indexer.status()["error"], "")
        afstemming, schattingen = self.theme("PL", "Afstemming"), self.theme("PL", "Schattingen")
        self.assertFalse(afstemming["pending"])
        ids_a = {i["request_id"] for i in afstemming["items"]}
        ids_s = {i["request_id"] for i in schattingen["items"]}
        self.assertEqual(ids_a - {130, 10}, {101, 103, 105, 107, 109, 111})
        self.assertEqual(ids_s - {130, 10}, {100, 102, 104, 106, 108, 110})
        self.assertIn(130, ids_a & ids_s)                                   # under more than one theme
        scores = [i["similarity"] for i in afstemming["items"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertGreaterEqual(min(scores), embeddings.THEME_SIMILARITY * 100 - 1)

    def test_regroup_leaves_out_eindassessments(self):   # 060: embedded before the rule, then "Opnieuw indelen"
        self.twelve_and_a_mix()
        self.run_round()
        embeddings.add_theme(self.db_path, "PL", "Afstemming", "afstemming opdrachtgever wensen")
        self.client.post("/themas/indelen")
        self.assertIn(101, {i["request_id"] for i in self.theme("PL", "Afstemming")["items"]})
        with self.conn:   # request 101 turns out to be an eindassessment
            for code in SKILLS:
                if code != "PL":
                    self.conn.execute("INSERT INTO evaluations (student_id, skill, kind, level, date, review_request_id, "
                                      "review_request_title, review_request_status, text) "
                                      "VALUES (2, ?, 'self', '2', ?, 101, 'Assessment', 'scored', '<p>x</p>')", (code, day(20)))
        for t in embeddings.themes(self.conn, "PL")["themes"]:   # hidden right away
            self.assertNotIn(101, {i["request_id"] for i in t["items"]})
        self.client.post("/themas/indelen")
        self.assertEqual(self.indexer.status()["error"], "")
        self.assertFalse([k for k in self.rows() if k[0] == 101])                      # and removed
        self.assertFalse(any(101 in {m[0] for m in json.loads(r[0])}
                             for r in self.conn.execute("SELECT members FROM emb_themes")))

    def test_own_themes_stay_and_new_assessments_are_grouped(self):   # 062, F6, F9
        self.twelve_and_a_mix()
        self.run_round()
        embeddings.add_theme(self.db_path, "PL", "Afstemming", "afstemming opdrachtgever wensen")
        for t in embeddings.themes(self.conn, "PL")["themes"]:
            if t["name"] != "Afstemming":
                embeddings.delete_theme(self.db_path, "PL", t["number"])
        with self.conn:
            self.evaluation(140, 3, "PL", "Nieuw werk", 3, ME, "2", "Nieuwe toelichting over afstemming opdrachtgever wensen")
        self.run_round()
        names = [t["name"] for t in embeddings.themes(self.conn, "PL")["themes"]]
        self.assertEqual(names, ["Afstemming"])                              # no automatic themes again
        self.assertIn(140, {i["request_id"] for i in self.theme("PL", "Afstemming")["items"]})
        for t in embeddings.themes(self.conn, "PL")["themes"]:
            embeddings.delete_theme(self.db_path, "PL", t["number"])
        self.run_round()
        self.assertEqual(embeddings.themes(self.conn, "PL")["themes"], [])   # all deleted stays deleted

    def test_page(self):   # 062, F1, F4, F8
        self.twelve_and_a_mix()
        self.run_round()
        first = embeddings.themes(self.conn, "PL")["themes"][0]
        html = self.client.get("/themas").get_data(as_text=True)
        for text in ("Thema's", "automatisch voorstel", "Opnieuw indelen", "Thema toevoegen", 'id="thema-PL"', "Toon alle ("):
            self.assertIn(text, html)
        confirm = self.client.get(f"/themas?verwijder=PL-{first['number']}").get_data(as_text=True)
        self.assertIn(f"Thema \"{first['name']}\" verwijderen bij PL?", confirm.replace("&#34;", '"').replace("&quot;", '"'))
        edit = self.client.get(f"/themas?bewerk=PL-{first['number']}").get_data(as_text=True)
        self.assertIn('name="omschrijving"', edit)
        response = self.client.post("/themas/PL/toevoegen", data={"naam": "  "})
        self.assertIn("fout=", response.headers["Location"])
        self.assertFalse(embeddings.is_own(self.db_path, "PL"))
        self.assertEqual(self.client.post("/themas/XX/toevoegen", data={"naam": "x"}).status_code, 404)
        self.assertEqual(self.client.post("/themas/PL/99/verwijderen").status_code, 404)
        page = self.client.get("/evaluaties/30").get_data(as_text=True)
        self.assertIn("Thema's beheren", page)
        self.assertIn("/themas#thema-PL", page)
        self.assertIn('href="/themas"', self.client.get("/instellingen/ollama").get_data(as_text=True))

    def test_kmeans_is_stable(self):
        vectors = [embeddings.unpack(embeddings.pack(vector(t))) for t in ["plannen sprint burndown"] * 4 + ["klant wensen gesprek"] * 4]
        groups = embeddings.kmeans(vectors, 2)
        self.assertEqual(sorted(sorted(g[0]) for g in groups), [[0, 1, 2, 3], [4, 5, 6, 7]])
        self.assertEqual(groups, embeddings.kmeans(vectors, 2))

    # Removing ---------------------------------------------------------------------------------------

    def test_deleting_a_student_removes_the_embeddings(self):   # Privacy
        self.run_round()
        with self.conn:
            self.conn.execute("DELETE FROM students WHERE id = 1")
        for table in ("emb_evaluations", "emb_evidence", "emb_chunks"):
            self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE student_id = 1").fetchone()[0], 0)

    def test_backup_keeps_and_reset_removes(self):   # 5, spec 014
        self.run_round()
        db_setting = "INSERT INTO settings (key, value) VALUES (?, 'qwen3-embedding:0.6b')"
        with self.conn:
            self.conn.execute(db_setting, (embeddings.S_MODEL,))
        copy = reset.backup(self.db_path)
        backup = sqlite3.connect(copy)
        self.assertGreater(backup.execute("SELECT COUNT(*) FROM emb_chunks").fetchone()[0], 0)
        backup.close()
        reset._empty_database(self.db_path)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM emb_chunks").fetchone()[0], 0)
        self.assertEqual(self.conn.execute("SELECT value FROM settings WHERE key = ?", (embeddings.S_MODEL,)).fetchone()[0],
                         "qwen3-embedding:0.6b")

    # F9 -----------------------------------------------------------------------------------------------

    def test_wizard_card(self):   # F9
        html = self.client.get("/instellingen/ai-advies").get_data(as_text=True)
        self.assertIn("Embeddingmodel</span> Voor vergelijkbaar werk (Ollama)", html)
        self.assertIn("bge-m3", html)
        self.client.post("/instellingen/ai-advies/embeddings", data={"model": "qwen3-embedding:0.6b"})
        self.assertEqual(embeddings.model_name(self.db_path), "qwen3-embedding:0.6b")
        self.assertEqual(self.client.post("/instellingen/ai-advies/embeddings", data={"model": "x y"}).status_code, 400)


class ChunkCase(unittest.TestCase):
    def test_chunks(self):
        self.assertEqual(embeddings.chunks(""), [])
        self.assertEqual(embeddings.chunks("kort\n\nook kort"), ["kort\n\nook kort"])
        parts = embeddings.chunks("a" * 4000, size=1600, overlap=200)
        self.assertTrue(all(len(p) <= 1600 for p in parts))
        self.assertEqual(sum(len(p) for p in parts) - 200 * (len(parts) - 1), 4000)


if __name__ == "__main__":
    unittest.main()
