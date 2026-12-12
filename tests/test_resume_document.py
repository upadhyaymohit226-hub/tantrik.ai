import unittest
from io import BytesIO
from zipfile import ZipFile

from genai.resume_document import chunk_resume, extract_resume


class ResumeDocumentTests(unittest.TestCase):
    def test_extracts_utf8_text_without_writing_a_file(self):
        pages = extract_resume("resume.txt", "Résumé: built a search tool".encode("utf-8"))
        self.assertEqual(pages, [(None, "Résumé: built a search tool")])

    def test_extracts_text_from_docx_without_writing_a_file(self):
        document = BytesIO()
        xml = (
            b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            b"<w:body><w:p><w:r><w:t>Built a resume search tool</w:t></w:r></w:p>"
            b"</w:body></w:document>"
        )
        with ZipFile(document, "w") as archive:
            archive.writestr("word/document.xml", xml)

        pages = extract_resume("resume.docx", document.getvalue())

        self.assertEqual(pages, [(None, "Built a resume search tool")])

    def test_rejects_empty_or_unsupported_uploads(self):
        with self.assertRaisesRegex(ValueError, "No selectable text"):
            extract_resume("resume.txt", b"")
        with self.assertRaisesRegex(ValueError, "Upload a PDF"):
            extract_resume("resume.doc", b"not supported")

    def test_chunks_keep_page_sources_and_overlap(self):
        pages = [(2, "one two three four five six seven")]
        chunks = chunk_resume(pages, "resume.pdf", chunk_words=4, overlap_words=1)
        self.assertEqual([chunk.page for chunk in chunks], [2, 2])
        self.assertEqual(chunks[0].text, "one two three four")
        self.assertEqual(chunks[1].text, "four five six seven")
        self.assertEqual(chunks[0].source, "resume.pdf")

    def test_rejects_invalid_chunk_sizes(self):
        with self.assertRaisesRegex(ValueError, "overlap_words"):
            chunk_resume([(None, "some words")], "resume.txt", chunk_words=4, overlap_words=4)


if __name__ == "__main__":
    unittest.main()
