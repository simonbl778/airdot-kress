#pragma once

#include <lvgl.h>
#include "indoor_model.h"
#include "display_runtime.h"

namespace AirDot::indoor {

struct Fonts {
  const lv_font_t *name;
  const lv_font_t *value;
  const lv_font_t *compact_name;
  const lv_font_t *compact_value;
  const lv_font_t *unit;
};

struct Widgets {
  lv_obj_t *item{};
  lv_obj_t *dot{};
  lv_obj_t *name{};
  lv_obj_t *numbers{};
  lv_obj_t *value{};
  lv_obj_t *unit{};
};

inline std::array<Widgets, METRIC_COUNT> &attention_widgets() {
  static std::array<Widgets, METRIC_COUNT> widgets{};
  return widgets;
}

inline lv_obj_t *transparent_box(lv_obj_t *parent) {
  auto *box = lv_obj_create(parent);
  lv_obj_remove_style_all(box);
  lv_obj_clear_flag(box, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_set_style_bg_opa(box, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_style_border_width(box, 0, LV_PART_MAIN);
  lv_obj_set_style_pad_all(box, 0, LV_PART_MAIN);
  return box;
}

inline lv_obj_t *plain_label(lv_obj_t *parent) {
  auto *label = lv_label_create(parent);
  lv_obj_remove_style_all(label);
  lv_obj_set_size(label, LV_SIZE_CONTENT, LV_SIZE_CONTENT);
  lv_label_set_long_mode(label, LV_LABEL_LONG_CLIP);
  return label;
}

inline void set_attention_foreground(lv_color_t foreground) {
  for (auto &row : attention_widgets()) {
    if (row.item == nullptr)
      continue;
    for (auto *label : {row.name, row.value, row.unit})
      lv_obj_set_style_text_color(label, foreground, LV_PART_MAIN);
  }
}

inline void refresh_attention(lv_obj_t *root, const Attention &attention, const Fonts &fonts) {
  if (root == nullptr)
    return;
  if (attention.count == 0) {
    lv_obj_add_flag(root, LV_OBJ_FLAG_HIDDEN);
    return;
  }

  auto &widgets = attention_widgets();
  if (widgets[0].item == nullptr) {
    // One fixed set of widgets, reused once a second; no growing object list.
    for (auto &row : widgets) {
      row.item = transparent_box(root);
      row.dot = transparent_box(row.item);
      lv_obj_set_size(row.dot, 26, 26);
      lv_obj_set_style_radius(row.dot, LV_RADIUS_CIRCLE, LV_PART_MAIN);
      lv_obj_set_style_bg_opa(row.dot, LV_OPA_COVER, LV_PART_MAIN);
      row.name = plain_label(row.item);
      row.numbers = transparent_box(row.item);
      lv_obj_set_layout(row.numbers, LV_LAYOUT_FLEX);
      lv_obj_set_flex_flow(row.numbers, LV_FLEX_FLOW_ROW);
      lv_obj_set_style_pad_column(row.numbers, 4, LV_PART_MAIN);
      row.value = plain_label(row.numbers);
      row.unit = plain_label(row.numbers);
      lv_obj_set_style_pad_bottom(row.unit, 4, LV_PART_MAIN);
    }
  }

  const auto bounds = attention_bounds(attention.count);
  const bool grid = compact(attention.count);
  lv_obj_set_align(root, LV_ALIGN_TOP_LEFT);
  lv_obj_set_pos(root, bounds.x, bounds.y);
  lv_obj_set_size(root, bounds.width, bounds.height);
  lv_obj_clear_flag(root, LV_OBJ_FLAG_HIDDEN);
  set_attention_foreground(AirDot::display_text_color());

  for (size_t index = 0; index < METRIC_COUNT; ++index) {
    auto &row = widgets[index];
    if (index >= attention.count) {
      lv_obj_add_flag(row.item, LV_OBJ_FLAG_HIDDEN);
      continue;
    }
    const auto rect = slot(index, attention.count);
    const auto &reading = attention.readings[index];
    lv_obj_clear_flag(row.item, LV_OBJ_FLAG_HIDDEN);
    lv_obj_set_pos(row.item, rect.x, rect.y);
    lv_obj_set_size(row.item, rect.width, rect.height);
    lv_obj_set_pos(row.dot, grid ? 4 : 0, grid ? 3 : 11);
    lv_obj_set_style_bg_color(row.dot,
        reading.level < 0 ? lv_color_hex(0x888888) : AirDot::air_quality_status_color(reading.level), LV_PART_MAIN);

    lv_obj_set_pos(row.name, grid ? 38 : 40, grid ? 0 : 4);
    lv_obj_set_width(row.name, grid ? 112 : 102);
    lv_obj_set_style_text_font(row.name, grid ? fonts.compact_name : fonts.name, LV_PART_MAIN);
    lv_label_set_text(row.name, reading.name);
    lv_obj_set_pos(row.numbers, grid ? 0 : 146, grid ? 31 : 0);
    lv_obj_set_size(row.numbers, grid ? 150 : 154, grid ? 37 : 48);
    lv_obj_set_flex_align(row.numbers, grid ? LV_FLEX_ALIGN_CENTER : LV_FLEX_ALIGN_END,
                          LV_FLEX_ALIGN_END, LV_FLEX_ALIGN_CENTER);
    lv_obj_set_style_text_font(row.value, grid ? fonts.compact_value : fonts.value, LV_PART_MAIN);
    lv_obj_set_style_text_font(row.unit, fonts.unit, LV_PART_MAIN);
    char value[24];
    format_value(reading, value, sizeof(value));
    lv_label_set_text(row.value, value);
    lv_label_set_text(row.unit, reading.unit);
  }
}

}  // namespace AirDot::indoor
