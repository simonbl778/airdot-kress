#!/usr/bin/env python3
"""Render illustrative Indoor layouts using generated glyphs and the C++ model.

This is a layout preview, not a framebuffer capture from a physical AirDot.
Run after ESPHome code generation with the documented build environment.
"""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont
import yaml

ROOT = Path(__file__).resolve().parents[1]
COLORS = ['#20e840', '#ffd400', '#ff8c00', '#ff2b2b', '#ff006e']

EXPORT = r'''
#include "includes/airdot/ui/indoor_model.h"
#include "includes/airdot/air_quality/classification.h"
#include <iostream>
#include <cstdlib>
int main(int argc, char **argv) {
  if (argc != 6) return 1;
  using namespace AirDot;
  const AirQualityMetric metrics[] = {AirQualityMetric::PM25, AirQualityMetric::CO2,
      AirQualityMetric::VOC, AirQualityMetric::PM10, AirQualityMetric::NOX};
  const char *names[] = {"PM2.5", "CO₂", "VOC", "PM10", "NOx"};
  const char *units[] = {"µg/m³", "ppm", "Index", "µg/m³", "Index"};
  std::array<indoor::Reading, 5> readings;
  int worst = 0;
  for (size_t i = 0; i < readings.size(); ++i) {
    float value = sanitized_air_quality_metric_value(metrics[i], std::atof(argv[i + 1]));
    int level = threshold_level(value, metric_status_thresholds(AirQualityProfile::GLOBAL_WHO_EEA_STRICT, metrics[i]));
    readings[i] = {names[i], units[i], value, level, i == 0 || i == 3};
    worst = std::max(worst, level);
  }
  auto selected = indoor::select_attention(readings, false);
  auto bounds = indoor::attention_bounds(selected.count);
  std::cout << worst << '\t' << indoor::compact(selected.count) << '\t' << bounds.x << '\t' << bounds.y << '\n';
  for (size_t i = 0; i < selected.count; ++i) {
    const auto &r = selected.readings[i];
    auto rect = indoor::slot(i, selected.count);
    char value[24]; indoor::format_value(r, value, sizeof(value));
    std::cout << r.name << '\t' << r.unit << '\t' << value << '\t' << r.level << '\t' << rect.x << '\t' << rect.y << '\n';
  }
}
'''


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


def render(fonts, export, values):
    rows = subprocess.check_output([str(export), *map(str, values)], text=True).splitlines()
    level, grid, root_x, root_y = map(int, rows[0].split('\t'))
    image = Image.new('RGB', (480, 480), 'black')
    def text(name, value, x, y, color='white', spacing=0):
        fonts[name].draw(image, value, x, y, color, spacing)
    def width(name, value): return fonts[name].width(value)
    def centered(name, value, y, color='white', spacing=0):
        fonts[name].draw(image, value, (480 - fonts[name].width(value, spacing)) // 2, y, color, spacing)
    h = fonts['header']
    header_x = (480 - h.width('●') - 6 - h.width('Innen')) // 2
    text('header', '●', header_x, 18, COLORS[0])
    text('header', 'Innen', header_x + h.width('●') + 6, 20)
    x = (480 - width('temperature', '23.1') - 6 - width('temperature_unit', '°C')) // 2
    text('temperature', '23.1', x, 60)
    text('temperature_unit', '°C', x + width('temperature', '23.1') + 6, 99)
    total = width('secondary', '56') + width('unit', '%') + width('secondary', '979') + width('unit', 'hPa') + 36
    x = (480 - total) // 2
    for kind, value, y, gap in [('secondary', '56', 157, 6), ('unit', '%', 162, 24),
                               ('secondary', '979', 157, 6), ('unit', 'hPa', 162, 0)]:
        text(kind, value, x, y)
        x += width(kind, value) + gap
    language = yaml.safe_load((ROOT / 'i18n/de.yaml').read_text())['air_quality']
    status = language[['balanced', 'moderate', 'poor', 'unhealthy', 'hazardous'][level]]
    centered('status', status['status'], 198, COLORS[level], 1)
    centered('action', status['action'], 237)
    draw = ImageDraw.Draw(image)
    for row in rows[1:]:
        name, unit, value, raw_level, dx, dy = row.split('\t')
        x, y = root_x + int(dx), root_y + int(dy)
        dot_x, dot_y = x + (4 if grid else 0), y + (3 if grid else 11)
        draw.ellipse((dot_x, dot_y, dot_x + 25, dot_y + 25), fill=COLORS[int(raw_level)])
        text('compact_name' if grid else 'name', name, x + (38 if grid else 40), y + (0 if grid else 4))
        kind = 'compact_value' if grid else 'value'
        total = width(kind, value) + 4 + width('value_unit', unit)
        if total > (150 if grid else 154):
            raise ValueError(f'Numeric row does not fit: {name}, {value} {unit}')
        nx = x + (150 - total) // 2 if grid else x + 300 - total
        ny = y + (68 if grid else 48)
        text(kind, value, nx, ny - fonts[kind].height)
        text('value_unit', unit, nx + width(kind, value) + 4, ny - fonts['value_unit'].height - 4)
    mask = Image.new('L', (480, 480))
    ImageDraw.Draw(mask).ellipse((1, 1, 478, 478), fill=255)
    outside = Image.new('RGB', (480, 480), '#141820')
    outside.paste(image, mask=mask)
    return outside


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generated', type=Path, default=ROOT / '.esphome/build/airdot/src/main.cpp')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.generated.read_text()
    names = ['header', 'temperature', 'temperature_unit', 'secondary', 'status', 'action',
             'name', 'value', 'compact_name', 'compact_value', 'value_unit']
    fonts = {name: BitmapFont(source, 'ui_font_summary_' + name) for name in names}
    fonts['unit'] = BitmapFont(source, 'ui_font_summary_unit')
    sheet = Image.new('RGB', (1536, 602), '#141820')
    caption_font = ImageFont.truetype(str(ROOT / '.esphome/font/Roboto@400@False@v1.ttf'), 22)
    captions = ImageDraw.Draw(sheet)
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        (directory / 'export.cpp').write_text(EXPORT)
        binary = directory / 'export'
        subprocess.run(['g++', '-std=c++17', '-I', str(ROOT), str(directory / 'export.cpp'), '-o', str(binary)], check=True)
        samples = [('Alles grün', [2, 500, 90, 8, 1]),
                   ('Drei auffällige Werte', [35, 1200, 90, 30, 1]),
                   ('Fünf auffällige Werte', [35, 1200, 225, 30, 80])]
        for index, (caption, values) in enumerate(samples):
            x = 16 + index * 512
            sheet.paste(render(fonts, binary, values), (x, 58))
            captions.text((x + 240, 26), caption, font=caption_font, fill='white', anchor='mm')
    captions.text((768, 574), 'Layout-Vorschau · Beispielwerte · keine Aufnahme des Hausgeräts',
                  font=caption_font, fill='#a4acba', anchor='mm')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    print(args.output)


if __name__ == '__main__':
    main()
