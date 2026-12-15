"""Собирает блог Skills LAB на трёх языках и обновляет sitemap.xml.

Статьи лежат в blog-src/articles/<номер>-<тема>.<ru|ua|cz>.md.
В начале каждого файла блок с полями (slug, title, description, date, cover, read),
дальше текст в простом Markdown:
  ## и ### заголовки, абзацы, списки "- " и "1. ", **жирный**, [ссылка](адрес),
  таблицы через "|", "> " подсказка на оранжевом фоне,
  [[cta]] кнопка записи посреди статьи,
  блок "Источники:" со списком ссылок в конце.

Запуск из корня репозитория: python3 blog-src/build.py
Результат: blog/, ua/blog/, cz/blog/ и sitemap.xml. Руками эти файлы не правим.
"""
import html, json, os, re, shutil, sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'blog-src', 'articles')
SITE = 'https://skillslab.cz'
LANGS = ['ru', 'ua', 'cz']
HREFLANG = {'ru': 'ru', 'ua': 'uk', 'cz': 'cs'}
PREFIX = {'ru': '', 'ua': '/ua', 'cz': '/cz'}
LOCALE = {'ru': 'ru_RU', 'ua': 'uk_UA', 'cz': 'cs_CZ'}
MONTHS = {
    'ru': ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'],
    'ua': ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня'],
    'cz': ['ledna', 'února', 'března', 'dubna', 'května', 'června', 'července', 'srpna', 'září', 'října', 'listopadu', 'prosince'],
}
T = {
    'ru': dict(
        menu=[('/#route', 'Как поступить'), ('/#subjects', 'Предметы'), ('/#plans', 'Цены'), ('/#parents', 'Родителям'), ('/#faq', 'Вопросы')],
        blog='Блог', home='Главная', trial='Пробный урок', login='Войти', login_m='Войти в кабинет студента', login_t='Вход в учебную платформу (скоро)',
        open_menu='Открыть меню', close_menu='Закрыть меню', lang_label='Язык сайта', menu_label='Меню',
        blog_title='Блог о поступлении в Чехию | Skills LAB',
        blog_h1='Блог о поступлении в Чехию',
        blog_lead='Разбираем по шагам: нострификация, чешский язык, вступительные экзамены, сроки и деньги. Всё проверено по сайтам вузов и чешских ведомств.',
        blog_desc='Статьи о поступлении в вузы Чехии: нострификация аттестата, уровень чешского, вступительные экзамены, медицинские факультеты, сроки и стоимость учёбы.',
        min='мин чтения', read='Читать',
        cta_inline='Хотите понять, какой путь подходит именно вам?', cta_btn='Записаться на консультацию',
        end_tag='Бесплатно', end_h='Разберём ваш случай на консультации',
        end_p='Определим уровень чешского, подберём факультет и составим план подготовки по срокам. Онлайн, на русском, украинском или чешском.',
        end_btn2='Написать в Telegram',
        related='Читайте также', sources='Источники', updated='Обновлено',
        card_cta_h='Не знаете, с чего начать?', card_cta_p='На бесплатной консультации составим план поступления под ваш факультет.',
        foot='© 2026 Skills LAB · подготовка к поступлению в вузы Чехии', foot_photo='Фото: Unsplash',
    ),
    'ua': dict(
        menu=[('/ua/#route', 'Як вступити'), ('/ua/#subjects', 'Предмети'), ('/ua/#plans', 'Ціни'), ('/ua/#parents', 'Батькам'), ('/ua/#faq', 'Питання')],
        blog='Блог', home='Головна', trial='Пробний урок', login='Увійти', login_m='Увійти в кабінет студента', login_t='Вхід до навчальної платформи (незабаром)',
        open_menu='Відкрити меню', close_menu='Закрити меню', lang_label='Мова сайту', menu_label='Меню',
        blog_title='Блог про вступ до Чехії | Skills LAB',
        blog_h1='Блог про вступ до Чехії',
        blog_lead='Розбираємо по кроках: нострифікація, чеська мова, вступні іспити, терміни та гроші. Усе перевірено за сайтами вишів і чеських відомств.',
        blog_desc='Статті про вступ до вишів Чехії: нострифікація атестата, рівень чеської, вступні іспити, медичні факультети, терміни та вартість навчання.',
        min='хв читання', read='Читати',
        cta_inline='Хочете зрозуміти, який шлях підходить саме вам?', cta_btn='Записатися на консультацію',
        end_tag='Безкоштовно', end_h='Розберемо ваш випадок на консультації',
        end_p='Визначимо рівень чеської, підберемо факультет і складемо план підготовки за термінами. Онлайн, українською, російською або чеською.',
        end_btn2='Написати в Telegram',
        related='Читайте також', sources='Джерела', updated='Оновлено',
        card_cta_h='Не знаєте, з чого почати?', card_cta_p='На безкоштовній консультації складемо план вступу під ваш факультет.',
        foot='© 2026 Skills LAB · підготовка до вступу до вишів Чехії', foot_photo='Фото: Unsplash',
    ),
    'cz': dict(
        menu=[('/cz/#route', 'Jak se dostat na VŠ'), ('/cz/#subjects', 'Předměty'), ('/cz/#plans', 'Ceny'), ('/cz/#parents', 'Pro rodiče'), ('/cz/#faq', 'Otázky')],
        blog='Blog', home='Úvod', trial='Zkušební lekce', login='Přihlásit', login_m='Přihlásit se do studentského účtu', login_t='Vstup do výukové platformy (brzy)',
        open_menu='Otevřít menu', close_menu='Zavřít menu', lang_label='Jazyk webu', menu_label='Menu',
        blog_title='Blog o přijímačkách na vysoké školy v Česku | Skills LAB',
        blog_h1='Blog o studiu v Česku pro cizince',
        blog_lead='Krok za krokem: nostrifikace, čeština, přijímací zkoušky, termíny a peníze. Vše ověřené na webech vysokých škol a úřadů.',
        blog_desc='Články pro cizince o přijetí na české vysoké školy: nostrifikace, úroveň češtiny, přijímací zkoušky, lékařské fakulty, termíny a náklady na studium.',
        min='min čtení', read='Číst',
        cta_inline='Chcete vědět, jaká cesta je ta pravá pro vás?', cta_btn='Objednat konzultaci',
        end_tag='Zdarma', end_h='Probereme váš případ na konzultaci',
        end_p='Zjistíme vaši úroveň češtiny, vybereme fakultu a sestavíme plán přípravy podle termínů. Online, česky, ukrajinsky nebo rusky.',
        end_btn2='Napsat na Telegram',
        related='Další články', sources='Zdroje', updated='Aktualizováno',
        card_cta_h='Nevíte, kde začít?', card_cta_p='Na konzultaci zdarma sestavíme plán přijetí na vaši fakultu.',
        foot='© 2026 Skills LAB · příprava na přijímačky na české vysoké školy', foot_photo='Foto: Unsplash',
    ),
}


