"""Minimal, synthetic OOXML parts. No Word, renderer or third-party packages needed."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("guard", ROOT/"skills/wzy-mode/scripts/check_docx.py")
guard = module_from_spec(spec)
spec.loader.exec_module(guard)


def package(path, *, first="Title", second="Old", last="Cell", bold=True,
            style="11", margin=100, header="CV", extra="", media=b"bytes"):
    def p(text, b=False):
        flag = "<w:b/>" if b else ""
        return f"<w:p><w:r><w:rPr>{flag}</w:rPr><w:t>{text}</w:t></w:r></w:p>"
    document = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{p(first)}{p(second,bold)}{extra}"
        f"<w:tbl><w:tr><w:tc>{p(last)}</w:tc></w:tr></w:tbl>"
        f'<w:sectPr><w:pgMar w:left="{margin}"/></w:sectPr></w:body></w:document>'
    )
    with ZipFile(path,"w") as z:
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml",f"<size>{style}</size>")
        z.writestr("word/header1.xml", f"<header>{header}</header>")
        z.writestr("word/media/one.bin",media)


class GuardTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a=Path(tmp.name)/"a.docx"
        self.b=Path(tmp.name)/"b.docx"
        package(self.a)

    def check(self, ok, ids=(2,), **options):
        package(self.b,**options)
        before=(self.a.read_bytes(),self.b.read_bytes())
        result=guard.compare(self.a,self.b,set(ids))
        self.assertEqual(before,(self.a.read_bytes(),self.b.read_bytes()))
        self.assertEqual(result["ok"],ok,result)

    def test_one(self):
        self.check(True, second="Updated")

    def test_table_and_text(self):
        self.check(True, (2,3), second="New",last="SQL")

    def test_noop(self):
        self.check(False)

    def test_missed_target(self):
        self.check(False,(1,2),second="New")

    def test_extra_edit(self):
        self.check(False,second="New",first="Unrequested")

    def test_inline_format(self):
        self.check(False,second="New",bold=False)

    def test_global_style(self):
        self.check(False,second="New",style="12")

    def test_page_margin(self):
        self.check(False,second="New",margin=10)

    def test_header(self):
        self.check(False,second="New",header="New")

    def test_media(self):
        self.check(False,second="New",media=b"updated")

    def test_new_paragraph(self):
        self.check(False,second="New",extra="<w:p/>")

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            self.check(False,(0,2),second="New")
