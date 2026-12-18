import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import terms  # noqa: E402

T = [{"de": ["Jünter", "Juenter"], "ko": "윈터", "variants": ["뷘터", "귄터"], "note": "구단 마스코트"}]


class TermsTest(unittest.TestCase):
    def test_bracket_rule_fixes_the_word_before_the_original(self):
        self.assertEqual(terms.apply_terms("구단 마스코트 터(Jünter)가 왔다", T), "구단 마스코트 윈터(Jünter)가 왔다")
        self.assertEqual(terms.apply_terms("마스코트 **뷘터(Jünter)**가", T), "마스코트 **윈터(Jünter)**가")
        self.assertEqual(terms.apply_terms("마스코트인 귄터(Jünter)와", T), "마스코트인 윈터(Jünter)와")

    def test_known_wrong_spellings_in_a_text_with_the_original(self):
        self.assertEqual(terms.apply_terms("'귄터의 공놀이 교실(Jünters Ballschule)'", T), "'윈터의 공놀이 교실(Jünters Ballschule)'")

    def test_text_without_the_original_is_untouched(self):
        self.assertEqual(terms.apply_terms("귄터 네처는 전설이다", T), "귄터 네처는 전설이다")
        self.assertEqual(terms.apply_terms("마스코트 뷘터가 왔다", T), "마스코트 뷘터가 왔다")

    def test_a_person_named_gunter_netzer_is_kept_even_next_to_the_mascot(self):
        text = "귄터 네처와 마스코트 귄터(Jünter)가 함께했다"
        self.assertEqual(terms.apply_terms(text, T), "귄터 네처와 마스코트 윈터(Jünter)가 함께했다")

    def test_is_idempotent_and_handles_empty_input(self):
        once = terms.apply_terms("마스코트 터(Jünter)", T)
        self.assertEqual(terms.apply_terms(once, T), once)
        self.assertEqual(terms.apply_terms("", T), "")
        self.assertIsNone(terms.apply_terms(None, T))

    def test_rule_text_lists_the_terms(self):
        r = terms.rule_text(T)
        self.assertIn("Jünter / Juenter → 윈터", r)
        self.assertEqual(terms.rule_text([]), "")

    def test_the_shipped_file_fixes_the_mascot(self):
        self.assertIn("윈터", terms.apply_terms("구단 마스코트 뷘터(Jünter)"))


if __name__ == "__main__":
    unittest.main()
