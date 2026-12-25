#pragma once

#include <array>
#include <cmath>
#include <cstdio>
#include <cstddef>

namespace AirDot::indoor {

constexpr size_t METRIC_COUNT = 5;

struct Reading {
  const char *name;
  const char *unit;
  float value;
  int level;
  bool particulate;
};

struct Attention {
  std::array<Reading, METRIC_COUNT> readings{};
  size_t count{0};
};

struct Rect { int x, y, width, height; };

inline Attention select_attention(const std::array<Reading, METRIC_COUNT> &readings, bool warmup) {
  Attention selected;
  if (warmup)
    return selected;
  for (const auto &reading : readings) {
    // Hide only GOOD. Missing data stays visible with a neutral dot and "--".
    if (reading.level == 0)
      continue;
    size_t position = selected.count++;
    while (position > 0 && selected.readings[position - 1].level < reading.level) {
      selected.readings[position] = selected.readings[position - 1];
      --position;
    }
    selected.readings[position] = reading;
  }
  return selected;
}

inline bool compact(size_t count) { return count > 3; }
inline Rect attention_bounds(size_t count) {
  return compact(count) ? Rect{81, 260, 318, 204} : Rect{90, 272, 300, 148};
}

inline Rect slot(size_t index, size_t count) {
  if (!compact(count))
    return {0, static_cast<int>(index) * 50, 300, 48};
  const bool last_alone = count % 2 == 1 && index + 1 == count;
  return {last_alone ? 84 : static_cast<int>(index % 2) * 168,
          static_cast<int>(index / 2) * 68, 150, 68};
}

inline void format_value(const Reading &reading, char *out, size_t length) {
  if (!std::isfinite(reading.value) || reading.level < 0) {
    std::snprintf(out, length, "--");
  } else {
    // Keep useful PM precision near the thresholds without overflowing a card.
    std::snprintf(out, length, reading.particulate && reading.value < 99.95f ? "%.1f" : "%.0f",
                  static_cast<double>(reading.value));
  }
}

}  // namespace AirDot::indoor
