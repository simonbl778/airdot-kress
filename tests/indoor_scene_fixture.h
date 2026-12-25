#pragma once
#include "includes/airdot/ui/indoor_view.h"
#include "includes/airdot/air_quality/classification.h"

inline AirDot::indoor::Readings fixture_readings(std::array<float, 7> values) {
  using namespace AirDot;
  const AirQualityMetric metrics[] = {AirQualityMetric::PM1, AirQualityMetric::PM25,
      AirQualityMetric::PM4, AirQualityMetric::PM10, AirQualityMetric::CO2,
      AirQualityMetric::VOC, AirQualityMetric::NOX};
  const char *names[] = {"PM1", "PM2.5", "PM4", "PM10", "CO₂", "VOC", "NOx"};
  indoor::Readings r;
  for (size_t i = 0; i < r.size(); ++i) {
    const float value = sanitized_air_quality_metric_value(metrics[i], values[i]);
    r[i] = {names[i], i < 4 ? "µg/m³" : i == 4 ? "ppm" : "Index", value,
      threshold_level(value, metric_status_thresholds(AirQualityProfile::GLOBAL_WHO_EEA_STRICT, metrics[i])), i < 4};
  }
  return r;
}

inline AirDot::indoor::Frame fixture_frame(const std::string &name) {
  using namespace AirDot::indoor;
  Dashboard model;
  constexpr uint64_t now = 8 * 60 * 60 * 1000ULL;
  std::array<float, 7> raw{1,2,3,8,500,90,1};
  if (name == "poor" || name == "poor-pv" || name == "light") raw[CO2] = 1200;
  if (name == "critical") raw[CO2] = 2700;
  if (name == "all") raw = {40,60,55,230,2800,410,360};
  if (name == "missing") raw[CO2] = NAN;
  const bool warmup = name == "warmup";
  for (int i = 0; i <= 60; ++i) {
    auto sample = raw;
    if (std::isfinite(raw[CO2])) sample[CO2] = std::max(350.f, raw[CO2] - 420 + i * 7);
    model.update(fixture_readings(sample), warmup, now - (60 - i) * 60000ULL);
  }
  model.update(fixture_readings(raw), warmup, now);
  const bool stale = name == "pv-stale";
  for (int i = 0; i <= 72; ++i)
    model.battery.receive(now - (72 - i) * 300000ULL - (stale ? 180001 : 0), 42 + i * (30.f / 72), true);
  Frame f;
  f.readings = model.readings; f.selected = model.selection;
  f.title = "Innen"; f.temperature = "23.1"; f.temperature_unit = "°C";
  f.humidity = "56 %"; f.datetime = "25.12.2026  22:24";
  f.dark = name != "light";
  f.pv_enabled = name == "pv" || name == "pv-stale" || name == "poor-pv" || name == "missing";
  if (model.selection.index >= 0) {
    const int metric = model.selection.index;
    const float span = metric == CO2 ? 100.f : f.readings[metric].particulate ? 5.f : 10.f;
    f.air_plot = scaled_plot(model.histories[metric].samples(now), span);
    f.status = model.selection.level >= 0 ?
        std::array<const char *,5>{"GUT","MÄSSIG","SCHLECHT","UNGESUND","KRITISCH"}[model.selection.level] : "--";
    f.action = model.selection.level >= 1 ? "Raum lüften" : "--";
  }
  if (f.pv_enabled && f.selected.all_good) {
    f.pv_percent = model.battery.percent(now);
    f.pv_plot = scaled_plot(model.battery.history.samples(now), 100.f, true);
  }
  return f;
}
