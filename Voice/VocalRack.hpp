#pragma once
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>

// No heap, locks or system calls inside tick(). Settings are published from the
// UI.
struct VocalRack {
  struct Controls {
    std::atomic<int> mask{4095};
    std::atomic<float> amount{0}, speed{35}, shift{0}, human{0}, gate{0},
        squeeze{0}, air{0}, deess{0}, space{0}, blend{1}, level{0};
  } controls;
  static_assert(std::atomic<float>::is_always_lock_free);
  float rate, history[65536]{}, decimated[1024]{}, delay[65536]{};
  uint32_t head = 0, samples = 0;
  int stride, hop, countdown = 1, grain, nextGrain, latency;
  float low = 0, previous = 0, hp = 0, ratio = 1, desired = 1,
        env = 0, high = 0, breath = 0, strength = 0, wet = 0, lastNote = -1,
        smoothGate = 1, power = 0, makeup = 1, ceiling = 0;
  std::atomic<float> detected{0}, target{0};
  explicit VocalRack(float hz) : rate(hz) {
    stride = std::max(1, int(std::round(rate / 12000)));
    hop = int(rate * .005f);
    fadeSamples = int(rate * .008f);
    latency = int(rate * .016f);
    nextGrain = grain = int(rate * .012f);
  }
  float recent(int offset) const {
    return decimated[(samples - 1 - offset) & 1023];
  }
  // Mean-normalized difference on a low-passed, decimated vocal. Prefer the
  // earliest periodic valley; refine between bins for continuous pitch.
  void detect() {
    float fs = rate / stride;
    int lo = std::max(2, int(fs / 1050)), hi = int(fs / 68),
        window = int(fs * .016f);
    float sum = 0, values[320]{};
    int candidate = 0;
    if (samples > uint32_t(hi + window) && env > .003f) {
      for (int lag = 1; lag <= hi + 1; lag++) {
        float diff = 0;
        for (int k = 0; k < window; k++) {
          float d = recent(k) - recent(k + lag);
          diff += d * d;
        }
        sum += diff;
        values[lag] = sum > 1e-9f ? diff * lag / sum : 1;
        if (lag > lo && values[lag - 1] < .18f &&
            values[lag] >= values[lag - 1]) {
          candidate = lag - 1;
          break;
        }
      }
    }
    if (!candidate) {
      desired = 1;
      strength = 0;
      engaged = false;
      lastNote = -1;
      detected = 0;
      target = 0;
      return;
    }
    int k = candidate;
    float a = values[k - 1], b = values[k], c = values[k + 1];
    float f =
        fs / (k + std::clamp(.5f * (a - c) / std::max(1e-7f, a + c - 2 * b),
                             -.5f, .5f));
    float note = 69 + 12 * std::log2(f / 440);
    float dest = note, best = 100;
    int mask = controls.mask;
    for (int j = int(note) - 12; j <= int(note) + 12; j++) {
      if (!(mask & (1 << (j % 12))))
        continue;
      float cost = std::abs(note - j) - (j == lastNote ? .13f : 0.f);
      if (cost < best) {
        best = cost;
        dest = j;
      }
    }
    detected = note;
    target = dest + controls.shift;
    lastNote = dest;
    float error = dest - note;
    float correction = error * controls.amount *
                       (1 - controls.human * std::exp(-error * error * 5));
    desired = std::exp2((correction + controls.shift) / 12);
    // Corrections too small to hear pass the voice through untouched.
    float cents = std::abs(correction + controls.shift) * 100;
    engaged = cents > (engaged ? 3.f : 8.f);
    strength = engaged ? 1.f : 0.f;
    nextGrain = std::clamp(int(std::round(rate / f)) *
                               std::max(1, int(std::round(.012f * f))),
                           12, latency - 2);
  }
  float tap(float age) const {
    int d = int(age);
    float fract = age - d;
    float y = history[(head - d) & 65535];
    return y + (history[(head - d - 1) & 65535] - y) * fract;
  }
  // One read head drifts away from the nominal delay as it repitches. When it
  // is half a grain out it jumps back by a whole grain (a multiple of the pitch
  // period) through a short fade, so two copies overlap only during a splice.
  int fadeSamples = 1, fading = 0, fadeLength = 1;
  float offset = 0, leaving = 0;
  bool engaged = false;
  float at(float shift) const { return tap(std::max(0.f, latency + shift)); }
  float readHead() {
    float drift = 1 - ratio;
    offset += drift;
    leaving += drift;
    if (!fading) {
      grain = nextGrain;
      if (std::abs(offset) > grain * .5f) {
        leaving = offset;
        offset += offset > 0 ? -grain : grain;
        // A large shift needs the next jump sooner than one full fade.
        fadeLength = std::clamp(
            int(grain * .6f / std::max(.001f, std::abs(drift))), 8, fadeSamples);
        fading = fadeLength;
      }
    }
    if (!fading)
      return at(offset);
    float w = float(fading--) / fadeLength;
    w = w * w * (3 - 2 * w);
    return at(offset) * (1 - w) + at(leaving) * w;
  }
  // Loudness: levels a quiet take (3:1 above -32 dB), adds up to 20 dB and holds
  // peaks under -1 dB. The boost fades out below -50 dB so room noise stays low.
  float loudness(float x) {
    float amount = controls.level;
    power += (x * x - power) * ((x * x > power ? 125.f : 9.f) / rate);
    if ((head & 15) == 0) {
      float db = 10 * std::log10(power + 1e-9f);
      float boost = 20 - std::max(0.f, db + 32) * .667f;
      boost *= std::clamp((db + 58) / 8, 0.f, 1.f);
      makeup = std::pow(10.f, boost * amount / 20);
    }
    x *= 1 + (makeup - 1) * (amount > 0);
    if (amount == 0)
      return x;
    ceiling = std::max(std::abs(x), ceiling * (1 - 14.f / rate));
    return ceiling > .89f ? x * .89f / ceiling : x;
  }
  float tick(float input) {
    if (!std::isfinite(input))
      input = 0;
    input = std::clamp(input, -4.f, 4.f);
    hp = input - previous + (1 - 240.f / rate) * hp;
    previous = input;
    low += (hp - low) * (.85f / stride);
    if (head % stride == 0)
      decimated[samples++ & 1023] = low;
    env += (std::abs(hp) - env) * ((std::abs(hp) > env ? 750.f : 16.f) / rate);
    if (--countdown == 0) {
      detect();
      countdown = hop;
    }
    float gate = controls.gate;
    float opening =
        gate == 0 ? 1.f : std::clamp(env / (gate * .02f) - .35f, 0.f, 1.f);
    smoothGate +=
        (opening - smoothGate) * ((opening > smoothGate ? 500.f : 35.f) / rate);
    float dry = tap(latency);
    history[head & 65535] = input;
    ratio += (desired - ratio) / (1 + controls.speed * .001f * rate);
    wet += (strength - wet) * 400 / rate;
    if (wet < .002f && strength == 0)
      offset = 0, fading = 0;
    float shifted = readHead();
    float y = (dry + (shifted - dry) * wet) * smoothGate;
    high += (y - high) * std::min(1.f, 24000.f / rate);
    float s = y - high;
    breath +=
        (std::abs(s) - breath) * ((std::abs(s) > breath ? 800.f : 40.f) / rate);
    y += s * (controls.air * .8f - controls.deess * std::min(1.f, breath * 18));
    float compression = controls.squeeze;
    y *= (1 + compression * .7f) /
         (1 + compression * std::max(0.f, env - .08f) * 4);
    float tail = delay[(head - int(rate * .106f)) & 65535] * .62f +
                 delay[(head - int(rate * .173f)) & 65535] * .38f;
    delay[head & 65535] = y + tail * .34f;
    y += tail * controls.space;
    head++;
    return std::clamp(loudness(dry + (y - dry) * controls.blend.load()), -1.f,
                      1.f);
  }
};
