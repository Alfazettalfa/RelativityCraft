#pragma once

#include "falcon/util/relativity.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <deque>
#include <unordered_map>
#include <vector>

// Where a thing that moves is SEEN while light is slow (util/relativity.hpp): not where it is, but where it was when the light left that arrives now.
namespace falcon {

// The moment, in ticks (a sample's index), whose light arrives at `present` over `distanceAt(t)`: |x(t) - eye| = c (present - t). The left side less the
// right one only grows with t (nothing outruns light), so it is found by halving. Before the first sample the thing is taken to have stood there: the
// answer is then below 0.
template <class DistanceAt>
[[nodiscard]] double momentSeen(double present, double lightPerTick, DistanceAt&& distanceAt) {
    const auto late = [&](double t) { return distanceAt(t) > lightPerTick * (present - t); };
    if (late(0.0)) return present - distanceAt(0.0) / lightPerTick;
    double lo = 0.0, hi = std::max(0.0, present);
    for (int i = 0; i < 48 && hi - lo > 1.0e-12 * hi; ++i) {
        const double mid = 0.5 * (lo + hi);
        (late(mid) ? hi : lo) = mid;
    }
    return 0.5 * (lo + hi);
}

// How many ticks light needs over `reach` blocks: what has to be remembered (with a bound, for a light slower than anything is played with).
[[nodiscard]] inline std::size_t trailLength(double reach) {
    return static_cast<std::size_t>(std::min(6000.0, std::ceil(reach * 20.0 / relativity::speedOfLight()))) + 4;
}

// One kind of thing (dropped items, arrows, boats ...), a copy of each kept for every tick. `Traits` says how to read it:
//     static int id(const T&);   static std::array<double, 3> place(const T&);   static void put(T&, const std::array<double, 3>&);  // both this tick's and the last's
//     static constexpr double kMiddle;  // the height of its middle over its place
template <class T, class Traits>
class LightTrails {
public:
    // After a tick of the world: the things there are now. One that is not among them any more is still seen until its last light has gone by.
    template <class Things>
    void record(const Things& things, double reach) {
        ++tick_;
        const std::size_t keep = trailLength(reach);
        for (const T& thing : things) {
            Trail& trail = trails_[Traits::id(thing)];
            if (trail.samples.empty()) trail.bornHere = tick_ > 2;
            trail.lastTick = tick_;
            trail.samples.push_back(thing);
            while (trail.samples.size() > keep) {
                trail.samples.pop_front();
                trail.bornHere = false;
            }
        }
    }

    // Calls draw(thing as it is seen) for each one whose light arrives at `eye`, with the source set for the shaders. `partial`: how far the frame is into
    // the tick (it is drawn between the last two).
    template <class Draw>
    void drawSeen(const std::array<double, 3>& eye, double partial, Draw&& draw) {
        const double light = relativity::speedOfLight() / 20.0;
        for (auto it = trails_.begin(); it != trails_.end();) {
            const std::deque<T>& samples = it->second.samples;
            const double newest = static_cast<double>(samples.size() - 1);
            const double present = newest + static_cast<double>(tick_ - it->second.lastTick) - 1.0 + std::clamp(partial, 0.0, 1.0);
            const auto placeAt = [&](double t) {
                const auto k = static_cast<std::size_t>(std::clamp(std::floor(t), 0.0, std::max(0.0, newest - 1.0)));
                const std::array<double, 3> a = Traits::place(samples[k]), b = Traits::place(samples[std::min(k + 1, samples.size() - 1)]);
                const double part = std::clamp(t - static_cast<double>(k), 0.0, 1.0);
                return std::array<double, 3>{a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part, a[2] + (b[2] - a[2]) * part};
            };
            const auto distanceAt = [&](double t) {
                const std::array<double, 3> p = placeAt(t);
                return std::hypot(p[0] - eye[0], p[1] + Traits::kMiddle - eye[1], p[2] - eye[2]);
            };
            const double t = momentSeen(present, light, distanceAt);
            if (it->second.lastTick != tick_ && t > newest) {  // its last light has gone by
                it = trails_.erase(it);
                continue;
            }
            const Trail& trail = it->second;
            ++it;
            if (t < 0.0 && trail.bornHere) continue;  // no light of it has arrived yet
            const auto k = static_cast<std::size_t>(std::clamp(std::floor(t), 0.0, std::max(0.0, newest - 1.0)));
            T seen = samples[k];
            Traits::put(seen, placeAt(t));
            relativity::Vec beta{};
            if (t >= 0.0) {
                const std::array<double, 3> a = Traits::place(samples[k]), b = Traits::place(samples[std::min(k + 1, samples.size() - 1)]);
                beta = {(b[0] - a[0]) / light, (b[1] - a[1]) / light, (b[2] - a[2]) / light};
            }
            const std::array<double, 3> at = placeAt(t);
            relativity::setSource(beta, {at[0] - eye[0], at[1] + Traits::kMiddle - eye[1], at[2] - eye[2]});
            draw(seen);
        }
        relativity::clearSource();
    }

    void clear() { trails_.clear(); }

private:
    struct Trail {
        std::deque<T> samples;  // one a tick, the newest last
        long long lastTick = 0;
        bool bornHere = false;  // it appeared while the world ran: before its first sample there was nothing to see
    };
    std::unordered_map<int, Trail> trails_;
    long long tick_ = 0;
};

// The traits of everything that has x, y, z and where it was a tick ago in xo, yo, zo.
template <class T, int T::*Id, int kMiddleHundredths>
struct PlainTrailTraits {
    static constexpr double kMiddle = kMiddleHundredths / 100.0;
    static int id(const T& t) { return t.*Id; }
    static std::array<double, 3> place(const T& t) { return {t.x, t.y, t.z}; }
    static void put(T& t, const std::array<double, 3>& p) {
        t.x = t.xo = p[0];
        t.y = t.yo = p[1];
        t.z = t.zo = p[2];
    }
};

}  // namespace falcon
