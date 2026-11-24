"""Sözcük'ün Eagle köprüsü bağlantıları (ortak modül: `eagle_kopru.py`, tek kaynağı eagle-office/kopru).

Gelen istekler (köprü sunucusu, `kur(pencere)`); içerik açık belgenin imleç konumuna eklenir, TEK geri al adımı:
- `ekle` + `tur=resim` (K2: EagleViewer → "Sözcük'e Gönder"),
- `ekle` + `tur=html` (K4: Tabcel → "Seçimi Sözcük'e Gönder"; tablo yapıştırmadaki gibi Sözcük biçimine getirilir),
- `ac`: belge açılır (kaydedilmemiş değişiklik varsa her zamanki gibi sorulur).
Sözcük kapalıysa köprü onu başlatır; içerik yeni boş belgeye eklenir.

Giden komutlar (Dosya menüsü ve Ctrl+Shift+P komut çubuğu):
- K3 "PDF Olarak EaglePDF'te Aç": belge köprünün geçici klasörüne PDF yazılır ("PDF Olarak Dışa Aktar" ile aynı) ve EaglePDF'te açılır.
"""

from pathlib import Path

from PySide6.QtGui import QImage

from . import eagle_kopru as kopru

_sunucu = None


def _one_getir(pencere):
    if pencere.isMinimized():
        pencere.showNormal()
    pencere.raise_()
    pencere.activateWindow()


def isle(pencere, mesaj):
    """Köprü isteği → (tamam, ileti)."""
    kaynak = mesaj.get("kaynak") or "başka bir uygulama"
    if mesaj["komut"] == "ac":
        pencere.open_document(mesaj["dosya"])
        _one_getir(pencere)
        return True, "Belge açıldı."
    if mesaj["komut"] == "ekle" and mesaj.get("tur") == "resim":
        resim = QImage(mesaj["dosya"])
        if resim.isNull():
            return False, "Resim açılamadı (desteklenmeyen ya da bozuk dosya)."
        if not pencere.editor.insert_image(resim):
            return False, "Resim eklenemedi."
        _one_getir(pencere)
        pencere.show_message(f"Resim eklendi (kaynak: {kaynak}). Geri Al ile kaldırabilirsiniz.")
        return True, f"Resim Sözcük'e eklendi ({pencere.display_name})."
    if mesaj["komut"] == "ekle" and mesaj.get("tur") == "html":
        try:
            html = Path(mesaj["dosya"]).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as hata:
            return False, f"İçerik okunamadı: {hata}"
        if not pencere.editor.insert_html(html):
            return False, "Eklenecek içerik yok."
        _one_getir(pencere)
        pencere.show_message(f"Tablo eklendi (kaynak: {kaynak}). Geri Al ile kaldırabilirsiniz.")
        return True, f"Tablo Sözcük'e eklendi ({pencere.display_name})."
    return False, "Sözcük bu isteği desteklemiyor."


def kur(pencere):
    """Açılışta çağrılır. Aynı anda açık ikinci Sözcük süreci kanalı dinlemez (istekler ilkine gider)."""
    global _sunucu
    kopru.eski_gecicileri_temizle()
    s = kopru.KopruSunucu(kopru.SOZCUK, lambda m: isle(pencere, m), parent=pencere)
    if s.baslat():
        _sunucu = s
    kopru.komut_cubugu_kisayolu(pencere, lambda: paket_komutlari(pencere))
    return _sunucu


def pdf_eaglepdf_ac(pencere):
    """K3: belgeyi PDF olarak yazar ve EaglePDF'te açar."""
    if not kopru.kurulu_mu(kopru.EAGLEPDF):
        pencere.show_message("EaglePDF bu bilgisayarda bulunamadı (Eagle Office kurulumundan eklenebilir).")
        return False
    yol = kopru.gecici_dosya(Path(pencere.display_name).stem + ".pdf")
    pencere.write_pdf(yol)
    if not yol.is_file() or yol.stat().st_size == 0:
        pencere.show_message("PDF oluşturulamadı.")
        return False
    if not kopru.ac(kopru.EAGLEPDF, yol):
        pencere.show_message("EaglePDF başlatılamadı.")
        return False
    pencere.show_message("PDF EaglePDF'te açılıyor… (kalıcı kopya için orada Farklı Kaydet'i kullanın)")
    return True


def paket_komutlari(pencere):
    return [("PDF Olarak EaglePDF'te Aç", lambda: pdf_eaglepdf_ac(pencere))] if kopru.kurulu_mu(kopru.EAGLEPDF) else []
