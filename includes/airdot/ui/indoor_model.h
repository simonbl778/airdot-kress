#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <limits>

namespace AirDot::indoor {

// Match the native focus indices. Each particle pair shares an arc; its label
// always names the member whose own classification is worse.
enum Metric : int { PM1, PM25, PM4, PM10, CO2, VOC, NOX, METRIC_COUNT };
constexpr size_t RING_COUNT = 5;
struct Reading {
  const char *name;
  const char *unit;
  float value;
  int level;
  bool particulate;
};
using Readings = std::array<Reading, METRIC_COUNT>;
struct Rect { int x, y, width, height; };
struct Selection {
  int index{-1};
  int level{-1};
  bool all_good{false};
  bool warmup{false};
};

inline Selection select_worst(const Readings &readings, bool warmup, int previous = -1) {
  if (warmup) return {-1, -1, false, true};
  int worst = -1, highest = 0, missing = -1;
  for (int i = 0; i < METRIC_COUNT; ++i) {
    if (readings[i].level < 0 || !std::isfinite(readings[i].value)) {
      if (missing < 0) missing = i;
    } else if (readings[i].level > highest) {
      highest = readings[i].level;
      worst = i;
    }
  }
  // Equal severities keep the current focus instead of rotating/flapping.
  if (worst >= 0) {
    if (previous >= 0 && previous < METRIC_COUNT && readings[previous].level == highest &&
        std::isfinite(readings[previous].value)) worst = previous;
    return {worst, highest, false, false};
  }
  if (missing >= 0) return {missing, -1, false, false};
  return {-1, 0, true, false};
}

inline int ring_metric(const Readings &r, size_t arc, int selected = -1) {
  constexpr int primary[] = {PM25, CO2, VOC, NOX, PM10};
  const int p = primary[arc];
  const int alternate = arc == 0 ? PM1 : arc == 4 ? PM4 : p;
  const int a_level = std::isfinite(r[alternate].value) ? r[alternate].level : -1;
  const int p_level = std::isfinite(r[p].value) ? r[p].level : -1;
  if (a_level >= 1 || p_level >= 1) {
    if (a_level == p_level && selected == alternate) return alternate;
    return a_level > p_level ? alternate : p;
  }
  // Missing data must not turn a shared particle segment falsely green.
  if (p_level < 0) return p;
  if (a_level < 0) return alternate;
  return p;
}

struct ArcLayout { int middle; Rect label; };
// Circular composition inspired by aguilaair's AirDot PR #34. All five status
// segments remain visible; this does not import the PR's driver or calm mode.
inline constexpr std::array<ArcLayout, RING_COUNT> RING_LAYOUT{{
  {126, {92, 372, 86, 30}}, {198, {28, 170, 86, 30}},
  {270, {197, 45, 86, 30}}, {342, {366, 170, 86, 30}},
  {54, {302, 372, 86, 30}}
}};
constexpr int ARC_RADIUS = 230, ARC_HALF_SPAN = 30;
constexpr Rect AIR_CHART{114, 294, 252, 56};
constexpr Rect PV_CHART{150, 327, 180, 34};
constexpr Rect BATTERY_BODY{157, 280, 62, 33};

inline uint32_t status_rgb(int level) {
  constexpr uint32_t colors[] = {0x20E840, 0xFFD400, 0xFF8C00, 0xFF2B2B, 0xFF006E};
  return level < 0 ? 0x777777 : colors[std::min(level, 4)];
}
inline bool same_number(float a, float b) { return a == b || (std::isnan(a) && std::isnan(b)); }
inline void format_value(const Reading &r, char *out, size_t length) {
  if (!std::isfinite(r.value) || r.level < 0) std::snprintf(out, length, "--");
  else std::snprintf(out, length, r.particulate && r.value < 99.95f ? "%.1f" : "%.0f",
                     static_cast<double>(r.value));
}

// Absolute monotonic bucket IDs preserve real time and missing-data gaps.
// No fabricated points, flash writes, growable lists or wall-clock/DST jumps.
template<size_t Slots, uint64_t BucketMs> class History {
 public:
  using Samples = std::array<float, Slots>;
  void record(uint64_t now, float value) {
    const uint64_t id = now / BucketMs;
    buckets_[id % Slots] = {id, std::isfinite(value) ? value : NAN};
  }
  Samples samples(uint64_t now) const {
    Samples out;
    out.fill(NAN);
    const uint64_t current = now / BucketMs;
    for (size_t i = 0; i < Slots; ++i) {
      const uint64_t age = Slots - 1 - i;
      if (current < age) continue;
      const uint64_t id = current - age;
      const auto &bucket = buckets_[id % Slots];
      if (bucket.id == id) out[i] = bucket.value;
    }
    return out;
  }
 private:
  struct Bucket { uint64_t id{std::numeric_limits<uint64_t>::max()}; float value{NAN}; };
  std::array<Bucket, Slots> buckets_{};
};
using AirHistory = History<61, 60000>;
using BatteryHistory = History<73, 300000>;

class Battery {
 public:
  static constexpr uint64_t MAX_AGE_MS = 180000;
  void receive(uint64_t now, float percent, bool available) {
    valid_ = available && std::isfinite(percent) && percent >= 0 && percent <= 100;
    seen_ = now;
    value_ = valid_ ? percent : NAN;
    history.record(now, value_);
  }
  float percent(uint64_t now) const {
    return valid_ && now >= seen_ && now - seen_ <= MAX_AGE_MS ? value_ : NAN;
  }
  BatteryHistory history;
 private:
  uint64_t seen_{0};
  float value_{NAN};
  bool valid_{false};
};

class Dashboard {
 public:
  void update(const Readings &next, bool warmup, uint64_t now) {
    readings = next;
    selection = select_worst(readings, warmup, selection.index);
    for (int i = 0; i < METRIC_COUNT; ++i)
      histories[i].record(now, warmup || readings[i].level < 0 ? NAN : readings[i].value);
  }
  Readings readings{};
  Selection selection;
  std::array<AirHistory, METRIC_COUNT> histories;
  Battery battery;
};
inline Dashboard &dashboard() { static Dashboard model; return model; }

template<size_t N> inline std::array<float, N> scaled_plot(const std::array<float, N> &samples,
                                                         float minimum_span, bool percent = false) {
  auto out = samples;
  float low = INFINITY, high = -INFINITY;
  for (float v : samples) if (std::isfinite(v)) { low = std::min(low, v); high = std::max(high, v); }
  if (!std::isfinite(low)) return out;
  if (percent) { low = 0; high = 100; }
  else {
    const float span = std::max(high - low, minimum_span);
    const float center = (low + high) / 2;
    low = center - span * .6f; high = center + span * .6f;
  }
  for (auto &v : out) if (std::isfinite(v)) v = std::clamp((v - low) / (high - low), 0.f, 1.f);
  return out;
}

}  // namespace AirDot::indoor
