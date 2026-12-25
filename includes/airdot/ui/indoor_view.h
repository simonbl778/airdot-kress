#pragma once

#include <lvgl.h>
#include <cstring>
#include <string>
#include "indoor_model.h"

namespace AirDot::indoor {

struct Fonts {
  const lv_font_t *large, *temperature_unit, *secondary, *metric, *ring, *status, *small;
};
struct Frame {
  Readings readings{};
  Selection selected;
  AirHistory::Samples air_plot;
  BatteryHistory::Samples pv_plot;
  std::string title, temperature, temperature_unit, humidity, datetime, status, action;
  bool dark{true}, offline{false}, pv_enabled{false};
  float pv_percent{NAN};
  Frame() { air_plot.fill(NAN); pv_plot.fill(NAN); }
  bool operator==(const Frame &other) const {
    if (selected.index != other.selected.index || selected.level != other.selected.level ||
        selected.warmup != other.selected.warmup || selected.all_good != other.selected.all_good ||
        dark != other.dark || offline != other.offline || pv_enabled != other.pv_enabled ||
        !same_number(pv_percent, other.pv_percent) || title != other.title || temperature != other.temperature ||
        temperature_unit != other.temperature_unit || humidity != other.humidity || datetime != other.datetime ||
        status != other.status || action != other.action) return false;
    for (int i = 0; i < METRIC_COUNT; ++i)
      if (readings[i].level != other.readings[i].level || !same_number(readings[i].value, other.readings[i].value)) return false;
    for (size_t i = 0; i < air_plot.size(); ++i) if (!same_number(air_plot[i], other.air_plot[i])) return false;
    for (size_t i = 0; i < pv_plot.size(); ++i) if (!same_number(pv_plot[i], other.pv_plot[i])) return false;
    return true;
  }
};

class Scene {
 public:
  void update(lv_obj_t *root, const Frame &frame, Fonts fonts) {
    if (root == nullptr) return;
    if (root_ == nullptr) {
      root_ = root;
      lv_obj_add_event_cb(root_, draw_event_, LV_EVENT_DRAW_MAIN, this);
    }
    fonts_ = fonts;
    if (ready_ && frame_ == frame) return;
    frame_ = frame;
    ready_ = true;
    lv_obj_invalidate(root_);
  }
  void invalidate() { if (root_) lv_obj_invalidate(root_); }

 private:
  lv_obj_t *root_{nullptr};
  Frame frame_;
  Fonts fonts_{};
  bool ready_{false};

