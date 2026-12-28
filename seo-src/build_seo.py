# -*- coding: utf-8 -*-
"""
GOLF PRIME 西インター店 SEOサイト（HP）ビルドスクリプト

使い方:  python seo-src/build_seo.py
入力:    seo-src/pages/<path>/page.html … 1ページ1ファイル（記事本文）
           1行目 <!-- title: ... -->   … <title>とOGタイトル
           2行目 <!-- description: ... --> … meta description（検索結果の説明文）
           <article>…</article>        … 本文（h1・結論を3行で・見出し・FAQ）
           <section class="related">…</section> … 任意。「あわせて読みたい」
         リンクはサイト内絶対パス（例 /practice/slice/）で書く。画像は /assets/xxx.jpg
         セクション一覧ページ（/beginner/ など）のカード一覧と、トップページのカード一覧は
         配下の記事から自動生成されるので、記事を追加するだけで一覧に載る
         AI・検索向けの「店の情報の札」（構造化データ）も全ページに自動で入る（画面には出ない。ld_json）
出力:    guide/<path>/index.html, guide/sitemap.xml, guide/sitemap.html, robots.txt
公開URL: https://golfprime-nishiinter.github.io/guide/
"""
import re, os, sys, io, html, json, datetime, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, 'seo-src', 'pages')
OUT = os.path.join(ROOT, 'guide')
BASE = '/guide'
ORIGIN = 'https://golfprime-nishiinter.github.io'
GA4 = 'G-9ZW4ME7C39'
SITE = 'GOLF PRIME 金沢西インター店'
FORM = 'https://golfprime.jp/form/nishiinter/'
LINE = 'https://line.me/R/ti/p/@350tbhny'

def esc(t):
    return html.escape(t, quote=True)

# ---------- 共通パーツ ----------
STYLE = io.open(os.path.join(ROOT, 'seo-src', 'style.css'), encoding='utf-8').read()
FONTS = '<link href="https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@700;800&family=Noto+Sans+JP:wght@400;500;700&display=swap" rel="stylesheet">'
FAVICON = io.open(os.path.join(ROOT, 'seo-src', 'favicon.txt'), encoding='utf-8').read().strip()
GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>\n'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag('js',new Date());gtag('config','%s');</script>" % (GA4, GA4))

NAV = [('/', 'ホーム'), ('/price/', '料金'), ('/facility/', '設備'), ('/lesson/', 'レッスン'),
       ('/beginner/', '初心者ガイド'), ('/practice/', '練習法'), ('/simulator/', '数値の見方'),
       ('/gear/', '道具'), ('/access/', 'アクセス'), ('/faq/', 'FAQ')]

HEADER = ('<header class="site-head">\n'
          '  <a class="logo" href="%s/"><span class="logo-gp">GOLF PRIME</span><span class="logo-sub">金沢西インター店</span></a>\n'
          '  <button class="nav-toggle" aria-label="メニュー" aria-expanded="false" data-nav-toggle>☰</button>\n'
          '  <nav class="site-nav" data-nav>' % BASE
          + ''.join('<a href="%s%s">%s</a>' % (BASE, p, t) for p, t in NAV)
          + '<a class="nav-cta" href="%s" rel="noopener">無料体験</a></nav>\n</header>' % FORM)

CTA = ('<section class="cta-box">\n'
       '  <h2>まずは無料体験から</h2>\n'
       '  <p class="cta-camp"><span data-mdw="{M}月{D}日({W})">月末</span>まで、初期費用＆初月利用料 0円</p>\n'
       '  <p>月額7,700円(税込)で24時間365日・回数制限なし。貸クラブがあるので手ぶらでOK、しつこい勧誘はありません。</p>\n'
       '  <div class="cta-btns">\n'
       '    <a class="btn btn-main" href="%s" rel="noopener">無料体験を予約する<small>フォームで1分・24時間受付</small></a>\n'
       '    <a class="btn btn-line" href="%s" rel="noopener">LINEで質問・相談する<small>公式LINEに登録して気軽に聞く</small></a>\n'
       '  </div>\n'
       '  <p class="cta-note">※体験のお申し込みは店頭では受け付けておりません。フォームまたはLINEからお願いします。</p>\n'
       '</section>' % (FORM, LINE))

