"""Tests for spec 046: an open evaluation sent to the user (blue) or to a colleague (purple),
and the colours in Instellingen. All names are invented."""

import re
import unittest
from datetime import date

from dashboard import overview, progress, timeline
from dashboard.portflow_fetch import open_reviewers, request_status
from tests.test_fetch import FetchTestCase, item
from tests.test_student_page import StudentPageCase
from tests.test_timeline import week_totals

PERIOD = (date(2026, 9, 1), date(2027, 1, 31))


def own(skill, day, rid):
    """A self-evaluation: the student handed in a request."""
    return {"skill": skill, "kind": "self", "level": None, "date": day, "assessor": None,
            "review_request_id": rid, "review_request_status": "submitted", "review_request_title": "Verzoek"}


class TestRule(unittest.TestCase):   # F1
    def cells(self, rows, to_me):
        return progress.student_progress(rows, semester=3, period=PERIOD, requests_to_me=to_me).cells

    def test_acceptance(self):
        cells = self.cells([own("OC", "2026-10-01", 1), own("PL", "2026-10-02", 2)], {1})
        self.assertTrue(cells["OC"].pending.to_me)
        self.assertEqual(cells["OC"].pending.kind, "pending")
        self.assertFalse(cells["PL"].pending.to_me)
        self.assertEqual(cells["PL"].pending.kind, "pending_other")

    def test_never_fetched_counts_as_to_me(self):
        cells = self.cells([own("PL", "2026-10-02", 2)], None)
        self.assertTrue(cells["PL"].pending.to_me)

    def test_fetched_but_none_to_me(self):
        cells = self.cells([own("PL", "2026-10-02", 2)], set())
        self.assertFalse(cells["PL"].pending.to_me)

    def test_what_counts_stays_the_same(self):   # F8
        cells = self.cells([own("PL", "2026-10-02", 2)], set())
        self.assertEqual(cells["PL"].count, 0)
        self.assertEqual(cells["PL"].text, "?")


class PageCase(StudentPageCase):
    def to_me(self, *request_ids):
        conn = self.conn()
        with conn:
            for rid in request_ids:
                conn.execute("INSERT INTO received_requests (review_request_id, title, status) VALUES (?, 'Verzoek', 'not_started')",
                             (rid,))
        conn.close()

    def setUp(self):
        super().setUp()
        self.add("OC", "assessed", "2026-09-20", level="1", rid=1)
        self.add("OC", "self", "2026-10-05", rid=7, status="submitted")    # to me
        self.add("PL", "self", "2026-10-06", rid=8, status="submitted")    # to a colleague
        self.to_me(7)


class TestTables(PageCase):   # F2, F3, F4
    def test_acceptance_cell_colours(self):
        html = self.html("/")
        oc = re.search(r'data-live="cell-1-OC">.*?</td>', html, re.S).group(0)
        pl = re.search(r'data-live="cell-1-PL">.*?</td>', html, re.S).group(0)
        self.assertIn("has-pending", oc)
        self.assertNotIn("pending-other", oc)
        self.assertIn("has-pending pending-other", pl)
        self.assertIn("ingediend bij jou", oc)                 # F3
        self.assertIn("ingediend bij een collega", pl)

    def test_student_page_and_overview_use_the_same_cell(self):
        for path in ("/studenten/1", "/?wie=iedereen"):
            self.assertIn("has-pending pending-other", self.html(path), path)

    def test_legend_has_two_items(self):   # F4
        html = self.html("/")
        self.assertIn('value="pending_other"', html)
        self.assertIn("ingediend bij mij", html)
        self.assertIn("ingediend bij collega", html)

    def test_tick_off_only_the_colleague(self):   # F4 acceptance
        self.client.post("/studenten/kleuren", data={"kleur": ["n0", "n1", "n2", "pending"], "next": "/"})
        conn = self.conn()
        self.assertEqual(overview.colours_off(conn), ["pending_other"])
        conn.close()
        html = self.html("/")
        self.assertIn("colour-off-pending_other", html)
        self.assertNotIn("colour-off-pending ", html)

    def test_hcai_place_is_purple(self):   # F5
        overview.save_level_scheme(self.conn(), "hcai")
        html = self.html("/")
        pl = re.search(r'data-live="cell-1-PL">.*?</td>', html, re.S).group(0)
        self.assertIn("moment-pending pending-other", pl)
        self.assertIn('value="pending_other"', html)

    def test_scheme_renamed(self):   # F5
        self.assertIn("Geen kleuren, alleen ingediend gekleurd", self.html("/instellingen"))


