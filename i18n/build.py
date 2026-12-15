"""Собирает ua/index.html и cz/index.html из index.html (русская версия) и переводов в i18n/*.json.
Запуск из корня репозитория: python3 i18n/build.py
"""
import json, re, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
LANGS = {'ua': ('uk', 'uk.json'), 'cz': ('cs', 'cs.json')}
CYR = re.compile('[А-Яа-яЁёЇїІіЄєҐґ]')
ok = True
for folder, (code, fname) in LANGS.items():
    tr = json.load(open(os.path.join(ROOT, 'i18n', fname), encoding='utf-8'))
    def sub_text(m):
        t = m.group(2)
        return m.group(1) + tr[t] + m.group(3) if t in tr else m.group(0)
    parts = re.split(r'(<style[^>]*>.*?</style>|<script[^>]*>.*?</script>)', src, flags=re.S)
    out = []
    for p in parts:
        if p.startswith('<style'):
            out.append(p.replace('url(img/', 'url(../img/').replace('url("img/', 'url("../img/')); continue
        if p.startswith('<script'):
            t_br = lambda t: '<br>'.join(tr.get(x, x) for x in t.split('<br>'))
            p = re.sub(r"'([^'\n]*)'", lambda m: "'" + t_br(m.group(1)) + "'", p)
            p = re.sub(r'"([^"\n]*)"', lambda m: '"' + t_br(m.group(1)) + '"', p)
            out.append(p); continue
        p = re.sub(r'(>\s*)([^<>]*?)(\s*<)', sub_text, p)
        p = re.sub(r'((?:alt|placeholder|aria-label|title|content|value)=")([^"]*)(")', sub_text, p)
        p = p.replace('src="img/', 'src="../img/').replace('srcset="img/', 'srcset="../img/')
        out.append(p)
    html = ''.join(out)
    html = html.replace('<html lang="ru">', '<html lang="%s">' % code, 1)
    # SEO: адрес страницы, локаль Open Graph и язык в разметке schema.org
    url = 'https://skillslab.cz/%s/' % folder
    locale = {'uk': 'uk_UA', 'cs': 'cs_CZ'}[code]
    for a, b in [('<link rel="canonical" href="https://skillslab.cz/">', '<link rel="canonical" href="%s">' % url),
                 ('<meta property="og:url" content="https://skillslab.cz/">', '<meta property="og:url" content="%s">' % url),
                 ('<meta property="og:locale" content="ru_RU">', '<meta property="og:locale" content="%s">' % locale),
                 ('"inLanguage": "ru"', '"inLanguage": "%s"' % code)]:
        assert a in html, a
        html = html.replace(a, b, 1)
    html = html.replace('href="/blog/"', 'href="/%s/blog/"' % folder)
    html = html.replace(' aria-current="page">RU<', '>RU<')
    html = html.replace('hreflang="%s">' % code, 'hreflang="%s" aria-current="page">' % code)
    os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
    open(os.path.join(ROOT, folder, 'index.html'), 'w', encoding='utf-8').write(html)
    # проверка: остались ли непереведённые русские фразы
    body = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.S)
    left = [t.strip() for t in re.findall(r'>([^<]+)<', body) if t.strip() in tr]
    left += [x for g in re.findall(r'"([^"\n]*)"|\'([^\'\n]*)\'', body) for t in g for x in t.split('<br>') if x in tr and x not in tr.values()]
    left = [t for t in left if tr.get(t) != t]
    if left:
        ok = False; print(folder, 'не переведено:', sorted(set(left)))
    print(folder, 'готово')
sys.exit(0 if ok else 1)