FOOTER = ('<footer class="site-foot">\n  <div class="foot-store">\n'
          '    <p class="foot-name">GOLF PRIME 金沢西インタースタジオ</p>\n'
          '    <p>〒921-8061 石川県金沢市森戸2丁目198<br>営業時間：24時間・年中無休｜TEL：090-9443-0562<br>金沢西インターすぐそば・駐車場あり</p>\n'
          '    <p><a href="https://www.google.com/maps/search/%%E3%%82%%B4%%E3%%83%%AB%%E3%%83%%95%%E3%%83%%97%%E3%%83%%A9%%E3%%82%%A4%%E3%%83%%A0%%E9%%87%%91%%E6%%B2%%A2%%E8%%A5%%BF%%E3%%82%%A4%%E3%%83%%B3%%E3%%82%%BF%%E3%%83%%BC%%E3%%82%%B9%%E3%%82%%BF%%E3%%82%%B8%%E3%%82%%AA" rel="noopener">Googleマップで開く</a>｜<a href="https://golfprime.jp/nishiinter/" rel="noopener">公式サイト</a>｜<a href="%s/sitemap.html">サイトマップ</a></p>\n'
          '  </div>\n  <p class="copy">© GOLF PRIME</p>\n</footer>' % BASE)

STICKY = ('<div class="stickybar">\n  <a class="sb-line" href="%s" rel="noopener">LINEで相談</a>\n'
          '  <a class="sb-main" href="%s" rel="noopener">無料体験を予約</a>\n</div>' % (LINE, FORM))

MODAL = ('<div class="exit-modal" id="exitModal" role="dialog" aria-modal="true" aria-hidden="true">\n  <div class="m-inner">\n'
         '    <button class="m-close" aria-label="閉じる" data-close>✕</button>\n'
         '    <p class="m-until"><span data-mdw="{M}月{D}日({W})">月末</span>まで</p><p class="m-big">初期費用＆初月利用料 0円は<br>今月で終了です</p>\n'
         '    <p class="m-h">ちょっと待ってください！</p>\n'
         '    <p>月額7,700円(税込)だけで24時間打ち放題。まずは無料体験で試してみませんか？</p>\n'
         '    <a class="btn btn-main" href="%s" rel="noopener">無料体験を予約する</a>\n'
         '    <a class="btn btn-line" href="%s" rel="noopener">LINEで質問・相談する</a>\n'
         '    <button class="m-later" data-close>あとで検討する</button>\n  </div>\n</div>' % (FORM, LINE))

SCRIPT = io.open(os.path.join(ROOT, 'seo-src', 'site.js'), encoding='utf-8').read()

# ---------- ページ読み込み ----------
def load_pages():
    pages = {}
    for dirpath, _, files in os.walk(PAGES):
        if 'page.html' not in files:
            continue
        rel = os.path.relpath(dirpath, PAGES).replace(os.sep, '/')
        path = '/' if rel == '.' else '/' + rel + '/'
        src = io.open(os.path.join(dirpath, 'page.html'), encoding='utf-8').read()
        title = re.search(r'<!--\s*title:\s*(.*?)\s*-->', src).group(1)
        desc = re.search(r'<!--\s*description:\s*(.*?)\s*-->', src).group(1)
        article = re.search(r'<article>(.*?)</article>', src, re.S).group(1).strip()
        rel_m = re.search(r'<section class="related">.*?</section>', src, re.S)
        h1 = re.search(r'<h1>(.*?)</h1>', article, re.S)
        # <article> と「あわせて読みたい」の外に書いた文は、ページに出ずに捨てられる（最後の検査で止める）
        outside = re.sub(r'<!--.*?-->|<article>.*?</article>|<section class="related">.*?</section>', '', src, flags=re.S).strip()
        pages[path] = dict(path=path, title=title, desc=desc, article=article, outside=outside,
                           related=rel_m.group(0) if rel_m else '',
                           h1=re.sub(r'<[^>]+>', '', h1.group(1)) if h1 else title.split('｜')[0],
                           mtime=datetime.date.fromtimestamp(os.path.getmtime(os.path.join(dirpath, 'page.html'))))
    return pages

