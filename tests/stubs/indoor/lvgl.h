#pragma once
// Host draw recorder. No display, networking, sensors or hardware outputs.
#include <cassert>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>
#include <utility>

using lv_color_t = uint32_t;
using lv_value_precise_t = float;
using lv_opa_t = uint8_t;
enum lv_text_align_t { LV_TEXT_ALIGN_LEFT, LV_TEXT_ALIGN_CENTER };
constexpr int LV_OPA_COVER = 255, LV_OPA_TRANSP = 0, LV_EVENT_DRAW_MAIN = 1;
constexpr int LV_COORD_MAX = 32767, LV_TEXT_FLAG_NONE = 0;
struct lv_point_t { int x{}, y{}; };
struct lv_point_precise_t { float x{}, y{}; };
struct lv_area_t { int x1{}, y1{}, x2{}, y2{}; };
struct lv_font_t {
  const char *name;
  int height;
  std::vector<std::pair<uint32_t, int>> advances{};
};
inline lv_color_t lv_color_hex(uint32_t color) { return color; }
inline int lv_font_get_line_height(const lv_font_t *font) { return font->height; }
inline void lv_text_get_size(lv_point_t *out, const char *text, const lv_font_t *font, int, int, int, int) {
  out->x = 0; out->y = font->height;
  const auto *p = reinterpret_cast<const unsigned char *>(text);
  while (*p) {
    uint32_t code = *p++;
    if (code >= 0xC0) {
      int count = code >= 0xF0 ? 3 : code >= 0xE0 ? 2 : 1;
      code &= (1U << (6 - count)) - 1;
      for (int i = 0; i < count; ++i) code = (code << 6) | (*p++ & 63);
    }
    int advance = 12;
    for (auto entry : font->advances) if (entry.first == code) { advance = entry.second; break; }
    out->x += advance;
  }
}
struct Draw {
  std::string kind, text;
  lv_area_t area{};
  lv_point_precise_t p1{}, p2{};
  uint32_t color{};
  int radius{}, width{}, start{}, end{};
  bool outline{};
  const lv_font_t *font{};
  lv_text_align_t align{LV_TEXT_ALIGN_LEFT};
};
struct lv_layer_t { std::vector<Draw> draws; };
struct lv_event_t;
struct lv_obj_t {
  lv_area_t area{0, 0, 479, 479};
  void (*callback)(lv_event_t *){nullptr};
  void *user{};
  int registrations{}, invalidations{};
};
struct lv_event_t { lv_obj_t *object; lv_layer_t *layer; };
inline void *lv_event_get_user_data(lv_event_t *event) { return event->object->user; }
inline lv_layer_t *lv_event_get_layer(lv_event_t *event) { return event->layer; }
inline void lv_obj_get_coords(lv_obj_t *object, lv_area_t *area) { *area = object->area; }
inline void lv_obj_add_event_cb(lv_obj_t *object, void (*callback)(lv_event_t *), int, void *user) {
  object->callback = callback; object->user = user; ++object->registrations;
}
inline void lv_obj_invalidate(lv_obj_t *object) { ++object->invalidations; }
struct lv_draw_label_dsc_t {
  const lv_font_t *font{};
  const char *text{};
  int text_local{}, opa{};
  uint32_t color{};
  lv_text_align_t align{LV_TEXT_ALIGN_LEFT};
};
struct lv_draw_rect_dsc_t { int radius{}, bg_opa{}, border_width{}; uint32_t bg_color{}, border_color{}; };
struct lv_draw_arc_dsc_t { lv_point_t center{}; int radius{}, width{}, rounded{}, start_angle{}, end_angle{}, opa{}; uint32_t color{}; };
struct lv_draw_line_dsc_t { lv_point_precise_t p1{}, p2{}; int width{}, opa{}, round_start{}, round_end{}; uint32_t color{}; };
inline void lv_draw_label_dsc_init(lv_draw_label_dsc_t *d) { *d = {}; }
inline void lv_draw_rect_dsc_init(lv_draw_rect_dsc_t *d) { *d = {}; }
inline void lv_draw_arc_dsc_init(lv_draw_arc_dsc_t *d) { *d = {}; }
inline void lv_draw_line_dsc_init(lv_draw_line_dsc_t *d) { *d = {}; }
inline void lv_draw_label(lv_layer_t *layer, const lv_draw_label_dsc_t *d, const lv_area_t *area) {
  assert(d->text_local == 1 && d->font);
  Draw draw; draw.kind = "text"; draw.text = d->text; draw.font = d->font;
  draw.area = *area; draw.color = d->color; draw.align = d->align;
  layer->draws.push_back(draw);
}
inline void lv_draw_rect(lv_layer_t *layer, const lv_draw_rect_dsc_t *d, const lv_area_t *area) {
  Draw draw; draw.kind = "rect"; draw.area = *area; draw.radius = d->radius;
  draw.outline = d->border_width > 0; draw.width = d->border_width;
  draw.color = draw.outline ? d->border_color : d->bg_color;
  layer->draws.push_back(draw);
}
inline void lv_draw_arc(lv_layer_t *layer, const lv_draw_arc_dsc_t *d) {
  Draw draw; draw.kind = "arc"; draw.p1 = {float(d->center.x), float(d->center.y)};
  draw.radius = d->radius; draw.width = d->width; draw.start = d->start_angle; draw.end = d->end_angle; draw.color = d->color;
  layer->draws.push_back(draw);
}
inline void lv_draw_line(lv_layer_t *layer, const lv_draw_line_dsc_t *d) {
  assert(std::isfinite(d->p1.x) && std::isfinite(d->p1.y) && std::isfinite(d->p2.x) && std::isfinite(d->p2.y));
  Draw draw; draw.kind = "line"; draw.p1 = d->p1; draw.p2 = d->p2; draw.width = d->width; draw.color = d->color;
  layer->draws.push_back(draw);
}
