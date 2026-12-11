import unittest

from core.matching import find_matches, parse_keywords


class MatchingTests(unittest.TestCase):
    def test_keywords_are_normalized_and_deduplicated(self):
        self.assertEqual(parse_keywords(" Alpha, beta,ALPHA,, "), ["alpha", "beta"])

    def test_empty_and_oversized_input_is_rejected(self):
        for value in (" , , ", "x" * 2001):
            with self.subTest(value=value[:10]), self.assertRaises(ValueError):
                parse_keywords(value)

    def test_keyword_limits_are_enforced(self):
        with self.assertRaises(ValueError):
            parse_keywords(",".join(f"k{i}" for i in range(21)))
        with self.assertRaises(ValueError):
            parse_keywords("x" * 65)

    def test_case_insensitive_substring_matching(self):
        self.assertEqual(find_matches("A Beta topic", ["beta", "nope"]), ["beta"])


if __name__ == "__main__":
    unittest.main()
