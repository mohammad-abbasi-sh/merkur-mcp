# merkur-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/merkur-mcp

سرور MCP **فقط‌خواندنی** و غیررسمی برای **[merkur.de](https://www.merkur.de)** (مونشنر مرکور) — روزنامهٔ بزرگ منطقه‌ای بایرن (گروه ایپن) برای مونیخ، حومه و بایرن — از طریق فیدهای رسمی RSS (بدون کلید، بدون ورود) و صفحات مقالات که متن کامل آن‌ها از پاراگراف‌های `<article>` رندرشده در سرور می‌آید. تازه‌ترین خبرها، خبرها بر اساس بخش، جست‌وجوی کلیدواژه، خبرها بر اساس نویسنده، فهرست بخش‌ها و متن کامل مقالات. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی در چارچوب «کارخانهٔ MCP آلمان». وابسته به merkur.de نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP اضافه کنید (stdio):

```json
{
  "mcpServers": {
    "merkur": {
      "command": "uvx",
      "args": ["merkur-mcp==0.1.0"]
    }
  }
}
```

یا اجرای محلی: `python -m merkur_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------|
| `merkur_latest` | تازه‌ترین خبرهای merkur.de (فید رسمی اصلی RSS، ۴۰ مورد)، جدیدترین اول — `limit` از ۱ تا ۴۰. هر مورد عنوان، لینک مقاله، تیزر، بخش (از مسیر لینک)، نویسنده (dc:creator — در حدود نیمی از موارد خالی است)، آدرس تصویر (media:thumbnail، ۱۲۰۰×۶۷۵) و زمان انتشار دارد |
| `merkur_section` | تازه‌ترین خبرهای merkur.de از یک بخش (فید رسمی RSS بخش، ۴۰ مورد) — `section`: ‏`politik`‏، ‏`lokales`‏، ‏`sport`‏، ‏`bayern`‏، ‏`deutschland`‏، ‏`welt`‏، ‏`wirtschaft`‏، ‏`boulevard`‏، ‏`verbraucher`‏، ‏`leben`‏ یا ‏`wissen`‏؛ `limit` از ۱ تا ۴۰ |
| `merkur_search_news` | جست‌وجوی خبرهای merkur.de با کلیدواژه (عنوان + تیزر + بخش + نویسنده) در فید اصلی و یازده فید بخش — `query` (مثلاً «Bayern» یا «Söder»)، `limit` از ۱ تا ۴۰. جدیدترین اول، بدون تکرار لینک |
| `merkur_by_author` | تازه‌ترین خبرهای merkur.de از یک نویسنده (فیلد dc:creator فیدها) در فید اصلی و فیدهای بخش — `author` (مثلاً «Franziska Schwarz»، تطابق زیررشته‌ای، بدون حساسیت به بزرگی حروف)، `limit` از ۱ تا ۴۰. حدود نیمی از موارد فید نویسنده ندارند و هرگز پیدا نمی‌شوند |
| `merkur_sections` | بخش‌های merkur.de با آدرس فیدهای رسمی RSS آن‌ها — politik ،lokales ،sport ،bayern ،deutschland ،welt ،wirtschaft ،boulevard ،verbraucher ،leben ،wissen |
| `merkur_get_article` | متن کامل یک مقالهٔ merkur.de (پاراگراف‌های `<article>` رندرشده در سرور) — `url`: آدرس مقاله در merkur.de (‎/politik/‎<slug>‎-zr-‎<id>‎.html‏). عنوان، زمان انتشار، نویسنده (در خبرهای خبرگزاری بدون بایلاین «» است)، بخش، متن مقاله و تعداد کلمات را برمی‌گرداند. اگر صفحه پولی باشد، ‏`paywalled: true`‏ را فقط با تیزر برمی‌گرداند. آدرس فیدها، صفحهٔ اصلی و لینک‌های خارجی رد می‌شوند |
| `merkur_health` | بررسی دسترس‌پذیری (ok / blocked / error) — یک درخواست مؤدبانه |

نمونهٔ خروجی (`merkur_latest` با `limit` برابر ۱):

```json
{"feed_title": "Merkur.de - Startseite", "total_results": 40, "count": 1,
 "items": [
  {"title": "Erdbeben am Vesuv und in den Phlegräischen Feldern: Mehrere Erdstöße erschüttern Region um Neapel",
   "link": "https://www.merkur.de/welt/erdbeben-serie-in-italien-vesuv-und-phlegraeische-felder-zittern-zr-94618570.html",
   "description": "Innerhalb weniger Stunden bebt die Erde am Vesuv und in den Phlegräischen Feldern. Fachleute erklären, was hinter dem zeitlichen Zusammentreffen steckt.",
   "published": "2026-12-02T10:18:58+00:00",
   "section": "welt", "author": "",
   "image_url": "https://www.merkur.de/assets/images/45/93/45093273-ausblick-auf-neapel-und-den-vesuv-ref.jpg"},
  ...]}
```

نکته‌ها:
- سرور فیدهای رسمی **RSS** را می‌خواند — فید اصلی `https://www.merkur.de/rssfeed.rdf` (۴۰ مورد، بررسی زنده ۲۰۲۶-۱۲-۰۲) و یازده فید بخش `https://www.merkur.de/<section>/rssfeed.rdf` (هر کدام ۴۰ مورد: politik ،lokales ،sport ،bayern ،deutschland ،welt ،wirtschaft ،boulevard ،verbraucher ،leben ،wissen — همه بررسی زنده ۲۰۲۶-۱۲-۰۲؛ فیدهای بخش خبرهای متفاوتی دارند و فید اصلی با هر کدام فقط ۱ تا ۹ مورد مشترک دارد).
- **موارد فید نویسنده و تصویر دارند، اما دسته‌بندی ندارند** — بخش از مسیر لینک به دست می‌آید (‎/politik/‎، ‎/lokales/‎، ‎/sport/‎، ‎/bayern/‎، …). ۲۰ مورد از ۴۰ مورد فید اصلی نویسندهٔ `dc:creator` دارند؛ هر ۴۰ مورد تصویر `media:thumbnail` (۱۲۰۰×۶۷۵) دارند. هر ۴۰ لینک بررسی‌شدهٔ فید در merkur.de هستند — لینک خارجی دیده نشد، اما نگهبان باقی می‌ماند.
- **متن مقاله، صادقانه:** صفحات merkur.de هیچ `articleBody` در JSON-LD ندارند (۰ بلوک در هر چهار صفحهٔ بررسی‌شده) — متن از پاراگراف‌های `<article>` خوانده می‌شود. سه پاراگراف ابتدایی قالب صفحه‌اند، نه متن، و حذف می‌شوند: خط تاریخ «Stand: …» (به‌عنوان زمان انتشار نگه داشته می‌شود)، بایلاین «Von: …» (به‌عنوان نویسنده نگه داشته می‌شود — در خبرهای خبرگزاری نیست، مثل نمونهٔ Welt) و حباب جاوااسکریپت ابزار اشتراک‌گذاری «KommentareDruckenTeilen(function(a,b)…» (۸۰۰ تا ۱٬۰۰۰ کاراکتر). جملهٔ همکاری («Dieser Artikel … entstand in Kooperation mit …») متن واقعی مقاله است و نگه داشته می‌شود. نمونه‌ها: مقالهٔ Politik با ۱۴ پاراگراف / ۷۲۰ کلمه، Lokales با ۱۰ پاراگراف / ۷۱۶ کلمه، Boulevard با ۷ پاراگراف / ۳۸۲ کلمه، خبر خبرگزاری Welt با ۶ پاراگراف / ۲۵۵ کلمه.
- **دیوار پرداخت (دفاعی، تأییدنشده):** در هیچ مقالهٔ بررسی‌شده نشانی از «Merkur+» یا دیوار پرداخت نبود (۲۰ مورد «Abo» لینک‌های ناوبری اصلی‌اند، نه قفل مقاله) و فیدها هم پرچم ویژه ندارند — هیچ مقالهٔ پولی‌ای برای نمونه‌برداری پیدا نشد. شاخهٔ دیوار پرداخت (نشان + متن خالی → ‏`paywalled: true`‏ + تیزر) پیاده شده و با یک فیکسچر ساختگی تست شده است؛ صفحه‌ای بدون متن قابل‌استفاده و بدون نشان، خطا می‌دهد و هرگز ادعای دیوار پرداخت نمی‌کند.
- **صفحهٔ ویدیویی نیست:** در هیچ فیدی لینک ویدیو پیدا نشد (هر ۴۰ لینک فید اصلی به `.html` ختم می‌شوند) — شاخهٔ ویدیو ندارد.
- داده‌ها: فیدهای عمومی RSS و صفحات مقالات merkur.de — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — آفلاین، فیدهای واقعی ضبط‌شده را تجزیه می‌کند (فید اصلی ۴۰ مورد، Politik با ۴۰ مورد) به‌علاوهٔ چهار صفحهٔ مقالهٔ واقعی (خبر خبرگزاری Welt، Politik، Lokales، Boulevard) و یک فیکسچر ساختگی دیوار پرداخت
- `tests/test_live.py` — درخواست‌های محتاطانهٔ زنده به merkur.de

تست‌ها: ۳۵ از ۳۵ سبز (۲۷ آفلاین + ۸ زنده، ۲۰۲۶-۱۲-۰۲).

## پروانه

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری نیازمند پروانهٔ جداگانه است (به LICENSE نگاه کنید).

---

ساختهٔ [محمد عباسی](https://github.com/mohammad-abbasi-sh) — [آلمانی‌باما](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
