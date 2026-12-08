import unittest

from src.privacy.scanner import scan, verhoeff_valid

# Dummy test values only. The Aadhaar-format number below is generated to pass the
# checksum and is not taken from any real record.
DUMMY_AADHAAR = "2341 2341 2346"


class TestPrivacyScanner(unittest.TestCase):
    def kinds(self, text):
        return [f.kind for f in scan(text)]

    def test_verhoeff(self):
        self.assertTrue(verhoeff_valid("234123412346"))
        self.assertFalse(verhoeff_valid("234123412345"))

    def test_valid_aadhaar_is_flagged_and_masked(self):
        f = scan(f"Aadhaar: {DUMMY_AADHAAR}")[0]
        self.assertEqual(f.kind, "AADHAAR")
        self.assertEqual(f.masked, "********2346")
        self.assertNotIn("2341", f.masked)

    def test_invalid_checksum_is_not_aadhaar(self):
        self.assertNotIn("AADHAAR", self.kinds("Ref no. 2341 2341 2345"))

    def test_pan(self):
        self.assertIn("PAN", self.kinds("PAN ABCPE1234F of the applicant"))

    def test_mobile_and_email(self):
        kinds = self.kinds("Call +91 98765 43210 or write to someone@example.com")
        self.assertIn("MOBILE", kinds)
        self.assertIn("EMAIL", kinds)

    def test_aadhaar_not_double_counted_as_mobile(self):
        self.assertEqual(self.kinds(f"ID {DUMMY_AADHAAR}"), ["AADHAAR"])

    def test_sexual_offence_matter_warns(self):
        self.assertIn("PROTECTED_IDENTITY", self.kinds("FIR under Section 376 IPC"))
        self.assertIn("PROTECTED_IDENTITY", self.kinds("offence under Section 64 BNS"))

    def test_pocso_and_juvenile_warn(self):
        self.assertIn("PROTECTED_IDENTITY", self.kinds("case under the POCSO Act"))
        self.assertIn("PROTECTED_IDENTITY", self.kinds("child in conflict with law"))

    def test_clean_text(self):
        self.assertEqual(scan("Petition challenging a tender condition under Article 226."), [])


if __name__ == "__main__":
    unittest.main()