pages = load_pages()

def section_of(path):
    parts = path.strip('/').split('/')
    return '/' + parts[0] + '/' if path != '/' else '/'

def children(section):
    return sorted(p for p in pages if p != section and section_of(p) == section and p.count('/') == 3)

def short_title(p):
    return pages[p]['title'].split('｜GOLF PRIME')[0]

def cards(section):
    return ('<div class="cards">' + ''.join(
        '<a class="card" href="%s"><h3>%s</h3><p>%s</p></a>' % (c, esc(short_title(c)), esc(pages[c]['desc']))
        for c in children(section)) + '</div>')

def to_base(fragment):
    fragment = re.sub(r'(href|src)="/(?!/)', r'\1="%s/' % BASE, fragment)
    return fragment

DEADLINE_RE = re.compile(r'\d{1,2}月\d{1,2}日\([日月火水木金土]\)')
def dyn_deadline(fragment):
    # 画面では site.js が今月末の日付に書き換える。AIや検索の読み取りは元の文だけを読むので、
    # 元の文には決まった日付を残さず「月末」と書く（9月30日の表示が12月まで残っていたため。2026-12-28）
    return DEADLINE_RE.sub('<span data-mdw="{M}月{D}日({W})">月末</span>', fragment)

def crumb(p):
    if p == '/':
        return ''
    sec = section_of(p)
    items = ['<a href="%s/">ホーム</a>' % BASE]
    if p != sec and sec in pages:
        items.append('<a href="%s%s">%s</a>' % (BASE, sec, esc(short_title(sec))))
    items.append('<span>%s</span>' % esc(pages[p]['h1']))
    return '<nav class="crumb" aria-label="パンくず">' + ' › '.join(items) + '</nav>'

# ---------- AI・検索向けの「店の情報の札」（構造化データ JSON-LD） ----------
# 2026-12-28 康太さん承認で追加。画面には出ない。書くのは、そのページに載せている事実だけ
STORE_ID = ORIGIN + BASE + '/#store'
SITE_ID = ORIGIN + BASE + '/#website'

def git_dates():
    """記事の公開日（最初のコミット）と更新日（最後のコミット）。未コミットの記事・直したページは今日の日付"""
    today = datetime.date.today().isoformat()
    first, last = {}, {}
    def git(*args):
        return subprocess.run(['git', '-c', 'core.quotepath=false'] + list(args), cwd=ROOT,
                              capture_output=True, encoding='utf-8', check=True).stdout.splitlines()
    try:
        day = today
        for line in git('log', '--format=@%ad', '--date=short', '--name-only', '--', 'seo-src/pages'):
            if line.startswith('@'):
                day = line[1:]
            elif line:
                last.setdefault(line, day)
                first[line] = day
        for line in git('diff', '--name-only', 'HEAD', '--', 'seo-src/pages'):
            last[line] = today
    except (OSError, subprocess.CalledProcessError):
        pass
    def dates(p):
        key = 'seo-src/pages' + p + 'page.html'
        return first.get(key, today), last.get(key, today)
    return dates

page_dates = git_dates()

def plain(fragment):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', fragment))).strip()

def offer(name, price, monthly=False):
    spec = {'@type': 'UnitPriceSpecification', 'price': price, 'priceCurrency': 'JPY', 'valueAddedTaxIncluded': True}
    if monthly:
        spec['unitCode'] = 'MON'
    return {'@type': 'Offer', 'name': name, 'price': price, 'priceCurrency': 'JPY', 'priceSpecification': spec}

