import unittest

from src.verification.citation_parser import extract_citations, verify_citations_against_dataset


class TestCitationParser(unittest.TestCase):
    def test_extracts_scc_air_and_neutral_citations(self):
        text = "See (1978) 1 SCC 248, AIR 1973 SC 1461 and 2023 INSC 1014."
        found = {c["citation"]: c["reporter"] for c in extract_citations(text)}
        self.assertEqual(found["(1978) 1 SCC 248"], "SCC")
        self.assertEqual(found["AIR 1973 SC 1461"], "AIR")
        self.assertEqual(found["2023 INSC 1014"], "INSC")

    def test_citation_in_index_is_verified(self):
        results = verify_citations_against_dataset("Maneka Gandhi, (1978) 1 SCC 248")
        self.assertEqual(results[0].status, "VERIFIED")

    def test_citation_not_in_index_is_blocked(self):
        results = verify_citations_against_dataset("(2021) 14 SCC 992")
        self.assertEqual(results[0].status, "UNVERIFIED_BLOCKED")


if __name__ == "__main__":
    unittest.main()