def esc(s):
    return html.escape(s, quote=True)


def inline(s):
    s = esc(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    def link(m):
        text, url = m.group(1), m.group(2)
        ext = url.startswith('http') and 'skillslab.cz' not in url
        return '<a href="%s"%s>%s</a>' % (url, ' rel="noopener" target="_blank"' if ext else '', text)
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, s)


def md(text, lang):
    """Простой перевод Markdown в HTML. Возвращает (html тела, html источников)."""
    out, sources = [], []
    blocks = re.split(r'\n\s*\n', text.strip())
    for b in blocks:
        lines = b.strip().split('\n')
        first = lines[0]
        if first.strip() == '[[cta]]':
            t = T[lang]
            out.append('<div class="inline-cta"><p>%s</p><a class="btn" href="%s/#apply">%s <span class="arr">→</span></a></div>' % (t['cta_inline'], PREFIX[lang], t['cta_btn']))
        elif re.match(r'^(Источники|Джерела|Zdroje):', first):
            sources = [inline(l[2:].strip()) for l in lines[1:] if l.startswith('- ')]
        elif first.startswith('### '):
            out.append('<h3>%s</h3>' % inline(first[4:]))
        elif first.startswith('## '):
            out.append('<h2>%s</h2>' % inline(first[3:]))
        elif first.startswith('> '):
            body = ' '.join(l[2:] for l in lines)
            out.append('<p class="hint"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg><span>%s</span></p>' % inline(body))
        elif first.startswith('|'):
            rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in lines if not re.match(r'^\|[\s:|-]+\|$', l.strip())]
            th = ''.join('<th>%s</th>' % inline(c) for c in rows[0])
            tr = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % inline(c) for c in r) for r in rows[1:])
            out.append('<div class="table-wrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, tr))
        elif first.startswith('- '):
            out.append('<ul>%s</ul>' % ''.join('<li>%s</li>' % inline(l[2:]) for l in lines))
        elif re.match(r'^\d+\. ', first):
            out.append('<ol>%s</ol>' % ''.join('<li>%s</li>' % inline(re.sub(r'^\d+\. ', '', l)) for l in lines))
        else:
            out.append('<p>%s</p>' % inline(' '.join(l.strip() for l in lines)))
    src_html = ''
    if sources:
        src_html = '<div class="sources"><b>%s</b><ul>%s</ul></div>' % (T[lang]['sources'], ''.join('<li>%s</li>' % s for s in sources))
    return '\n'.join(out), src_html


def load():
    arts = {}
    for f in sorted(os.listdir(SRC)):
        m = re.match(r'^(\d+-[\w-]+)\.(ru|ua|cz)\.md$', f)
        if not m:
            continue
        key, lang = m.groups()
        raw = open(os.path.join(SRC, f), encoding='utf-8').read()
        head, body = re.match(r'^---\n(.*?)\n---\n(.*)$', raw, re.S).groups()
        meta = dict(l.split(': ', 1) for l in head.strip().split('\n'))
        meta['body'] = body
        meta['key'] = key
        arts.setdefault(key, {})[lang] = meta
    for key, v in arts.items():
        missing = [l for l in LANGS if l not in v]
        assert not missing, '%s: нет перевода %s' % (key, missing)
    return [arts[k] for k in sorted(arts)]


def url(lang, slug=None):
    return '%s/blog/%s' % (PREFIX[lang], slug + '/' if slug else '')


def nice_date(d, lang):
    y, m, dd = map(int, d.split('-'))
    return '%d %s %d' % (dd, MONTHS[lang][m - 1], y)


def page(lang, title, desc, canonical, alternates, body, jsonld, og_image, og_type='article', depth=2):
    t = T[lang]
    alt = '\n'.join('<link rel="alternate" hreflang="%s" href="%s%s">' % (HREFLANG[l], SITE, alternates[l]) for l in LANGS)
    alt += '\n<link rel="alternate" hreflang="x-default" href="%s%s">' % (SITE, alternates['ru'])
    menu = ''.join('<li><a href="%s">%s</a></li>' % (h, n) for h, n in t['menu'])
    menu += '<li><a href="%s" aria-current="page">%s</a></li>' % (url(lang), t['blog'])
    mob = ''.join('<a href="%s">%s</a>' % (h, n) for h, n in t['menu']) + '<a href="%s">%s</a>' % (url(lang), t['blog'])
    langs = ''.join('<a href="%s" hreflang="%s"%s>%s</a>' % (alternates[l], HREFLANG[l], ' aria-current="page"' if l == lang else '', l.upper()) for l in LANGS)
    return '''<!doctype html>
<html lang="%(hl)s">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="%(canon)s">
%(alt)s
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" content="#3c4936">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="%(ogt)s">
<meta property="og:site_name" content="Skills LAB">
<meta property="og:locale" content="%(loc)s">
<meta property="og:url" content="%(canon)s">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:image" content="%(ogi)s">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
%(ld)s
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geologica:wght@300;400;500;600&family=Onest:wght@400;500;600&display=swap">
<link rel="stylesheet" href="/assets/blog.css">

<header class="header" id="header">
  <div class="wrap">
    <a class="logo" href="%(home)s"><span class="logo-mark">SL</span>Skills LAB</a>
    <ul class="menu">%(menu)s</ul>
    <div class="lang" role="group" aria-label="%(ll)s">%(langs)s</div>
    <div class="header-actions">
      <a class="login" href="%(home)s" title="%(lt)s">%(login)s</a>
      <a class="btn" href="%(home)s#apply">%(trial)s</a>
      <button class="burger" type="button" aria-label="%(om)s" aria-expanded="false" id="burger"><span></span></button>
    </div>
  </div>
  <nav class="mobile-panel" aria-label="%(ml)s">
    %(mob)s
    <a class="login-m" href="%(home)s">%(loginm)s</a>
    <div class="lang lang-m" role="group" aria-label="%(ll)s">%(langs)s</div>
  </nav>
</header>

<main>
%(body)s
</main>

<footer>
  <div class="wrap">
    <div class="foot">
      <span>%(foot)s</span>
      <span><a href="%(blog)s">%(blogn)s</a> · %(photo)s</span>
    </div>
  </div>
</footer>

<script>
var header = document.getElementById('header'), burger = document.getElementById('burger');
burger.addEventListener('click', function () {
  var open = header.classList.toggle('open');
  burger.setAttribute('aria-expanded', open ? 'true' : 'false');
  burger.setAttribute('aria-label', open ? '%(cm)s' : '%(om)s');
});
</script>
''' % dict(hl=HREFLANG[lang], title=esc(title), desc=esc(desc), canon=canonical, alt=alt, ogt=og_type, loc=LOCALE[lang],
           ogi=og_image, ld=json.dumps(jsonld, ensure_ascii=False, indent=2), home=PREFIX[lang] + '/', menu=menu, ll=t['lang_label'],
           langs=langs, lt=t['login_t'], login=t['login'], trial=t['trial'], om=t['open_menu'], cm=t['close_menu'], ml=t['menu_label'],
           mob=mob, loginm=t['login_m'], body=body, foot=t['foot'], blog=url(lang), blogn=t['blog'], photo=t['foot_photo'])


def card(a, lang, lazy=True):
    t = T[lang]
    return '''<a class="post-card" href="%s">
  <div class="post-img"><img src="/img/%s" alt="" width="1000" height="750"%s></div>
  <div class="post-body"><span class="post-meta">%s · %s %s</span><h2>%s</h2><p>%s</p></div>
</a>''' % (url(lang, a['slug']), a['cover'], ' loading="lazy"' if lazy else '', nice_date(a['date'], lang), a['read'], t['min'], esc(a['title']), esc(a['description']))


def crumbs(lang, items):
    parts = []
    for i, (name, href) in enumerate(items):
        if i:
            parts.append('<span aria-hidden="true">/</span>')
        parts.append('<a href="%s">%s</a>' % (href, esc(name)) if href else '<span>%s</span>' % esc(name))
    return '<nav class="crumbs" aria-label="breadcrumbs">%s</nav>' % ''.join(parts)


def crumbs_ld(items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        dict({'@type': 'ListItem', 'position': i + 1, 'name': n}, **({'item': SITE + h} if h else {})) for i, (n, h) in enumerate(items)]}