def store_node(p):
    offers = [offer('月会費（24時間・回数制限なし）', 7700, monthly=True)]
    if p == '/price/':  # 初期費用とほかのプランは料金ページにだけ載せているので、札も料金ページだけ
        offers += [offer('ジュニアサポートプラン（18歳以下のジュニア1名とご家族の大人1名）', 9900, monthly=True),
                   offer('法人プラン（2名の場合。人数は相談）', 11000, monthly=True),
                   offer('入会金', 5000), offer('システム利用料', 5000)]
    return {
        '@type': 'SportsActivityLocation', '@id': STORE_ID, 'name': SITE,
        'alternateName': ['GOLF PRIME 金沢西インタースタジオ', 'ゴルフプライム金沢西インタースタジオ'],
        'description': '金沢西インターすぐそばの、24時間・年中無休のインドアゴルフ練習場。月額7,700円(税込)で回数制限なし。貸クラブ・駐車場あり。',
        'url': ORIGIN + BASE + '/', 'image': ORIGIN + BASE + '/assets/img_14cc5aa0f6.jpg',
        'telephone': '+81-90-9443-0562',
        'address': {'@type': 'PostalAddress', 'postalCode': '921-8061', 'addressCountry': 'JP',
                    'addressRegion': '石川県', 'addressLocality': '金沢市', 'streetAddress': '森戸2丁目198'},
        'geo': {'@type': 'GeoCoordinates', 'latitude': 36.55777, 'longitude': 136.59861},
        'hasMap': 'https://www.google.com/maps?cid=4953749758869920398',
        'openingHoursSpecification': {'@type': 'OpeningHoursSpecification',
                                      'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
                                      'opens': '00:00', 'closes': '23:59'},
        'priceRange': '月額7,700円(税込)', 'currenciesAccepted': 'JPY', 'makesOffer': offers,
        'amenityFeature': [{'@type': 'LocationFeatureSpecification', 'name': n, 'value': True} for n in ('駐車場', '貸クラブ')],
        'sameAs': ['https://golfprime.jp/nishiinter/', 'https://www.instagram.com/golfprime_nishiinter/'],
    }

def ld_json(p):
    pg, url, sec = pages[p], ORIGIN + BASE + p, section_of(p)
    published, modified = page_dates(p)
    page = {'url': url, 'description': plain(pg['desc']), 'inLanguage': 'ja', 'dateModified': modified, 'isPartOf': {'@id': SITE_ID}}
    if p != sec:  # 記事
        page.update({'@type': 'Article', '@id': url + '#article', 'headline': plain(pg['h1']), 'mainEntityOfPage': url,
                     'datePublished': published, 'author': {'@id': STORE_ID}, 'publisher': {'@id': STORE_ID}})
    elif p != '/' and children(p):  # 記事の一覧ページ
        page.update({'@type': 'CollectionPage', '@id': url + '#page', 'name': plain(short_title(p))})
    else:  # トップ・料金・設備・アクセスなど
        page.update({'@type': 'WebPage', '@id': url + '#page', 'name': plain(short_title(p)), 'about': {'@id': STORE_ID}})
    graph = [store_node(p),
             {'@type': 'WebSite', '@id': SITE_ID, 'url': ORIGIN + BASE + '/', 'name': SITE, 'inLanguage': 'ja', 'publisher': {'@id': STORE_ID}},
             page]
    if p != '/':  # パンくず（画面の表示と同じ並び）
        trail = [('ホーム', '/')] + ([(short_title(sec), sec)] if p != sec and sec in pages else []) + [(pg['h1'], p)]
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': plain(n), 'item': ORIGIN + BASE + q} for i, (n, q) in enumerate(trail, 1)]})
    qa = re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>', pg['article'], re.S)
    if qa:  # よくある質問（画面に出ている文のまま）
        graph.append({'@type': 'FAQPage', '@id': url + '#faq', 'mainEntity': [
            {'@type': 'Question', 'name': plain(q), 'acceptedAnswer': {'@type': 'Answer', 'text': plain(a)}} for q, a in qa]})
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, separators=(',', ':'))
    return '<script type="application/ld+json">%s</script>' % data.replace('<', '\\u003c')

