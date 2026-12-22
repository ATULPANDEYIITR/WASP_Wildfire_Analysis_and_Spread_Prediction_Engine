#ifndef WASP_SPREAD_PROBABILITY_HPP
#define WASP_SPREAD_PROBABILITY_HPP

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace wasp {

struct SpreadFactors {
    double base_probability;
    double fuel_load;
    double moisture;
    double wind_speed_kmh;
    double wind_alignment;
    double uphill_gradient;
    double uphill_sensitivity;
    double distance_factor;
};

inline double spread_probability(const SpreadFactors& factors) {
    const auto finite = [](double value) { return std::isfinite(value); };
    if (!finite(factors.base_probability) || factors.base_probability <= 0.0 || factors.base_probability > 1.0 ||
        !finite(factors.fuel_load) || factors.fuel_load < 0.0 || factors.fuel_load > 1.0 ||
        !finite(factors.moisture) || factors.moisture < 0.0 || factors.moisture > 1.0 ||
        !finite(factors.wind_speed_kmh) || factors.wind_speed_kmh < 0.0 || factors.wind_speed_kmh > 100.0 ||
        !finite(factors.wind_alignment) || factors.wind_alignment < -1.0 || factors.wind_alignment > 1.0 ||
        !finite(factors.uphill_gradient) ||
        !finite(factors.uphill_sensitivity) || factors.uphill_sensitivity < 0.0 || factors.uphill_sensitivity > 2.0 ||
        !finite(factors.distance_factor) || factors.distance_factor <= 0.0 || factors.distance_factor > 1.0) {
        throw std::invalid_argument("spread factors are outside their valid ranges");
    }
    if (factors.fuel_load == 0.0) {
        return 0.0;
    }
    const double wind_exponent = std::clamp(
        0.35 * (factors.wind_speed_kmh / 20.0) * factors.wind_alignment,
        -1.0, std::log(2.5));
    const double slope_exponent = std::clamp(
        factors.uphill_sensitivity * factors.uphill_gradient, -0.5, 0.8);
    const double fuel_factor = 0.3 + 0.7 * factors.fuel_load;
    const double dryness_factor = 0.2 + 0.8 * (1.0 - factors.moisture);
    const double probability = factors.base_probability * fuel_factor * dryness_factor *
        std::exp(wind_exponent) * std::exp(slope_exponent) * factors.distance_factor;
    return std::clamp(probability, 0.0, 1.0);
}

}  // namespace wasp

#endif  // WASP_SPREAD_PROBABILITY_HPP
