#!/usr/bin/env python3
"""Собрать отчёт .docx в формате образца пользователя (без титульника).

python3 build_report.py <spec.json> <out.docx> [образец.docx]
Образец берётся только ради стилей и полей; по умолчанию assets/report-sample.docx.
Если пользователь прислал свой свежий отчёт — передать его третьим аргументом.

spec.json:
{
  "header": "Домашнее задание",                 # жирный, первая строка
  "topic": "Обработка исключений.",               # «Тема: ...» с отступом
  "tasks": [
    {"title": "Написать программу, которая ...",  # после жирного «Задание N.»
     "code": "путь/к/файлу.cpp",
     "image": "путь/к/скрину.png",               # можно null — тогда без рисунка
     "caption": "Консольное приложение с ...",    # → «Рис. N ...» 12, по центру, НЕ курсив
     "result": "Мы научились писать программу, которая ..."}   # → «Результат: ...»
  ]
}
Формат образца: Times New Roman 14, по ширине, одинарный интервал, поля 30/15/20/20 мм,
код — обычным Times New Roman 14 по строке на абзац, без рамок и подсветки.
Однобуквенные слова в конце строки скрипт сам переносит разрывом строки (Shift+Enter), см. fix_hanging.
'\n' в title/result/caption — ручной разрыв строки.
"""
import json, os, re, shutil, subprocess, sys, tempfile, zipfile
from xml.sax.saxutils import escape
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
F = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'

