#include <chrono>
#include <algorithm>
#include <cstdint>
#include <ctime>
#include <functional>
#include <iomanip>
#include <iostream>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

using Values = std::vector<int>;

bool solve_tt(int n, int target, const Values& values) {
    std::unordered_map<std::uint64_t, bool> memo;
    std::function<bool(int, int)> f = [&](int i, int remaining) {
        if (remaining < 0) return false;
        if (remaining == 0) return true;
        if (i == 0) return false;
        const auto key = (static_cast<std::uint64_t>(i) << 32) |
                         static_cast<std::uint32_t>(remaining);
        if (const auto it = memo.find(key); it != memo.end()) return it->second;
        const bool result =
            f(i - 1, remaining - values[i - 1]) || f(i - 1, remaining);
        memo.emplace(key, result);
        return result;
    };
    return f(n, target);
}

bool solve_bt(int, int target, const Values& values) {
    std::unordered_set<int> reachable{0};
    for (const int value : values) {
        std::unordered_set<int> added;
        for (const int subtotal : reachable) {
            if (subtotal + value <= target) added.insert(subtotal + value);
        }
        reachable.insert(added.begin(), added.end());
        if (reachable.count(target)) return true;
    }
    return reachable.count(target) != 0;
}

bool solve_tb(int n, int target, const Values& values) {
    std::vector<std::vector<unsigned char>> memo(n + 1);
    std::vector<bool> computed(n + 1, false);
    std::function<const std::vector<unsigned char>&(int)> f = [&](int i)
        -> const std::vector<unsigned char>& {
        if (computed[i]) return memo[i];
        computed[i] = true;
        if (i == 0) {
            memo[i].assign(target + 1, false);
            memo[i][0] = true;
        } else {
            const auto& previous = f(i - 1);
            memo[i] = previous;
            const int value = values[i - 1];
            for (int subtotal = target; subtotal >= value; --subtotal) {
                if (previous[subtotal - value]) memo[i][subtotal] = true;
            }
        }
        return memo[i];
    };
    return f(n)[target];
}

bool solve_bb(int, int target, const Values& values) {
    std::vector<unsigned char> reachable(target + 1, false);
    reachable[0] = true;
    for (const int value : values) {
        for (int subtotal = target; subtotal >= value; --subtotal) {
            if (reachable[subtotal - value]) reachable[subtotal] = true;
        }
    }
    return reachable[target];
}

using Solver = bool (*)(int, int, const Values&);
const char* names[] = {"TT", "BT", "TB", "BB"};
Solver solvers[] = {solve_tt, solve_bt, solve_tb, solve_bb};

double median(std::vector<double> values) {
    std::sort(values.begin(), values.end());
    const std::size_t middle = values.size() / 2;
    if (values.size() % 2 == 0) {
        return (values[middle - 1] + values[middle]) / 2.0;
    }
    return values[middle];
}

int main() {
    int target, repeats, samples, case_count;
    if (!(std::cin >> target >> repeats >> samples >> case_count)) return 1;
    std::vector<std::pair<int, Values>> cases;
    for (int c = 0; c < case_count; ++c) {
        int n;
        std::cin >> n;
        Values values(n);
        for (int& value : values) std::cin >> value;
        cases.emplace_back(n, std::move(values));
    }

    std::cout << std::setprecision(9);
    std::size_t case_index = 0;
    while (case_index < cases.size()) {
        const int n = cases[case_index].first;
        const std::size_t group_begin = case_index;
        while (case_index < cases.size() && cases[case_index].first == n) {
            ++case_index;
        }
        const std::size_t group_end = case_index;
        const int group_size = static_cast<int>(group_end - group_begin);
        std::vector<bool> expected(group_size);
        std::vector<std::vector<double>> timings(4);

        for (std::size_t i = group_begin; i < group_end; ++i) {
            const auto& values = cases[i].second;
            expected[i - group_begin] = solve_bb(n, target, values);
            for (int algorithm = 0; algorithm < 4; ++algorithm) {
                if (solvers[algorithm](n, target, values) !=
                    expected[i - group_begin]) {
                    std::cerr << "Correctness mismatch at N=" << n
                              << " for " << names[algorithm] << '\n';
                    return 2;
                }
            }
        }

        for (int sample = 0; sample < samples; ++sample) {
            for (int offset = 0; offset < 4; ++offset) {
                const int algorithm = (sample + offset) % 4;
                const std::clock_t start = std::clock();
                for (int repeat = 0; repeat < repeats; ++repeat) {
                    for (std::size_t i = group_begin; i < group_end; ++i) {
                        if (solvers[algorithm](n, target, cases[i].second) !=
                            expected[i - group_begin]) {
                            std::cerr << "Timed result mismatch at N=" << n
                                      << " for " << names[algorithm] << '\n';
                            return 2;
                        }
                    }
                }
                const std::clock_t end = std::clock();
                timings[algorithm].push_back(
                    static_cast<double>(end - start) / CLOCKS_PER_SEC /
                    (group_size * repeats));
            }
        }
        std::cout << n;
        for (const auto& samples_for_algorithm : timings) {
            std::cout << ' ' << median(samples_for_algorithm);
        }
        std::cout << '\n';
    }
}