class TestCharts(PageCase):   # F6: the chart on Evaluaties shows both; F7: the student page only "bij mij"
    def test_acceptance_week_counts_both(self):
        weeks = week_totals(timeline.swarm([self.row()], *PERIOD))
        self.assertEqual(sum(w["pending"] for w in weeks), 1)            # OC to me
        self.assertEqual(sum(w["pending_other"] for w in weeks), 1)      # PL to a colleague (purple again, 2026-12-02)
        week = next(w for w in weeks if w["pending"])
        self.assertEqual(week["total"], week["achieved"] + week["pending"] + week["pending_other"])

    def test_chart_shows_colleague_in_purple(self):
        html = self.html("/?wie=iedereen")
        chart = html.split('data-live="week-chart"')[1]
        # spec 056: one dot each, in the colour of the group; the status is in the tooltip
        self.assertIn("OC Overzicht creëren · ? · ingediend bij jou", chart)
        self.assertRegex(chart, r"PL Plannen · \? · ingediend bij (een collega|[A-Z])")
        self.assertIn("ingediend bij collega (?)", chart)                # the tick of spec 051

    def test_student_blocks_both(self):   # F7 (2026-12-02): purple blocks again
        week = next(w for w in timeline.student_weeks(self.row(), *PERIOD) if w["pending"])
        self.assertEqual([(b["label"], b["category"]) for b in week["pending"]], [("OC ?", "pending")])
        self.assertIn("ingediend bij jou", week["pending"][0]["tip"])
        other = next(w for w in timeline.student_weeks(self.row(), *PERIOD) if w["pending_other"])
        self.assertEqual([(b["label"], b["category"]) for b in other["pending_other"]], [("PL ?", "pending_other")])
        categories = [b["category"] for b in other["blocks"]]
        self.assertEqual(categories[-2:], ["pending_other", "pending"])   # bottom to top: purple below blue
        html = self.html("/studenten/1")
        self.assertIn("skill-block skill-pending_other", html)
        self.assertIn("ingediend bij collega (?)", html)


class TestWeekKinds(PageCase):   # spec 051
    def test_hidden_kind_left_out_of_total(self):   # F2
        swarm = timeline.swarm([self.row()], *PERIOD, hidden=["pending_other"])
        weeks = week_totals(swarm)
        self.assertEqual(sum(w["pending_other"] for w in weeks), 0)
        self.assertEqual(swarm["all"], len(swarm["dots"]) + 1)
        blocks = timeline.student_weeks(self.row(), *PERIOD, hidden=["achieved"])
        self.assertEqual(sorted(b["category"] for w in blocks for b in w["blocks"]), ["pending", "pending_other"])

    def test_three_ticks_on_both_pages(self):   # F1
        for path in ("/?wie=iedereen", "/studenten/1"):
            html = self.html(path)
            self.assertEqual(len(re.findall(r'name="soort" value="[a-z_]+" checked', html)), 3, path)

    def test_one_choice_kept_after_restart(self):   # F4, F5
        response = self.client.post("/evaluaties/grafiek", data={"soort": ["pending", "pending_other"], "next": "/evaluaties"})
        self.assertEqual(response.headers["Location"], "/evaluaties")
        self.assertEqual(timeline.hidden_kinds(self.conn()), ["achieved"])
        html = self.html("/studenten/1")
        self.assertIn('name="soort" value="achieved" >', html)
        self.assertNotIn("skill-block skill-product", html)
        self.assertNotIn("skill-block skill-social", html)

    def test_everything_off(self):   # F3
        self.client.post("/evaluaties/grafiek", data={"next": "/"})
        for path in ("/?wie=iedereen", "/studenten/1"):
            html = self.html(path)
            self.assertIn("Alle soorten staan uit. Zet een vinkje aan om evaluaties te zien.", html)
            self.assertIn('name="soort" value="pending"', html)

    def test_foreign_next_is_refused(self):   # F5
        response = self.client.post("/evaluaties/grafiek", data={"soort": ["pending"], "next": "//example.com"})
        self.assertEqual(response.headers["Location"], "/")   # spec 056: the beeswarm is on Overzicht


