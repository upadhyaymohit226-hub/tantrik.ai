import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from ui.stages.mock_data import build_fallback_questions, build_resume_data


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class TantrikAppTests(unittest.TestCase):
    def test_intro_button_advances_to_upload_stage(self):
        app = AppTest.from_file(str(APP_PATH)).run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "intro")
        next(button for button in app.button if button.label == "✨ Parse My Resume").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "upload")
        self.assertEqual(app.get("file_uploader")[0].label, "Drop your resume here")
        next(button for button in app.button if button.key == "upload_back").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "intro")

    def test_local_resume_adapter_creates_five_factual_prompts(self):
        pages = [
            (
                1,
                "EXPERIENCE\n"
                "Software Engineer, Example Co. | 2022-2025\n"
                "Built a Python service that reduced processing time by 30%.\n"
                "SKILLS\nPython, SQL, communication",
            )
        ]
        data = build_resume_data("resume.pdf", pages, "Python SQL")
        questions = build_fallback_questions(data, question_count=5)

        self.assertEqual(len(questions), 5)
        self.assertEqual(data["skills"][0]["name"], "Python")
        self.assertEqual(data["experience"][0]["duration"], "2022-2025")
        self.assertIn("reduced processing time by 30%", data["highlights"][0])
        self.assertTrue(all(item["source"] == "resume.pdf" for item in questions))

    def test_reveal_stage_renders_resume_chat_and_insights(self):
        pages = [
            (
                1,
                "EXPERIENCE\n"
                "Software Engineer, Example Co. | 2022-2025\n"
                "Built a Python service that reduced processing time by 30%.\n"
                "SKILLS\nPython, SQL, communication",
            )
        ]
        app = AppTest.from_file(str(APP_PATH))
        app.session_state["stage"] = "reveal"
        app.session_state["resume_data"] = build_resume_data("resume.pdf", pages, "Python SQL")
        app.session_state["resume_bytes"] = b"resume bytes"
        app.session_state["resume_filename"] = "resume.pdf"
        app.run(timeout=20)

        self.assertFalse(app.exception, app.exception)
        self.assertIn("Ask anything about your experience", [item.value for item in app.subheader])
        self.assertTrue(app.chat_input)
        self.assertTrue(any(button.label == "🎤 Start Mock Interview" for button in app.button))
        next(button for button in app.button if button.key == "reveal_back").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "upload")

    def test_reveal_chat_stores_grounded_answer_in_selected_session(self):
        app = AppTest.from_file(str(APP_PATH))
        app.session_state["stage"] = "reveal"
        app.session_state["resume_data"] = build_resume_data(
            "resume.txt",
            [(None, "Built a Python service that reduced processing time by 30%.")],
        )
        app.session_state["resume_bytes"] = b"resume bytes"
        app.session_state["resume_filename"] = "resume.txt"
        source = SimpleNamespace(
            chunk=SimpleNamespace(source="resume.txt", page=None)
        )
        fake_rag = SimpleNamespace(
            answer=lambda question, history: ("A resume-grounded answer.", [source])
        )
        app.session_state["resume_rag"] = fake_rag
        app.run(timeout=20)
        self.assertFalse(app.exception, app.exception)

        app.chat_input[0].set_value("What did I build?").run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        active_id = app.session_state["active_chat_id"]
        messages = app.session_state["chats"][active_id]["messages"]
        self.assertEqual(messages[-1]["content"], "A resume-grounded answer.")
        self.assertEqual(messages[-1]["sources"], ["resume.txt"])

    def test_quiz_stage_loads_local_questions_when_llm_is_unavailable(self):
        app = AppTest.from_file(str(APP_PATH))
        app.session_state["stage"] = "quiz"
        app.session_state["resume_data"] = build_resume_data(
            "resume.txt",
            [(None, "Built a Python service that reduced processing time by 30%.")],
        )
        app.session_state["resume_bytes"] = b"resume bytes"
        app.session_state["resume_filename"] = "resume.txt"
        with patch("ui.stages.backend.has_llm_credentials", return_value=False):
            app.run(timeout=20)

        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "quiz")
        self.assertEqual(len(app.session_state["questions"]), 5)
        self.assertEqual(app.session_state["question_source"], "resume-text fallback")
        self.assertTrue(any(button.label == "Submit Answer" for button in app.button))
        next(button for button in app.button if button.key == "quiz_back").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "reveal")

    def test_interview_submission_reaches_results_and_supports_retry(self):
        app = AppTest.from_file(str(APP_PATH))
        app.session_state["stage"] = "quiz"
        app.session_state["resume_data"] = build_resume_data(
            "resume.txt",
            [(None, "Built a Python service that reduced processing time by 30%.")],
        )
        app.session_state["resume_filename"] = "resume.txt"
        app.session_state["questions"] = [
            {
                "question": "What did you build?",
                "hint": "Describe your contribution.",
                "answer": "Built a Python service.",
                "source": "resume.txt",
            }
        ]
        app.session_state["q_index"] = 0
        app.session_state["answers"] = []
        app.run(timeout=20)
        self.assertFalse(app.exception, app.exception)

        app.text_area(key="ans_0").set_value("I built a Python service.")
        app.run(timeout=20)
        next(button for button in app.button if button.label == "Submit Answer").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "result")
        self.assertTrue(any(metric.label == "Interview Score · Demo practice" for metric in app.metric))

        next(button for button in app.button if button.label == "↻ Retry interview").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "quiz")
        self.assertEqual(app.session_state["answers"], [])

    def test_result_home_button_resets_the_session(self):
        app = AppTest.from_file(str(APP_PATH))
        app.session_state["stage"] = "result"
        app.session_state["resume_filename"] = "resume.pdf"
        app.session_state["resume_data"] = {"filename": "resume.pdf"}
        app.session_state["answers"] = []
        app.run(timeout=20)
        self.assertFalse(app.exception, app.exception)

        next(button for button in app.button if button.key == "result_home").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["stage"], "intro")
        self.assertIsNone(app.session_state["resume_data"])


if __name__ == "__main__":
    unittest.main()
