#pragma once

#include <atomic>
#include <cstdint>

namespace AirDot::updates {

// HTTP requests only change atomics. Display/LVGL work stays on the main loop.
enum class Phase : uint8_t { IDLE, ARMED, WRITING };

class Runtime {
 public:
  bool arm(uint32_t now) {
    if (busy())
      return false;
    armed_at_.store(now);
    Phase expected = Phase::IDLE;
    if (!phase_.compare_exchange_strong(expected, Phase::ARMED))
      return false;
    return true;
  }
  void begin() { phase_.store(Phase::WRITING); }
  bool busy() const { return phase_.load() != Phase::IDLE; }
  bool cancel_arm() {
    Phase expected = Phase::ARMED;
    return phase_.compare_exchange_strong(expected, Phase::IDLE);
  }
  void expire_arm(uint32_t now) {
    if (static_cast<uint32_t>(now - armed_at_.load()) >= 10000UL)
      cancel_arm();
  }
  void failed() { phase_.store(Phase::IDLE); }
  bool needs_prepare() const { return busy() && !prepared_; }
  bool prepare_display(bool powered) {
    if (prepared_)
      return false;
    was_powered_ = powered;
    prepared_ = true;
    return true;
  }
  bool needs_restore() const { return !busy() && prepared_; }
  bool restore_display(bool &powered) {
    if (!needs_restore())
      return false;
    powered = was_powered_;
    prepared_ = false;
    return true;
  }

 private:
  std::atomic<Phase> phase_{Phase::IDLE};
  std::atomic<uint32_t> armed_at_{0};
  bool prepared_{false};
  bool was_powered_{false};
};

inline Runtime &runtime() {
  static Runtime value;
  return value;
}
inline bool busy() { return runtime().busy(); }

}  // namespace AirDot::updates