class TestColours(PageCase):   # F9
    def test_defaults_and_no_style(self):
        conn = self.conn()
        self.assertEqual(overview.submitted_colours(conn), overview.SUBMITTED_DEFAULTS)
        conn.close()
        self.assertNotIn("--other-bg", self.html("/"))
        html = self.html("/instellingen")
        self.assertIn('name="other_bg" value="#e4daf3"', html)
        self.assertIn("Standaardkleuren", html)

    def test_acceptance_choose_and_reset(self):
        form = dict(overview.SUBMITTED_DEFAULTS, other_bg="#F8DFC8")
        response = self.client.post("/instellingen/kleuren-ingediend", data=form)
        self.assertEqual(response.status_code, 302)
        for path in ("/", "/?wie=iedereen", "/studenten/1"):
            self.assertIn("--other-bg: #f8dfc8;", self.html(path), path)
        self.assertIn('name="other_bg" value="#f8dfc8"', self.html("/instellingen"))
        self.client.post("/instellingen/kleuren-ingediend", data={"actie": "standaard"})
        self.assertNotIn("--other-bg", self.html("/"))
        conn = self.conn()
        self.assertEqual(overview.submitted_colours(conn)["other_bg"], "#e4daf3")
        conn.close()

    def test_bad_value_keeps_the_default(self):
        self.client.post("/instellingen/kleuren-ingediend", data=dict(overview.SUBMITTED_DEFAULTS, me_q="rood; x"))
        conn = self.conn()
        self.assertEqual(overview.submitted_colours(conn)["me_q"], "#1f4a9a")
        conn.close()

    def test_bar_colour_is_lighter(self):
        self.assertEqual(overview.bar_colour("#000000", 0.5), "#808080")
        self.assertEqual(overview.bar_colour("#ffffff"), "#ffffff")



def request(rid, not_started=0, in_progress=0, submitted=1, denied=0):
    """A review request as GET /portfolios/{id}/progress-review/requests gives it (API §4.12)."""
    return {"id": rid, "scored": True, "not_started_invitations_count": not_started,
            "in_progress_invitations_count": in_progress, "submitted_invitations_count": submitted,
            "denied_invitations_count": denied}


class TestRequestStatus(unittest.TestCase):   # F10
    def test_counts(self):
        self.assertEqual(request_status(request(1, not_started=1)), "not_started")
        self.assertEqual(request_status(request(1, in_progress=1, not_started=1)), "in_progress")
        self.assertEqual(request_status(request(1, not_started=1, denied=1)), "not_started")   # another reviewer still open
        self.assertEqual(request_status(request(1, denied=1)), "denied")
        self.assertEqual(request_status(request(1, submitted=2)), "scored")
        self.assertIsNone(request_status({"id": 1}))


class TestFetchStatus(FetchTestCase):   # F10
    def setUp(self):
        super().setUp()
        self.student = self.add_student("Sem Bakker", [101], 11)
        self.skill_goals(101)
        # review_request_scored is true on every request, also an open one (API §4.5)
        self.api.items[(101, 1)] = (200, [item("self", "b", "2026-11-20", rid=7, scored=True)])

    def status(self):
        return self.sql("SELECT review_request_status FROM evaluations WHERE student_id = ?", (self.student,))[0][0]

    def test_acceptance_open_with_a_colleague(self):
        self.api.requests_by_portfolio[101] = (200, [request(7, not_started=1, submitted=1)])
        self.fetcher.start()
        self.assertEqual(self.status(), "not_started")
        rows = [dict(r) for r in self.rows()]
        cell = progress.student_progress(rows, semester=3, period=PERIOD, requests_to_me=set()).cells["OC"]
        self.assertEqual((cell.text, cell.pending.kind), ("?", "pending_other"))

    def test_denied_by_the_colleague_gives_no_question_mark(self):
        self.api.requests_by_portfolio[101] = (200, [request(7, denied=1)])
        self.fetcher.start()
        self.assertEqual(self.status(), "denied")
        cell = progress.student_progress([dict(r) for r in self.rows()], semester=3, period=PERIOD,
                                         requests_to_me=set()).cells["OC"]
        self.assertIsNone(cell.pending)

    def test_request_status_wins_over_the_requests_to_me(self):
        self.api.invitations = [{"review_request_id": 7, "status": "submitted"}]   # my part is done
        self.api.requests_by_portfolio[101] = (200, [request(7, not_started=1, submitted=2)])   # a colleague still open
        self.fetcher.start()
        self.assertEqual(self.status(), "not_started")

    def test_failed_call_falls_back(self):
        self.api.invitations = [{"review_request_id": 7, "status": "in_progress"}]
        self.api.requests_by_portfolio[101] = (500, None)
        self.fetcher.start()
        self.assertEqual(self.status(), "in_progress")   # from the requests to the user
        self.assertEqual(self.sql("SELECT COUNT(*) FROM evaluations WHERE student_id = ?", (self.student,)), [(1,)])

    def rows(self):
        import sqlite3
        conn = sqlite3.connect(self.database)
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute("SELECT * FROM evaluations WHERE student_id = ?", (self.student,)).fetchall()
        finally:
            conn.close()