def render(p):
    pg = pages[p]
    body = pg['article']
    if p == '/':
        # トップ: セクション見出しの下のカード一覧を自動生成に置き換え
        def re_cards(m):
            sec = m.group(2)
            return '<h3>%s</h3>\n%s' % (m.group(1), cards(sec))
        body = re.sub(r'<h3>([^<]*)</h3>\s*<p><div class="cards"><a class="card" href="(/[^/]+/)[^"]*".*?</div></p>', re_cards, body, flags=re.S)
        body = body.replace('<!-- CTA -->', CTA)
    elif p == section_of(p) and children(p):
        body = body.rstrip() + '\n' + cards(p)
    body = dyn_deadline(to_base(body))
    related = to_base(pg['related'])
    url = ORIGIN + BASE + p
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(pg['title'])}</title>
<meta name="description" content="{esc(pg['desc'])}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{'website' if p == '/' else 'article'}">
<meta property="og:title" content="{esc(pg['title'])}">
<meta property="og:description" content="{esc(pg['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{SITE}">
{FONTS}
{FAVICON}
{ld_json(p)}
{GA}
<style>{STYLE}</style>
</head>
<body>
{HEADER}
<main class="wrap">
  {crumb(p)}
  <article>
{body}
  </article>
  {CTA}
  {related}
</main>
{FOOTER}
{STICKY}
{MODAL}
{SCRIPT}
</body>
</html>
"""

# ---------- 出力 ----------
if os.path.isdir(OUT):
    for name in os.listdir(OUT):
        if name != 'assets':
            q = os.path.join(OUT, name)
            shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)

for p in pages:
    d = os.path.join(OUT, p.strip('/').replace('/', os.sep)) if p != '/' else OUT
    os.makedirs(d, exist_ok=True)
    io.open(os.path.join(d, 'index.html'), 'w', encoding='utf-8', newline='\n').write(render(p))

xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for p in sorted(pages):
    xml.append('  <url><loc>%s%s%s</loc><lastmod>%s</lastmod></url>' % (ORIGIN, BASE, p, pages[p]['mtime'].isoformat()))
xml.append('</urlset>')
io.open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8', newline='\n').write('\n'.join(xml) + '\n')

groups = {}
for p in sorted(pages):
    groups.setdefault(section_of(p), []).append(p)
items = ''.join('<h2>%s</h2><ul>%s</ul>' % (esc(short_title(sec)) if sec in pages else sec,
                ''.join('<li><a href="%s%s">%s</a></li>' % (BASE, p, esc(short_title(p))) for p in lst))
                for sec, lst in groups.items())
sm = render('/')  # 雛形として使い、中身だけ差し替える
sm = re.sub(r'<script type="application/ld\+json">.*?</script>\n', '', sm, flags=re.S)  # トップページの札は外す
sm = re.sub(r'<title>.*?</title>', '<title>サイトマップ｜%s</title>' % SITE, sm)
sm = re.sub(r'<main class="wrap">.*?</main>', '<main class="wrap"><article><h1>サイトマップ</h1><section class="related">%s</section></article>%s</main>' % (items, CTA), sm, flags=re.S)
sm = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s%s/sitemap.html"><meta name="robots" content="noindex,follow">' % (ORIGIN, BASE), sm)
io.open(os.path.join(OUT, 'sitemap.html'), 'w', encoding='utf-8', newline='\n').write(sm)

io.open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8', newline='\n').write(
    'User-agent: *\nAllow: /\nSitemap: %s%s/sitemap.xml\n' % (ORIGIN, BASE))

# ---------- 内部リンク検査 ----------
broken = []
for p in pages:
    d = os.path.join(OUT, p.strip('/').replace('/', os.sep)) if p != '/' else OUT
    doc = io.open(os.path.join(d, 'index.html'), encoding='utf-8').read()
    for href in re.findall(r'(?:href|src)="(%s/[^"#]*)"' % BASE, doc):
        rel = href[len(BASE) + 1:]
        target = os.path.join(OUT, rel.replace('/', os.sep))
        if rel.endswith('/') or rel == '':
            target = os.path.join(target, 'index.html')
        if not os.path.isfile(target):
            broken.append((p, href))
    for href in re.findall(r'href="(/[^"]*)"', doc):
        if not href.startswith(BASE):
            broken.append((p, 'missing base: ' + href))
print('pages:', len(pages), ' broken links:', len(broken))
for b in broken:
    print('  BROKEN', b)
dropped = [p for p in pages if pages[p]['outside']]
for p in dropped:
    print('  DROPPED', p, '<article> の外に書いた文があり、ページに出ない。</article> の前に移す:', pages[p]['outside'][:60])
sys.exit(1 if broken or dropped else 0)
