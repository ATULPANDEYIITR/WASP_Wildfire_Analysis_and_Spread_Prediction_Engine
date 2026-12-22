#include "wasp/spread_probability.hpp"

#include <cmath>
#include <iostream>
#include <string>

int main(int argc, char** argv) {
    const bool self_test = argc == 2 && std::string(argv[1]) == "--self-test";
    if (!self_test) {
        std::cout << "WASP C++ spread-probability kernel\n"
                  << "Run with --self-test to verify the compiled reference kernel.\n"
                  << "Use the Python CLI for complete grid simulations.\n";
        return argc == 1 ? 0 : 2;
    }

    try {
        const wasp::SpreadFactors calm{0.35, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0};
        const double probability = wasp::spread_probability(calm);
        if (std::abs(probability - 0.35) > 1e-12) {
            std::cerr << "calm-weather reference calculation failed\n";
            return 1;
        }
        const wasp::SpreadFactors no_fuel{0.35, 0.0, 0.0, 20.0, 1.0, 0.0, 1.0, 1.0};
        if (wasp::spread_probability(no_fuel) != 0.0) {
            std::cerr << "zero-fuel reference calculation failed\n";
            return 1;
        }
        bool invalid_input_rejected = false;
        try {
            const wasp::SpreadFactors invalid{0.35, 1.2, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0};
            (void)wasp::spread_probability(invalid);
        } catch (const std::invalid_argument&) {
            invalid_input_rejected = true;
        }
        if (!invalid_input_rejected) {
            std::cerr << "invalid factor validation failed\n";
            return 1;
        }
        std::cout << "WASP C++ spread-probability kernel self-test passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "WASP kernel self-test error: " << error.what() << '\n';
        return 1;
    }
}
