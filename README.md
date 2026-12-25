# Düğüm · Knots — web sitesi

Düğüm uygulamasının GitHub Pages sitesi, Türkçe ve İngilizce.

- Tanıtım (`index.html`), düğüm listeleri (`tr/dugumler/`, `en/knots/`), ücretsiz sekiz düğümün sayfaları, görselleri ve videoları (`media/`) ve `sitemap.xml`: `tools/build.py` uygulamanın verisinden üretir, elle değiştirilmez. Ücretli düğümlerin sayfası yok; listelerde adıyla ve resmiyle görünür, kartı App Store'u açar.
- Gizlilik politikası (`privacy.html`) ve destek (`support.html`) elle yazılır ve `style.css`'i kullanır. App Store Connect'teki Privacy Policy URL ve Support URL bu sayfalara işaret eder; Play Console'daki gizlilik politikası adresi de `privacy.html`. Politika iPhone ve Android uygulamasını birlikte anlatır.
- Görünüm `assets/site.css`'te: uygulamanın renkleri ve Fraunces yazı tipi (lisansı `assets/Fraunces-OFL.txt`).

Yayın: Settings → Pages → Deploy from a branch → `main`, `/ (root)`. Adres: https://brksp.github.io/knots-website/

## Düğüm sayfalarını yeniden üretmek

Uygulamanın deposu (`knots`) bu deponun yanındayken:

    python3 tools/build.py ../knots .

Python 3, Pillow, NumPy ve ffmpeg gerekir. Düğüm metinleri, animasyonlar ya da düğümler değişince yeniden çalıştırılır ve çıkan değişiklik commit'lenir.

Site haritası Google'a Search Console'dan verilir: `https://brksp.github.io/knots-website/` için URL-prefix mülkü, sonra Sitemaps → `sitemap.xml`. Proje sitesi alt klasörde olduğu için `robots.txt` okunmaz.

Gizlilik politikası uygulamanın veri kullanımını birebir anlatmalı. 1.1.0'ın satın alması ve Firebase Analytics'i eklendi (8 Eki 2026); uygulamaya yeni bir veri akışı girerse burası da güncellenir.
