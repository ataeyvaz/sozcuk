import sys

from PySide6.QtWidgets import QApplication

from sozcuk import __version__, fonts, logbook, theme
from sozcuk.window import MainWindow


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--pdf-yap":   # Eagle Office içi: EaglePDF "Word → PDF" (sozcuk/pdf_cevir.py)
        from sozcuk import pdf_cevir
        sys.exit(pdf_cevir.calistir(sys.argv[1:]))
    app = QApplication(sys.argv)
    app.setApplicationName("Sözcük")
    app.setApplicationVersion(__version__)
    # setOrganizationName kullanılmıyor: ayarlar ve kişisel sözlük %APPDATA%\Sözcük altında kalsın
    logbook.setup()  # yerel teşhis günlüğü; belge/dikte metni yazılmaz
    theme.apply(app)
    fonts.load_saved_fonts()

    window = MainWindow()
    from sozcuk import kopru_baglanti
    kopru_baglanti.kur(window)  # Eagle köprüsü: EagleViewer/Tabcel'den içerik al, Ctrl+Shift+P komut çubuğu
    window.show()
    if len(sys.argv) > 1:
        window.open_document(sys.argv[1])
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
