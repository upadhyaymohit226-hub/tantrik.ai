import unittest
from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "ui" / "aman.py"


class FakeResumeRAG:
    resume_text = "Built a Python service and led delivery."

    def __init__(self):
        self.histories = []

    def answer(self, question, history):
        self.histories.append(list(history))
        source = SimpleNamespace(
            chunk=SimpleNamespace(source="resume.txt", page=1)
        )
        return "A grounded answer.", [source]


class StreamlitUITests(unittest.TestCase):
    def _parsed_app(self):
        app = AppTest.from_file(str(APP_PATH))
        fake_rag = FakeResumeRAG()
        app.session_state["resume_rag"] = fake_rag
        app.session_state["resume_hash"] = "test-resume"
        app.session_state["resume_name"] = "resume.txt"
        app.run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        return app, fake_rag

    def test_landing_page_has_parse_action_and_feature_guidance(self):
        app = AppTest.from_file(str(APP_PATH)).run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        markdown = " ".join(element.value for element in app.markdown)
        self.assertIn("Know your resume by heart.", markdown)
        self.assertIn("Practice active recall", markdown)
        self.assertIn("See your evidence", markdown)
        self.assertTrue(any(button.label == "Parse resume" for button in app.button))

    def test_chat_answers_follow_up_questions_with_history(self):
        app, rag = self._parsed_app()
        app.chat_input[0].set_value("What did I build?").run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        app.chat_input[0].set_value("What was the outcome?").run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        messages = app.session_state["chats"][
            app.session_state["active_chat_id"]
        ]["messages"]
        self.assertEqual(messages[-1]["content"], "A grounded answer.")
        self.assertEqual(
            rag.histories[1],
            [
                {"role": "user", "content": "What did I build?"},
                {
                    "role": "assistant",
                    "content": "A grounded answer.",
                    "sources": ["resume.txt, page 1"],
                },
            ],
        )

    def test_sidebar_can_create_switch_rename_and_delete_chats(self):
        app, _rag = self._parsed_app()
        first_id = app.session_state["active_chat_id"]
        self.assertTrue(any(button.label == "＋ New chat" for button in app.button))

        next(button for button in app.button if button.key == "new_chat_button").click().run(
            timeout=20
        )
        self.assertFalse(app.exception, app.exception)
        second_id = app.session_state["active_chat_id"]
        self.assertNotEqual(first_id, second_id)

        app.selectbox[0].select(first_id).run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["active_chat_id"], first_id)

        app.text_input(key=f"chat_title_{first_id}").set_value("Project prep")
        next(
            button
            for button in app.button
            if button.key == f"FormSubmitter:manage_chat_form_{first_id}-Save name"
        ).click().run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(app.session_state["chats"][first_id]["title"], "Project prep")

        next(
            button
            for button in app.button
            if button.key == f"delete_chat_{first_id}"
        ).click().run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        self.assertNotIn(first_id, app.session_state["chats"])
        self.assertEqual(app.session_state["active_chat_id"], second_id)

        next(
            button
            for button in app.button
            if button.key == f"delete_chat_{second_id}"
        ).click().run(timeout=20)
        self.assertFalse(app.exception, app.exception)
        self.assertEqual(len(app.session_state["chats"]), 1)
        self.assertEqual(
            app.session_state["chats"][app.session_state["active_chat_id"]]["title"],
            "New chat",
        )


if __name__ == "__main__":
    unittest.main()
