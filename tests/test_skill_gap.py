import unittest

from genai.skill_gap import analyze_keywords, improvement_suggestions


class SkillGapTests(unittest.TestCase):
    def test_only_checks_terms_relevant_to_target_description(self):
        findings = analyze_keywords(
            "I built Python services and used SQL.",
            "We need Python, AWS, and stakeholder management.",
        )
        self.assertEqual(
            [(item.keyword, item.status) for item in findings],
            [
                ("Python", "Mentioned once"),
                ("AWS", "Not found"),
                ("stakeholder management", "Not found"),
            ],
        )

    def test_counts_common_skill_aliases(self):
        findings = analyze_keywords(
            "Built an NLP system using natural language processing.",
            "Looking for natural language processing experience.",
        )
        self.assertEqual(findings[0].keyword, "natural language processing")
        self.assertEqual(findings[0].mentions, 2)

    def test_suggestions_do_not_treat_missing_terms_as_missing_skills(self):
        findings = analyze_keywords("Built an app.", "Need AWS and Python.")
        suggestions = improvement_suggestions("Built an app.", findings)
        self.assertIn("Verify these relevant terms", suggestions[0])
        self.assertIn("Do not estimate metrics", " ".join(suggestions))

    def test_general_check_uses_resume_evidence_terms(self):
        findings = analyze_keywords("Led a project and improved delivery by 20%.")
        self.assertTrue(findings)
        self.assertFalse(any(item.keyword == "Python" for item in findings))


if __name__ == "__main__":
    unittest.main()