class TestToMeOnlyWhileMyPartIsOpen(PageCase):   # F1, sharpened with F10
    def test_my_part_submitted_is_purple(self):
        conn = self.conn()
        with conn:
            conn.execute("UPDATE received_requests SET status = 'submitted' WHERE review_request_id = 7")
        conn.close()
        oc = re.search(r'data-live="cell-1-OC">.*?</td>', self.html("/"), re.S).group(0)
        self.assertIn("pending-other", oc)



def results(*reviewers, requester=11):
    """A request as GET …/progress-review/requests/{id}/results gives it (API §4.14)."""
    return {"id": 7, "requester": {"id": requester, "name": "Sem Bakker"},
            "reviewers": [{"reviewer": {"id": rid, "name": name}, "status": status} for rid, name, status in reviewers]}


class TestReviewerNames(unittest.TestCase):   # F11
    def test_only_open_reviewers_without_the_student(self):
        data = results((30, "Ruben de Haan", "not_started"), (11, "Sem Bakker", "submitted"), (31, "Fleur Dijk", "submitted"),
                       (32, "Joost  Visser", "in_progress"), (11, "Sem Bakker", "not_started"))
        self.assertEqual(open_reviewers(data), ["Ruben de Haan", "Joost Visser"])
        self.assertEqual(open_reviewers(None), [])

    def test_text(self):
        row = own("PL", "2026-10-02", 2)
        cell = lambda names, to_me, user=None: progress.student_progress(
            [dict(row, open_reviewers=names)], semester=3, period=PERIOD,
            requests_to_me={2} if to_me else set(), user_name=user).cells["PL"].pending
        self.assertEqual(cell('["Ruben de Haan"]', False).submitted_to, "ingediend bij Ruben de Haan")
        self.assertEqual(cell('["Ruben de Haan", "Marieke Ploeg"]', True, "Marieke  Ploeg").submitted_to,
                         "ingediend bij jou en Ruben de Haan")
        self.assertEqual(cell('["A B", "C D", "E F"]', False).submitted_to, "ingediend bij A B, C D en E F")
        self.assertEqual(cell(None, False).submitted_to, "ingediend bij een collega")
        self.assertEqual(cell("kapot", True).submitted_to, "ingediend bij jou")


class TestFetchReviewers(FetchTestCase):   # F11
    def setUp(self):
        super().setUp()
        self.student = self.add_student("Sem Bakker", [101], 11)
        self.skill_goals(101)
        self.api.items[(101, 1)] = (200, [item("self", "b", "2026-11-20", rid=7), item("self", "b", "2026-10-01", rid=6),
                                          item("coach", "b", "2026-10-05", rid=6)])
        self.api.requests_by_portfolio[101] = (200, [request(7, not_started=1), request(6, submitted=2)])

    def stored(self):
        return dict(self.sql("SELECT review_request_id, open_reviewers FROM evaluations WHERE student_id = ? AND kind = 'self'",
                             (self.student,)))

    def test_acceptance_names_of_an_open_request(self):
        self.api.results[7] = (200, results((30, "Ruben de Haan", "not_started"), (11, "Sem Bakker", "submitted")))
        self.fetcher.start()
        self.assertEqual(self.stored(), {7: '["Ruben de Haan"]', 6: None})
        self.assertNotIn(("results", 101, 6), self.api.calls)   # only for open requests

    def test_failed_call_leaves_the_names_out(self):
        self.api.results[7] = (500, None)
        self.fetcher.start()
        self.assertEqual(self.stored(), {7: None, 6: None})
        self.assertEqual(self.sql("SELECT review_request_status FROM evaluations WHERE review_request_id = 7"), [("not_started",)])


class TestReviewerOnPages(PageCase):   # F11 acceptance, and spec 033
    def setUp(self):
        super().setUp()
        conn = self.conn()
        with conn:
            conn.execute("UPDATE evaluations SET open_reviewers = '[\"Ruben de Haan\", \"Kim Peer\"]' WHERE review_request_id = 8")
        conn.close()

    def test_hover_and_block(self):
        pl = re.search(r'data-live="cell-1-PL">.*?</td>', self.html("/"), re.S).group(0)
        self.assertIn("pending-other", pl)
        self.assertIn("ingediend bij Ruben de Haan en Kim Peer", pl)
        self.assertIn("ingediend bij Ruben de Haan en Kim Peer", self.html("/studenten/1"))

    def test_hide_names_hides_a_student_reviewer(self):
        conn = self.conn()
        with conn:
            conn.execute("INSERT INTO staff (name, is_coach) VALUES ('Ruben de Haan', 1)")
        conn.close()
        from dashboard import hide_names
        hide_names.set_on(self.app, True)
        html = self.html("/")
        self.assertIn("Ruben de Haan", html)       # staff keep their name
        self.assertNotIn("Kim Peer", html)


if __name__ == "__main__":
    unittest.main()
