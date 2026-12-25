#!/usr/bin/env python3
"""Preview the actual ring scene draw commands with generated firmware glyphs.

This is an illustrative layout preview, not a physical AirDot framebuffer.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import math

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT_IDS = ['ui_font_summary_temperature', 'ui_font_summary_temperature_unit',
            'ui_font_summary_secondary', 'ui_font_summary_header',
            'ui_font_summary_ring', 'ui_font_summary_status', 'ui_font_summary_action']


class BitmapFont:
    def __init__(self, source, name):
        match = re.search(r'new\(' + name + r'\) font::Font\((font_glyph_id_\d+), (\d+), (\d+), (\d+),.*?, 1\);', source)
        if not match:
            raise ValueError(f'Generated 1-bpp font not found: {name}')
        glyph_id, _, _, height = match.groups()
        self.height = int(height)
        table = re.search(r'static const font::Glyph ' + glyph_id + r'\[\] = \{(.*?)\};', source).group(1)
        self.glyphs = {}
        buffers = {}
        for g in re.finditer(r'\{(\d+), \((\w+) \+ (\d+)\), (\d+), (-?\d+), (-?\d+), (\d+), (\d+)\}', table):
            code, buffer, offset, advance, x, y, width, glyph_height = g.groups()
            offset, advance, x, y, width, glyph_height = map(int, (offset, advance, x, y, width, glyph_height))
            if buffer not in buffers:
                data = re.search(r'uint8_t ' + buffer + r'\[\] PROGMEM = \{(.*?)\};', source).group(1)
                buffers[buffer] = bytes(int(b, 16) for b in re.findall(r'0x([0-9A-Fa-f]{2})', data))
            bitmap = Image.new('L', (width, glyph_height))
            raw = buffers[buffer]
            bitmap.putdata([255 if raw[offset + bit // 8] & (0x80 >> (bit % 8)) else 0
                            for bit in range(width * glyph_height)])
            self.glyphs[chr(int(code))] = (advance, x, y, bitmap)

    def width(self, text, spacing=0):
        return sum(self.glyphs[c][0] for c in text) + max(0, len(text) - 1) * spacing

    def draw(self, image, text, x, y, color='white', spacing=0):
        for c in text:
            advance, dx, dy, bitmap = self.glyphs[c]
            image.paste(color, (int(x + dx), int(y + dy)), bitmap)
            x += advance + spacing



def font_header(fonts):
    out = ['#pragma once', 'inline AirDot::indoor::Fonts preview_fonts() {']
    for i, (name, font) in enumerate(fonts.items()):
        advances = ','.join('{%d,%d}' % (ord(c), data[0]) for c, data in font.glyphs.items())
        out.append('static const lv_font_t f%d{"%s",%d,{%s}};' % (i, name, font.height, advances))
    out.append('return {' + ','.join('&f%d' % i for i in range(len(fonts))) + '};}')
    return '\n'.join(out)


def render(fonts, data):
    background = '#000000' if data['dark'] else '#ffffff'
    image = Image.new('RGB', (480, 480), background)
    draw = ImageDraw.Draw(image)
    for command in data['draws']:
        kind = command['kind']
        color = '#%06x' % command['color']
        if kind == 'text':
            font = fonts[command['font']]
            text = command['text']
            x1, y1, x2, y2 = command['area']
            width = font.width(text)
            if width > x2 - x1 + 1:
                raise ValueError(f'Text wider than its firmware box: {text!r}, {width}px > {x2-x1+1}px')
            x = x1 + (x2-x1+1-width)//2 if command['align'] == 1 else x1
            font.draw(image, text, x, y1, color)
        elif kind == 'rect':
            args = {'outline': color, 'width': command['width']} if command['outline'] else {'fill': color}
            draw.rounded_rectangle(command['area'], radius=command['radius'], **args)
        elif kind == 'arc':
            x, y = command['p1']; radius = command['radius']; width = command['width']
            draw.arc((x-radius, y-radius, x+radius, y+radius), command['start'], command['end'], fill=color, width=width)
            for angle in [command['start'], command['end']]:
                theta = math.radians(angle)
                cx, cy = x+(radius-width/2)*math.cos(theta), y+(radius-width/2)*math.sin(theta)
                draw.ellipse((cx-width/2, cy-width/2, cx+width/2, cy+width/2), fill=color)
        elif kind == 'line':
            draw.line([tuple(command['p1']), tuple(command['p2'])], fill=color, width=command['width'])
    # Detect clipped foreground before applying the circular display mask.
    raw = image.load()
    bg = (0,0,0) if data['dark'] else (255,255,255)
    for y in range(480):
        for x in range(480):
            if (x-240)**2+(y-240)**2 > 238**2 and raw[x,y] != bg:
                raise ValueError(f'Foreground outside round display at {x},{y}')
    mask = Image.new('L', (480,480))
    ImageDraw.Draw(mask).ellipse((1,1,478,478), fill=255)
    outside = Image.new('RGB', (480,480), '#141820')
    outside.paste(image, mask=mask)
    return outside


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generated', type=Path, default=ROOT / '.esphome/build/airdot/src/main.cpp')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.generated.read_text()
    fonts = {name: BitmapFont(source, name) for name in FONT_IDS}
    sheet = Image.new('RGB', (1536,602), '#141820')
    caption_font = ImageFont.truetype(str(ROOT / '.esphome/font/Roboto@400@False@v1.ttf'), 22)
    captions = ImageDraw.Draw(sheet)
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        (directory / 'generated_fonts.h').write_text(font_header(fonts))
        binary = directory / 'scene'
        subprocess.run(['g++','-std=c++17','-DINDOOR_PREVIEW_FONTS','-I',str(directory),
            '-I',str(ROOT / 'tests/stubs/indoor'),'-I',str(ROOT),
            str(ROOT / 'tests/indoor_scene_host.cpp'),'-o',str(binary)], check=True)
        rendered = {}
        for case in ['good','pv','poor','critical','all','pv-stale','missing','warmup','light']:
            data = json.loads(subprocess.check_output([str(binary),'json',case],text=True))
            rendered[case] = render(fonts,data)
        for index,(case,title) in enumerate([('good','Alle Luftwerte gut'),('pv','Optional: PV-Batterie'),('poor','Schlechtester Wert im Fokus')]):
            x = 16 + index * 512
            sheet.paste(rendered[case], (x,58))
            captions.text((x+240,26),title,font=caption_font,fill='white',anchor='mm')
    captions.text((768,574),'Layout-Vorschau · Beispielwerte · keine Aufnahme des Hausgeräts',
                  font=caption_font,fill='#a4acba',anchor='mm')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(args.output)
    print('Nine scene variants checked; actual C++ draw commands and generated firmware glyphs.')
    print(args.output)


if __name__ == '__main__':
    main()
