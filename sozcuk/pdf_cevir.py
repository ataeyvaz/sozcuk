"""Pencere açmadan belgeyi PDF'e çevirme (Eagle Office içi kullanım: EaglePDF "Word → PDF" bunu çağırır).

    Sozcuk.exe --pdf-yap <kaynak.docx|.odt|.rtf|.txt|.html…> <hedef.pdf>

Çıktı, Sözcük'ün "PDF Olarak Dışa Aktar"ıyla aynıdır (gerçek kâğıt ölçüsü, sayfa numaraları). Hiçbir pencere gösterilmez, soru
sorulmaz (parolalı belge dönüştürülmez), son kullanılanlara eklenmez, kaynak dosya değişmez. Ağ yok.
Çıkış kodları: 0 tamam · 2 kullanım hatası · 3 belge açılamadı · 4 parolalı belge · 6 PDF yazılamadı.
"""

import os
import sys
from pathlib import Path

TAMAM, KULLANIM, ACILAMADI, PAROLALI, YAZILAMADI = 0, 2, 3, 4, 6


def _hata(ileti):
    if sys.stderr is not None:   # paketli (pencereli) exe'de stderr yok
        try:
            print(ileti, file=sys.stderr)
        except Exception:
            pass


def pdf_yap(kaynak, hedef):
    """QApplication kurulmuş olmalı. Çıkış kodunu döndürür."""
    from PySide6.QtWidgets import QApplication, QMessageBox

    from . import encryption, formats
    from .window import MainWindow

    kaynak, hedef = Path(kaynak), Path(hedef)
    if not kaynak.is_file():
        _hata(f"Dosya bulunamadı: {kaynak}")
        return ACILAMADI
    fmt, problem = formats.effective_format(kaynak)
    if fmt is None or problem or fmt.kind in ("pdf", "legacy"):
        _hata(problem or f"Bu biçim PDF'e çevrilemez: {kaynak.suffix}")
        return ACILAMADI
    if encryption.probe(kaynak) is not None:
        _hata("Belge parolayla korunuyor.")
        return PAROLALI

    # açma sırasında çıkabilecek iletiler pencere açmasın: yalnızca kaydedilir
    iletiler = []

    def sessiz(varsayilan):
        def f(_parent, title, text, *a, **k):
            iletiler.append(f"{title}: {text}")
            return varsayilan
        return staticmethod(f)

    eski = {ad: getattr(QMessageBox, ad) for ad in ("critical", "warning", "information", "question")}
    QMessageBox.critical = sessiz(QMessageBox.Ok)
    QMessageBox.warning = sessiz(QMessageBox.Ok)
    QMessageBox.information = sessiz(QMessageBox.Ok)
    QMessageBox.question = sessiz(QMessageBox.No)
    window = MainWindow()   # gösterilmez
    son_klasor = window.settings.value("lastDir")
    try:
        window.open_document(kaynak)
        if window.path is None or Path(window.path) != kaynak:
            _hata("Belge açılamadı. " + " | ".join(iletiler))
            return ACILAMADI
        QApplication.processEvents()
        gecici = hedef.with_name(f"{hedef.stem}.{os.getpid()}.tmp.pdf")
        try:
            window.write_pdf(gecici)
            if not gecici.is_file() or gecici.stat().st_size == 0:
                _hata("PDF yazılamadı (hedef klasöre yazma izni yok ya da disk dolu olabilir).")
                return YAZILAMADI
            os.replace(gecici, hedef)
        except OSError as e:
            _hata(f"PDF yazılamadı: {e}")
            return YAZILAMADI
        finally:
            gecici.unlink(missing_ok=True)
        return TAMAM
    finally:
        window.editor.document().setModified(False)
        window._discard_recovery()
        if son_klasor is None:   # kullanıcının "son klasör" ayarı değişmesin
            window.settings.remove("lastDir")
        else:
            window.settings.setValue("lastDir", son_klasor)
        for ad, f in eski.items():
            setattr(QMessageBox, ad, f)


def calistir(argv):
    """main.py çağırır: argv = ['--pdf-yap', kaynak, hedef]."""
    if len(argv) != 3:
        _hata("Kullanım: Sozcuk --pdf-yap <kaynak> <hedef.pdf>")
        return KULLANIM
    from PySide6.QtWidgets import QApplication

    from . import __version__, fonts, theme
    app = QApplication.instance() or QApplication([sys.argv[0]])
    app.setApplicationName("Sözcük")
    app.setApplicationVersion(__version__)
    theme.apply(app)
    fonts.load_saved_fonts()
    return pdf_yap(os.path.abspath(argv[1]), os.path.abspath(argv[2]))
