#!/usr/bin/env python3
"""Нарисовать «скриншот» консоли отладки Visual Studio (Windows Terminal, тёмная тема).

python3 console_shot.py <out.png> <ИмяПроекта> <файл_с_выводом.txt> [код_возврата]
В файле — то, что видно в консоли (ввод пользователя пишется в той же строке, как в настоящей консоли).
Хвост «C:\\Users\\stud\\...exe (процесс N) завершил работу с кодом 0» добавляется сам.
Цвета: маркер \x1b[<attr>w (его печатает SetConsoleTextAttribute из заглушки windows.h),
attr — как в WinAPI: младшие 4 бита — цвет текста, старшие — фон. Так можно просто сохранить вывод check_cpp.sh.
Это ЗАМЕНА настоящего скрина — пользователя всегда предупреждать, что лучше снять свой (Ctrl+F5).
"""
import random, re, sys
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
UI = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
# палитра Windows Terminal (Campbell), индексы как в SetConsoleTextAttribute
PAL = ['0C0C0C', '0037DA', '13A10E', '3A96DD', 'C50F1F', '881798', 'C19C00', 'CCCCCC',
       '767676', '3B78FF', '16C60C', '61D6D6', 'E74856', 'B4009E', 'F9F1A5', 'F2F2F2']
PAL = [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in PAL]
MARK = re.compile(r'\x1b\[(\d+)w')

def plain(l):
    return MARK.sub('', l)

def shot(lines, out, W=1127, H=631):
    im = Image.new('RGB', (W, H), (12, 12, 12)); d = ImageDraw.Draw(im)
    g = (220, 220, 220)
    d.rectangle([0, 0, W, 46], fill=(32, 32, 32))
    d.rounded_rectangle([14, 8, 250, 52], radius=8, fill=(12, 12, 12))
    d.rectangle([26, 24, 40, 36], outline=(200, 200, 200))
    d.text((50, 24), 'Консоль отладки Microsoft Vi', font=ImageFont.truetype(UI, 12), fill=(240, 240, 240))
    d.rectangle([220, 14, 248, 46], fill=(12, 12, 12))
    d.line([229, 26, 237, 34], fill=g); d.line([237, 26, 229, 34], fill=g)
    d.line([271, 30, 281, 30], fill=g); d.line([276, 25, 276, 35], fill=g)
    d.line([302, 28, 306, 32], fill=g); d.line([306, 32, 310, 28], fill=g)
    d.line([1000, 27, 1010, 27], fill=g); d.rectangle([1046, 22, 1055, 31], outline=g)
    d.line([1092, 22, 1101, 31], fill=g); d.line([1101, 22, 1092, 31], fill=g)
    f = ImageFont.truetype(FONT, 14); y = 58; cw = d.textlength('M', font=f); attr = 7
    for l in lines:
        x = 0
        tokens = MARK.split(l)          # текст, attr, текст, attr, ...
        for k, tok in enumerate(tokens):
            if k % 2:
                attr = int(tok); continue
            for ch in tok:
                if x >= 118: x = 0; y += 19
                px = 15 + x * cw
                if attr >> 4:
                    d.rectangle([px, y, px + cw, y + 19], fill=PAL[(attr >> 4) & 15])
                d.text((px, y), ch, font=f, fill=PAL[attr & 15]); x += 1
        y += 19
    d.line([16 + x * cw, y - 19, 16 + x * cw, y - 3], fill=(204, 204, 204))
    im.save(out)

def main():
    out, name, txt = sys.argv[1:4]
    code = sys.argv[4] if len(sys.argv) > 4 else '0'
    lines = open(txt, encoding='utf-8').read().rstrip('\n').split('\n')
    while len(lines) > 1 and not plain(lines[-1]).strip():   # хвостовые пустые строки (и строки из одних маркеров)
        last = lines.pop(); lines[-1] += last
    lines += ['\x1b[7w', f'C:\\Users\\stud\\{name}\\x64\\Debug\\{name}.exe (процесс {random.randint(2000, 15000)}) '
              f'завершил работу с кодом {code} (0x{int(code):x}).',
              'Чтобы автоматически закрывать консоль при остановке отладки, включите параметр "Сервис" ->"Параметры" ->"Отладка" -> "Автоматически закрыть консоль при остановке отладки".',
              'Нажмите любую клавишу, чтобы закрыть это окно…']
    shot(lines, out)

if __name__ == '__main__':
    main()