  static void draw_event_(lv_event_t *event) {
    auto *self = static_cast<Scene *>(lv_event_get_user_data(event));
    if (self == nullptr || !self->ready_) return;
    auto *layer = lv_event_get_layer(event);
    if (layer == nullptr) return;
    lv_area_t area;
    lv_obj_get_coords(self->root_, &area);
    self->draw_(layer, area);
  }
  static void text_(lv_layer_t *layer, const lv_area_t &origin, Rect rect, const lv_font_t *font,
                    const std::string &text, uint32_t color, lv_text_align_t align = LV_TEXT_ALIGN_CENTER) {
    if (text.empty()) return;
    lv_draw_label_dsc_t dsc;
    lv_draw_label_dsc_init(&dsc);
    dsc.font = font; dsc.text = text.c_str(); dsc.text_local = 1;
    dsc.color = lv_color_hex(color); dsc.opa = LV_OPA_COVER; dsc.align = align;
    lv_area_t box{origin.x1 + rect.x, origin.y1 + rect.y,
                  origin.x1 + rect.x + rect.width - 1, origin.y1 + rect.y + rect.height - 1};
    lv_draw_label(layer, &dsc, &box);
  }
  static int width_(const lv_font_t *font, const std::string &text) {
    lv_point_t size;
    lv_text_get_size(&size, text.c_str(), font, 0, 0, LV_COORD_MAX, LV_TEXT_FLAG_NONE);
    return size.x;
  }
  static void value_(lv_layer_t *layer, const lv_area_t &origin, const std::string &value,
                     const std::string &unit, int y, const lv_font_t *large, const lv_font_t *small, uint32_t color) {
    const int value_width = width_(large, value), unit_width = width_(small, unit);
    const int x = (480 - value_width - 8 - unit_width) / 2;
    const int height = lv_font_get_line_height(large);
    text_(layer, origin, {x, y, value_width + 1, height}, large, value, color);
    text_(layer, origin, {x + value_width + 8, y + height - lv_font_get_line_height(small) - 8,
                         unit_width + 1, lv_font_get_line_height(small)}, small, unit, color);
  }
  static void rect_(lv_layer_t *layer, const lv_area_t &origin, Rect rect, uint32_t color, bool outline = false) {
    lv_draw_rect_dsc_t dsc;
    lv_draw_rect_dsc_init(&dsc);
    dsc.radius = 3;
    dsc.bg_color = lv_color_hex(color); dsc.bg_opa = outline ? LV_OPA_TRANSP : LV_OPA_COVER;
    dsc.border_color = lv_color_hex(color); dsc.border_width = outline ? 3 : 0;
    lv_area_t box{origin.x1 + rect.x, origin.y1 + rect.y,
                  origin.x1 + rect.x + rect.width - 1, origin.y1 + rect.y + rect.height - 1};
    lv_draw_rect(layer, &dsc, &box);
  }
  template<size_t N> static void plot_(lv_layer_t *layer, const lv_area_t &origin, Rect rect,
                                     const std::array<float, N> &values, uint32_t color, uint32_t grid) {
    lv_draw_line_dsc_t line;
    lv_draw_line_dsc_init(&line);
    line.color = lv_color_hex(grid); line.width = 1; line.opa = LV_OPA_COVER;
    for (int y : {rect.y, rect.y + rect.height - 1}) {
      line.p1 = {static_cast<lv_value_precise_t>(origin.x1 + rect.x), static_cast<lv_value_precise_t>(origin.y1 + y)};
      line.p2 = {static_cast<lv_value_precise_t>(origin.x1 + rect.x + rect.width - 1), static_cast<lv_value_precise_t>(origin.y1 + y)};
      lv_draw_line(layer, &line);
    }
    line.color = lv_color_hex(color); line.width = 3; line.round_start = line.round_end = 1;
    bool previous = false;
    for (size_t i = 0; i < N; ++i) {
      if (!std::isfinite(values[i])) { previous = false; continue; }
      const lv_point_precise_t point{
        static_cast<lv_value_precise_t>(origin.x1 + rect.x + i * (rect.width - 1.f) / (N - 1)),
        static_cast<lv_value_precise_t>(origin.y1 + rect.y + (1 - values[i]) * (rect.height - 1))};
      line.p2 = point;
      if (!previous) line.p1 = point;
      lv_draw_line(layer, &line);
      line.p1 = point; previous = true;
    }
  }
  void draw_(lv_layer_t *layer, const lv_area_t &origin) const {
    const uint32_t fg = frame_.dark ? 0xFFFFFF : 0x111111;
    const uint32_t secondary = frame_.dark ? 0xBAC4D2 : 0x475569;
    const uint32_t grid = frame_.dark ? 0x28313F : 0xD6DBE3;
    for (size_t arc = 0; arc < RING_COUNT; ++arc) {
      const int metric = ring_metric(frame_.readings, arc, frame_.selected.index);
      const auto &reading = frame_.readings[metric];
      const bool focused = metric == frame_.selected.index && frame_.selected.level >= 1;
      const uint32_t rgb = status_rgb(frame_.selected.warmup || !std::isfinite(reading.value) ? -1 : reading.level);
      lv_draw_arc_dsc_t dsc;
      lv_draw_arc_dsc_init(&dsc);
      dsc.center = {origin.x1 + 240, origin.y1 + 240}; dsc.radius = ARC_RADIUS;
      dsc.width = focused ? 20 : 13; dsc.rounded = 1;
      dsc.start_angle = (RING_LAYOUT[arc].middle - ARC_HALF_SPAN + 360) % 360;
      dsc.end_angle = (RING_LAYOUT[arc].middle + ARC_HALF_SPAN) % 360;
      dsc.color = lv_color_hex(rgb); dsc.opa = LV_OPA_COVER;
      lv_draw_arc(layer, &dsc);
      text_(layer, origin, RING_LAYOUT[arc].label, fonts_.ring, reading.name ? reading.name : "--",
            focused ? rgb : secondary);
    }
    const bool comfort = frame_.selected.all_good || frame_.selected.warmup;
    const bool battery = frame_.pv_enabled && frame_.selected.all_good;
    const int title_y = battery ? 82 : 106;
    if (comfort) {
      text_(layer, origin, {110, title_y, 260, 38}, fonts_.metric, frame_.title, secondary);
      if (frame_.offline) rect_(layer, origin, {128, title_y + 15, 7, 7}, 0xFF2B2B);
      value_(layer, origin, frame_.temperature, frame_.temperature_unit, battery ? 117 : 176,
             fonts_.large, fonts_.temperature_unit, fg);
      text_(layer, origin, {120, battery ? 212 : 270, 240, 40}, fonts_.secondary, frame_.humidity, fg);
      text_(layer, origin, {100, battery ? 250 : 320, 280, 28}, fonts_.small, frame_.datetime, secondary);
      if (frame_.selected.warmup)
        text_(layer, origin, {120, 352, 240, 28}, fonts_.small, "--", secondary);
      if (battery) {
        const bool available = std::isfinite(frame_.pv_percent);
        const uint32_t color = available ? 0x20B7F4 : 0x777777;
        rect_(layer, origin, BATTERY_BODY, color, true);
        rect_(layer, origin, {219, 290, 5, 13}, color);
        const int fill = available ? static_cast<int>(std::round(frame_.pv_percent * .52f)) : 0;
        if (fill > 0) rect_(layer, origin, {162, 285, fill, 23}, color);
        char percent[16];
        if (available) std::snprintf(percent, sizeof(percent), "%.0f %%", static_cast<double>(frame_.pv_percent));
        else std::snprintf(percent, sizeof(percent), "-- %%");
        text_(layer, origin, {238, 278, 100, 40}, fonts_.secondary, percent, fg, LV_TEXT_ALIGN_LEFT);
        plot_(layer, origin, PV_CHART, frame_.pv_plot, color, grid);
        text_(layer, origin, {190, 362, 100, 24}, fonts_.small, "PV / 6 h", secondary);
      }
    } else {
      if (frame_.selected.index < 0 || frame_.selected.index >= METRIC_COUNT) return;
      const auto &reading = frame_.readings[frame_.selected.index];
      const uint32_t color = status_rgb(frame_.selected.level);
      char value[24]; format_value(reading, value, sizeof(value));
      text_(layer, origin, {110, 102, 260, 40}, fonts_.metric, reading.name ? reading.name : "--", color);
      value_(layer, origin, value, reading.unit ? reading.unit : "", 136, fonts_.large, fonts_.small, fg);
      text_(layer, origin, {100, 234, 280, 31}, fonts_.status, frame_.status, color);
      text_(layer, origin, {80, 266, 320, 25}, fonts_.small, frame_.action, secondary);
      plot_(layer, origin, AIR_CHART, frame_.air_plot, color, grid);
      text_(layer, origin, {120, 352, 240, 25}, fonts_.small, "60 min", secondary);
    }
  }
};
inline Scene &scene() { static Scene renderer; return renderer; }

}  // namespace AirDot::indoor