def rpr(b=False, i=False, sz=28, en=False):
    return ('<w:rPr>' + F + ('<w:b/><w:bCs/>' if b else '') + ('<w:i/><w:iCs/>' if i else '')
            + f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>' + ('<w:lang w:val="en-US"/>' if en else '') + '</w:rPr>')

def run(t, **k):
    """'\n' в тексте = разрыв строки <w:br/> (Shift+Enter в Word)."""
    if not t:
        return ''
    parts = [f'<w:t xml:space="preserve">{escape(x)}</w:t>' if x else '' for x in t.split('\n')]
    return f'<w:r>{rpr(**k)}' + '<w:br/>'.join(parts) + '</w:r>'

def para(runs='', jc='both', ind='', **k):
    return f'<w:p><w:pPr>{ind}<w:jc w:val="{jc}"/>{rpr(**k)}</w:pPr>{runs}</w:p>'

def picture(rid, n, path):
    w, h = Image.open(path).size
    cx = 5940425; cy = int(cx * h / w)          # во всю ширину текста (16,5 см)
    return (f'<w:p><w:pPr><w:jc w:val="both"/>{rpr()}</w:pPr><w:r>{rpr()}<w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{100 + n}" name="Рисунок {n}"/><wp:cNvGraphicFramePr>'
            '<a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/>'
            '</wp:cNvGraphicFramePr><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{100 + n}" name=""/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
            '</wp:inline></w:drawing></w:r></w:p>')

def build(spec, out, tpl, base):
    tmp = tempfile.mkdtemp()
    zipfile.ZipFile(tpl).extractall(tmp)
    media = os.path.join(tmp, 'word', 'media')
    shutil.rmtree(media, ignore_errors=True); os.makedirs(media)
    relp = os.path.join(tmp, 'word', '_rels', 'document.xml.rels')
    rels = open(relp, encoding='utf-8').read()
    rels = re.sub(r'<Relationship [^>]*Target="media/[^"]*"[^>]*/>', '', rels)
    ct = os.path.join(tmp, '[Content_Types].xml'); c = open(ct, encoding='utf-8').read()
    if 'Extension="png"' not in c:
        c = c.replace('<Default ', '<Default Extension="png" ContentType="image/png"/><Default ', 1)
        open(ct, 'w', encoding='utf-8').write(c)

    body = [para(run(spec.get('header', 'Домашнее задание'), b=True), b=True),
            para(run('Тема: ' + spec['topic']), ind='<w:ind w:left="1416" w:firstLine="708"/>')]
    pic = 0
    for n, t in enumerate(spec['tasks'], 1):
        body.append(para(run(f'Задание {n}.', b=True) + run(' ', b=True) + run(t['title'])))
        body.append(para(run('Код') + run(':', en=True), en=True))
        src = open(os.path.join(base, t['code']), encoding='utf-8-sig').read()
        for line in src.splitlines():
            body.append(para(run(line.replace('\t', '    '), en=True), en=True))
        body.append(para())
        if t.get('image'):
            pic += 1; rid = f'rIdImg{pic}'
            shutil.copy(os.path.join(base, t['image']), os.path.join(media, f'image{pic}.png'))
            rels = rels.replace('</Relationships>',
                f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                f'Target="media/image{pic}.png"/></Relationships>')
            body.append(picture(rid, pic, os.path.join(media, f'image{pic}.png')))
            body.append(para(run(f'Рис. {pic} ' + t['caption'], sz=24), jc='center', sz=24))   # подпись НЕ курсивом
            body.append(para(jc='center'))
        body.append(para(run('Результат: ' + t['result'])))
        body.append(para())
    open(relp, 'w', encoding='utf-8').write(rels)
    dp = os.path.join(tmp, 'word', 'document.xml'); x = open(dp, encoding='utf-8').read()
    s = x.find('<w:body>') + len('<w:body>'); e = x.find('<w:sectPr')
    open(dp, 'w', encoding='utf-8').write(x[:s] + ''.join(body) + x[e:])
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(tmp):
            for f in files:
                full = os.path.join(root, f); z.write(full, os.path.relpath(full, tmp))
    shutil.rmtree(tmp)

# Однобуквенные слова (с, и, а, в, к, о, у, я…) не должны висеть в конце строки:
# пользователь переносит их на новую строку через Shift+Enter. Делаем так же:
# собираем PDF (LibreOffice, Liberation Serif = метрики Times New Roman), ищем строки,
# которые кончаются одной буквой, и ставим '\n' (<w:br/>) перед этой буквой в тексте.
SHORT = re.compile(r'(?:^|\s)([А-Яа-яЁёA-Za-z])$')
FIELDS = ('title', 'result', 'caption')

def pdf_lines(docx):
    tmp = tempfile.mkdtemp()
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', tmp, docx],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    pdf = os.path.join(tmp, os.path.splitext(os.path.basename(docx))[0] + '.pdf')
    txt = subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True, check=True).stdout
    shutil.rmtree(tmp)
    return [l.strip() for l in txt.split('\n')]

def fix_hanging(spec, lines):
    changed = False
    for i, line in enumerate(lines[:-1]):
        if not SHORT.search(line) or not lines[i + 1]:
            continue
        nxt = lines[i + 1].split()[0]
        words = line.split()[-5:]                     # хвост строки (без «Задание N.», «Рис. N» в начале)
        while words:
            tail = ' '.join(words)
            hit = None
            for t in spec['tasks']:
                for f in FIELDS:
                    v = t.get(f) or ''
                    k = v.replace('\n', ' ').find(tail + ' ' + nxt)
                    if k >= 0:
                        hit = (t, f, v, k + len(tail) - 1)   # позиция одиночной буквы
                        break
                if hit: break
            if hit:
                t, f, v, pos = hit
                if pos > 0 and v[pos - 1] == ' ':
                    t[f] = v[:pos - 1] + '\n' + v[pos:]   # пробел перед буквой -> разрыв строки
                    changed = True
                break
            words = words[1:]
    return changed

def main():
    spec = json.load(open(sys.argv[1], encoding='utf-8'))
    out = sys.argv[2]
    tpl = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, '..', 'assets', 'report-sample.docx')
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    for _ in range(6):
        build(spec, out, tpl, base)
        if not shutil.which('soffice') or not fix_hanging(spec, pdf_lines(out)):
            break
    print(out)

if __name__ == '__main__':
    main()
