"""Tests for spec 054: Markdown in the AI advice (dashboard/markdown_text.py). Invented example text."""

import unittest

from markupsafe import Markup

from dashboard import create_app, markdown_text


def ai(text):
    return str(markdown_text.to_html(text, line_breaks=True, heading="h4"))


class MarkdownTextCase(unittest.TestCase):
    def test_bold_italic_code(self):   # F1, F2
        html = ai("Dit is **sterk** en *mooi* met `git push`.")
        self.assertEqual(html, "<p>Dit is <strong>sterk</strong> en <em>mooi</em> met <code>git push</code>.</p>")

    def test_headings_lists_and_rule(self):   # F2
        html = ai("## Onderbouwing\n- eerste punt\n* tweede punt\n• derde punt\n\n1. stap een\n2) stap twee\n\n---\nKlaar.")
        self.assertIn("<h4>Onderbouwing</h4>", html)
        self.assertIn("<ul><li>eerste punt</li><li>tweede punt</li><li>derde punt</li></ul>", html)
        self.assertIn("<ol><li>stap een</li><li>stap twee</li></ol>", html)
        self.assertIn("<hr>", html)
        self.assertIn("<p>Klaar.</p>", html)

    def test_list_types_switch_without_blank_line(self):   # F2
        html = ai("1. een\n- los")
        self.assertIn("<ol><li>een</li></ol>\n<ul><li>los</li></ul>", html)

    def test_paragraphs_and_line_breaks(self):   # F2
        html = ai("Regel een\nregel twee\n\nNieuwe alinea")
        self.assertEqual(html, "<p>Regel een<br>\nregel twee</p>\n<p>Nieuwe alinea</p>")

    def test_html_and_links_stay_text(self):   # F3
        html = ai('<script>alert(1)</script> <b>x</b> [klik](javascript:alert(1)) ![plaatje](http://x/y.png)')
        self.assertNotIn("<script>", html)
        self.assertNotIn("<b>", html)
        self.assertNotIn("<a ", html)
        self.assertNotIn("<img", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("[klik](javascript:alert(1))", html)

    def test_code_span_is_not_formatted(self):   # F3
        self.assertIn("<code>**niet vet** &lt;i&gt;</code>", ai("`**niet vet** <i>`"))

    def test_unknown_markup_stays_readable(self):   # F4
        self.assertEqual(ai("3 * 4 = 12"), "<p>3 * 4 = 12</p>")
        self.assertEqual(ai("a*b*c"), "<p>a*b*c</p>")
        table = ai("| Vaardigheid | Niveau |\n|---|---|\n| PL | 2 |")
        self.assertIn("| PL | 2 |", table)
        self.assertIn("&gt; citaat", ai("> citaat"))

    def test_empty(self):
        self.assertEqual(ai(None), "")
        self.assertIsInstance(markdown_text.to_html(""), Markup)

    def test_template_filter(self):   # F1, F5: the filter works on stored text when it is shown
        app = create_app(":memory:")
        with app.app_context():
            html = app.jinja_env.from_string("{{ t|markdown }}").render(t="**vet** <i>")
        self.assertEqual(html, "<p><strong>vet</strong> &lt;i&gt;</p>")


if __name__ == "__main__":
    unittest.main()
