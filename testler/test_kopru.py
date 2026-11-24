"""Eagle köprüsü (Sözcük tarafı): K2 gelen resim, K4 gelen tablo (HTML), K3 PDF'i EaglePDF'te aç, K5 komut çubuğu.

Çalıştırma:  .venv\\Scripts\\python.exe -m unittest testler.test_kopru -v
"""

import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("SOZCUK_LOG", "0")

from PySide6.QtGui import QColor, QImage, QTextImageFormat  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from sozcuk import eagle_kopru as kopru, kopru_baglanti as kb, theme  # noqa: E402
from sozcuk.window import MainWindow  # noqa: E402

_app = QApplication.instance() or QApplication([])
theme.apply(_app)


def resim_sayisi(doc):
    sayi, blok = 0, doc.begin()
    while blok.isValid():
        it = blok.begin()
        while not it.atEnd():
            if it.fragment().charFormat().isImageFormat():
                sayi += 1
            it += 1
        blok = blok.next()
    return sayi


class Kopru(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.klasor = Path(self._tmp.name)
        self.yamalar = [mock.patch.object(kopru, "gecici_kok", lambda: self.klasor / "EagleKopru"),
                        mock.patch.object(kopru, "kurulu_mu", lambda ad: True),
                        mock.patch.object(kopru, "sunucu_adi", lambda ad: f"EagleKopruTest-{uuid.uuid4().hex[:8]}")]
        for y in self.yamalar:
            y.start()
        self.w = MainWindow()
        self.w.editor.text.setPlainText("Başlık\nSon satır")

    def tearDown(self):
        self.w.editor.document().setModified(False)
        self.w._discard_recovery()
        self.w.close()
        for y in self.yamalar:
            y.stop()
        self._tmp.cleanup()

    def test_k2_resim(self):
        yol = self.klasor / "foto.png"
        im = QImage(30, 20, QImage.Format_RGB32)
        im.fill(QColor("red"))
        im.save(str(yol))
        tamam, ileti = kb.isle(self.w, {"komut": "ekle", "tur": "resim", "dosya": str(yol), "kaynak": "EagleViewer"})
        self.assertTrue(tamam, ileti)
        doc = self.w.editor.document()
        self.assertEqual(resim_sayisi(doc), 1)
        doc.undo()
        self.assertEqual(resim_sayisi(doc), 0)
        bozuk = self.klasor / "bozuk.png"
        bozuk.write_bytes(b"degil")
        self.assertFalse(kb.isle(self.w, {"komut": "ekle", "tur": "resim", "dosya": str(bozuk)})[0])

    def test_k4_tablo(self):
        yol = self.klasor / "tablo.html"
        yol.write_text('<html><body><table border="1"><tr><td style="font-weight:bold">Ad</td><td>Değer</td></tr>'
                       "<tr><td>Işık</td><td>12</td></tr></table></body></html>", encoding="utf-8")
        doc = self.w.editor.document()
        once = doc.toPlainText()
        tamam, ileti = kb.isle(self.w, {"komut": "ekle", "tur": "html", "dosya": str(yol), "kaynak": "Tabcel"})
        self.assertTrue(tamam, ileti)
        tablolar = [f for f in doc.rootFrame().childFrames() if f.__class__.__name__ == "QTextTable"]
        self.assertEqual(len(tablolar), 1)
        t = tablolar[0]
        self.assertEqual((t.rows(), t.columns()), (2, 2))
        self.assertEqual(t.cellAt(1, 0).firstCursorPosition().block().text(), "Işık")
        doc.undo()                                                   # TEK geri al adımı
        self.assertEqual(doc.toPlainText(), once)

    def test_desteklenmeyen(self):
        yol = self.klasor / "a.txt"
        yol.write_text("x", encoding="utf-8")
        self.assertFalse(kb.isle(self.w, {"komut": "ekle", "tur": "ses", "dosya": str(yol)})[0])

    def test_k3_pdf_eaglepdfte(self):
        acilan = []
        with mock.patch.object(kopru, "ac", lambda ad, yol: acilan.append((ad, str(yol))) or True):
            self.assertTrue(kb.pdf_eaglepdf_ac(self.w))
        (ad, yol), = acilan
        self.assertEqual(ad, kopru.EAGLEPDF)
        self.assertTrue(yol.endswith(".pdf") and os.path.getsize(yol) > 0 and kopru.kopru_dosyasi_mi(yol))

    def test_k5_komut_cubugu_ve_sunucu(self):
        sunucu = kb.kur(self.w)
        self.assertIsNotNone(sunucu)
        self.assertTrue(sunucu.calisiyor)
        eylem = [a for a in self.w.actions() if a.objectName() == "eagleKomutCubuguEylemi"]
        self.assertEqual(eylem[0].shortcut().toString(), "Ctrl+Shift+P")
        d = kopru.komut_cubugu_ac(self.w, kb.paket_komutlari(self.w))
        metinler = [d.liste.item(i).text() for i in range(d.liste.count())]
        self.assertIn("Eagle Office › PDF Olarak EaglePDF'te Aç", metinler)
        self.assertTrue(any("Farklı Kaydet" in t for t in metinler))
        d.close()
        sunucu.durdur()


if __name__ == "__main__":
    unittest.main()