def build():
    arts = load()
    for lang in LANGS:
        d = os.path.join(ROOT, PREFIX[lang].strip('/'), 'blog')
        if os.path.isdir(d):
            shutil.rmtree(d)
    pages = []  # (lang->path) для sitemap
    for lang in LANGS:
        t = T[lang]
        items = [a[lang] for a in arts]
        # список статей
        cards = [card(a, lang, i > 2) for i, a in enumerate(items)]
        cards.insert(min(4, len(cards)), '''<div class="post-card cta"><div class="post-body"><span class="tag" style="color: var(--on-moss-muted);">%s</span><h2>%s</h2><p>%s</p><a class="btn light" href="%s/#apply">%s <span class="arr">→</span></a></div></div>''' % (t['end_tag'], t['card_cta_h'], t['card_cta_p'], PREFIX[lang], t['cta_btn']))
        bc = [(t['home'], PREFIX[lang] + '/'), (t['blog'], None)]
        body = '''<section class="blog-hero"><div class="wrap">%s<span class="tag">%s</span><h1>%s</h1><p class="lead">%s</p></div></section>
<div class="wrap posts">%s</div>''' % (crumbs(lang, bc), t['blog'], t['blog_h1'], t['blog_lead'], '\n'.join(cards))
        ld = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Blog', '@id': SITE + url(lang) + '#blog', 'name': t['blog_h1'], 'url': SITE + url(lang), 'inLanguage': HREFLANG[lang],
             'publisher': {'@id': SITE + '/#org'},
             'blogPost': [{'@type': 'BlogPosting', 'headline': a['title'], 'url': SITE + url(lang, a['slug']), 'datePublished': a['date']} for a in items]},
            crumbs_ld([(t['home'], PREFIX[lang] + '/'), (t['blog'], url(lang))])]}
        alts = {l: url(l) for l in LANGS}
        write(url(lang), page(lang, t['blog_title'], t['blog_desc'], SITE + url(lang), alts, body, ld, SITE + '/img/og.jpg', 'website'))
        if lang == 'ru':
            pages.append((alts, max(a.get('updated', a['date']) for a in items)))
        # статьи
        for i, a in enumerate(items):
            content, src = md(a['body'], lang)
            alts = {l: url(l, arts[i][l]['slug']) for l in LANGS}
            others = [items[(i + k) % len(items)] for k in (1, 2, 3)]
            bc = [(t['home'], PREFIX[lang] + '/'), (t['blog'], url(lang)), (a['title'], None)]
            upd = a.get('updated', a['date'])
            body = '''<article>
<header class="article-head"><div class="wrap"><div class="inner">%(crumbs)s<span class="tag">%(tag)s</span><h1>%(h1)s</h1><p class="lead">%(lead)s</p><p class="post-meta" style="margin-top: 16px;">%(date)s · %(read)s %(min)s</p></div></div></header>
<div class="wrap"><div class="article-cover"><img src="/img/%(cover)s" alt="" width="1000" height="750"></div>
<div class="prose">
%(content)s
%(src)s
</div></div>
</article>
<section class="article-end"><div class="wrap"><div class="end-cta">
  <div><span class="tag">%(et)s</span><h2>%(eh)s</h2><p>%(ep)s</p></div>
  <div class="actions"><a class="btn light" href="%(pre)s/#apply">%(cta)s <span class="arr">→</span></a><a class="btn veil" href="https://t.me/skillslab">%(tg)s</a></div>
</div></div></section>
<section class="related"><div class="wrap"><h2>%(rel)s</h2><div class="posts">%(cards)s</div></div></section>''' % dict(
                crumbs=crumbs(lang, bc), tag=esc(a['tag']), h1=esc(a['title']), lead=esc(a['description']),
                date=nice_date(a['date'], lang) if upd == a['date'] else '%s %s' % (t['updated'], nice_date(upd, lang)),
                read=a['read'], min=t['min'], cover=a['cover'], content=content, src=src, et=t['end_tag'], eh=t['end_h'], ep=t['end_p'],
                pre=PREFIX[lang], cta=t['cta_btn'], tg=t['end_btn2'], rel=t['related'], cards='\n'.join(card(o, lang) for o in others))
            ld = {'@context': 'https://schema.org', '@graph': [
                {'@type': 'BlogPosting', 'headline': a['title'], 'description': a['description'], 'inLanguage': HREFLANG[lang],
                 'datePublished': a['date'], 'dateModified': upd, 'image': SITE + '/img/' + a['cover'],
                 'mainEntityOfPage': SITE + url(lang, a['slug']), 'author': {'@id': SITE + '/#org'}, 'publisher': {'@id': SITE + '/#org'}},
                {'@type': 'EducationalOrganization', '@id': SITE + '/#org', 'name': 'Skills LAB', 'url': SITE + '/', 'logo': SITE + '/img/logo-512.png'},
                crumbs_ld([(t['home'], PREFIX[lang] + '/'), (t['blog'], url(lang)), (a['title'], url(lang, a['slug']))])]}
            title = a.get('seo_title', a['title']) + ' | Skills LAB'
            write(url(lang, a['slug']), page(lang, title, a['description'], SITE + url(lang, a['slug']), alts, body, ld, SITE + '/img/' + a['cover']))
            if lang == 'ru':
                pages.append((alts, upd))
    sitemap(pages)
    print('Готово: %d статей × %d языка' % (len(arts), len(LANGS)))


def write(path, text):
    full = os.path.join(ROOT, path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(text)


def sitemap(pages):
    today = date.today().isoformat()
    home = {'ru': '/', 'ua': '/ua/', 'cz': '/cz/'}
    groups = [(home, today)]
    groups += [(a, d) for a, d in pages if a['ru'] == url('ru')] + [(a, d) for a, d in pages if a['ru'] != url('ru')]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for alts, d in groups:
        for lang in LANGS:
            out.append('  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>' % (SITE, alts[lang], d))
            for l in LANGS:
                out.append('    <xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>' % (HREFLANG[l], SITE, alts[l]))
            out.append('    <xhtml:link rel="alternate" hreflang="x-default" href="%s%s"/>\n  </url>' % (SITE, alts['ru']))
    out.append('</urlset>\n')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(out))


if __name__ == '__main__':
    build()
