"""Pencere açmadan PDF'e çevirme (--pdf-yap; Eagle Office: EaglePDF "Word → PDF" bunu çağırır).

Çalıştırma:  .venv\Scripts\python.exe -m unittest testler.test_pdf_cevir -v
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("SOZCUK_LOG", "0")

from PySide6.QtWidgets import QApplication  # noqa: E402

from sozcuk import docx_io, pdf_cevir, theme  # noqa: E402
from sozcuk.window import MainWindow  # noqa: E402

_app = QApplication.instance() or QApplication([])
theme.apply(_app)
KOK = Path(__file__).resolve().parent.parent


def _sayfa_sayisi(yol):
    return len(re.findall(rb"/Type\s*/Page[^s]", Path(yol).read_bytes()))


class PdfCevir(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.klasor = Path(self._tmp.name)
        w = MainWindow()
        try:
            w.editor.text.setPlainText("\n".join(f"Satır {i} İŞĞÜÇÖ" for i in range(200)))
            _app.processEvents()
            self.docx = self.klasor / "örnek belge.docx"
            docx_io.save(w.editor.document(), self.docx)
        finally:
            w.editor.document().setModified(False)
            w.close()
        # beklenen: aynı belge pencerede açılıp "PDF Olarak Dışa Aktar" ile yazılınca çıkan sayfa sayısı
        w = MainWindow()
        try:
            w.open_document(self.docx)
            _app.processEvents()
            elle = self.klasor / "elle.pdf"
            w.write_pdf(elle)
            self.sayfa = _sayfa_sayisi(elle)
            elle.unlink()
        finally:
            w.editor.document().setModified(False)
            w._discard_recovery()
            w.close()

    def tearDown(self):
        self._tmp.cleanup()

    def test_tamam(self):
        hedef = self.klasor / "çıktı.pdf"
        self.assertEqual(pdf_cevir.pdf_yap(self.docx, hedef), pdf_cevir.TAMAM)
        self.assertGreater(self.sayfa, 1)
        self.assertEqual(_sayfa_sayisi(hedef), self.sayfa)
        self.assertEqual([p.name for p in self.klasor.iterdir() if "tmp" in p.name], [])

    def test_hatalar(self):
        hedef = self.klasor / "a.pdf"
        self.assertEqual(pdf_cevir.pdf_yap(self.klasor / "yok.docx", hedef), pdf_cevir.ACILAMADI)
        bozuk = self.klasor / "bozuk.docx"
        bozuk.write_bytes(b"docx degil")
        self.assertEqual(pdf_cevir.pdf_yap(bozuk, hedef), pdf_cevir.ACILAMADI)
        eski = self.klasor / "eski.doc"
        eski.write_bytes(b"\xd0\xcf\x11\xe0" + b"\0" * 600)
        self.assertEqual(pdf_cevir.pdf_yap(eski, hedef), pdf_cevir.ACILAMADI)   # Word 97 biçimi: dönüştürücü yok
        self.assertFalse(hedef.exists())
        self.assertEqual(pdf_cevir.calistir(["--pdf-yap", "tek"]), pdf_cevir.KULLANIM)

    def test_komut_satiri(self):
        hedef = self.klasor / "cikti.pdf"
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        r = subprocess.run([sys.executable, str(KOK / "main.py"), "--pdf-yap", str(self.docx), str(hedef)],
                           capture_output=True, text=True, timeout=180, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(_sayfa_sayisi(hedef), self.sayfa)


if __name__ == "__main__":
    unittest.main()
