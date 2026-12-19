#include "VocalRack.hpp"
#include <cstdio>
#include <memory>
int main() {
  for (bool continuous : {false, true})
    for (int sr : {16000, 44100, 48000, 96000, 192000}) {
      auto rack = std::make_unique<VocalRack>(sr);
      for (float freq :
           {76, 100, 140, 193, 230, 265, 314, 397, 466, 661, 830}) {

        if (!continuous)
          rack = std::make_unique<VocalRack>(sr);
        auto &r = *rack;
        r.controls.amount = 1;
        r.controls.speed = 0;
        r.controls.mask = 2741;
        int first = -1, last = -1, count = 0;
        float prev = 0;
        for (int i = 0; i < sr / 2; i++) {
          float x = .35 * sin(2 * M_PI * freq * i / sr);
          float y = r.tick(x);
          if (i > sr / 6 && y >= 0 && prev < 0) {
            if (first < 0)
              first = i;
            last = i;
            count++;
          }
          prev = y;
        }
        float hz = (count - 1.) * sr / (last - first),
              target = 440 * exp2((r.target.load() - 69) / 12);
        if (fabs(1200 * log2(hz / target)) > 8 || !std::isfinite(hz)) {
          printf("%d %.1f %.2f %.2f %.1f cents\n", sr, freq, hz, target,
                 1200 * log2(hz / target));
          return 1;
        }
      }
    }
  // Loudness: lifts a quiet voice, leaves room noise alone, never passes its ceiling,
  // and at 0 adds no gain.
  for (int sr : {44100, 48000, 96000}) {
    auto run = [&](float level, float amp, float blend) {
      auto r = std::make_unique<VocalRack>(sr);
      r->controls.level = level;
      r->controls.blend = blend;
      float peak = 0, worst = 0;
      for (int i = 0; i < sr * 2; i++) {
        float x = amp * sin(2 * M_PI * 220 * i / sr), y = r->tick(x);
        worst = std::max(worst, std::abs(y));
        if (i > sr)
          peak = std::max(peak, std::abs(y));
      }
      return std::pair<float, float>(peak, worst);
    };
    float off = 20 * log10(run(0, .03f, 0).first / .03f);
    float quiet = 20 * log10(run(.8f, .03f, 0).first / .03f),
          noise = 20 * log10(run(.8f, .0008f, 0).first / .0008f),
          loud = run(1, .98f, 0).second, wet = run(1, .98f, 1).second;
    if (fabs(off) > .1f || quiet < 8 || quiet > 20.1f || fabs(noise) > .5f || loud > .8901f ||
        wet > .8901f) {
      printf("%d loudness: off %+.2f dB, quiet %+.1f dB, noise %+.1f dB, peaks %.3f %.3f\n",
             sr, off, quiet, noise, loud, wet);
      return 1;
    }
  }
  puts("PASS: 55 isolated and 55 connected tones across five sample rates, "
       "loudness gain, noise floor, ceiling and bypass");
}
