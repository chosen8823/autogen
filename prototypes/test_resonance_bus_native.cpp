#include "../cpp/vst3_neural_plugin/sophiael_platform/core/resonance_bus.hpp"
#include <cassert>
#include <thread>
#include <vector>

int main() {
    auto& bus = sophiael::get_global_resonance_bus();
    int count = 0;
    bus.subscribe("receipt", "monitor", [&](const sophiael::ResonanceMessage& message) {
        assert(message.payload == "test");
        ++count;
    });
    bus.publish("receipt", "test", "test", 440.0);
    assert(count == 1);
    assert(bus.get_message_count() == 1);
    assert(bus.get_average_resonance() == 440.0);
    assert(bus.get_subscriber_count("receipt") == 1);
    assert(bus.get_active_channels().size() == 1);

    // Repeated singleton lookup must neither reset subscriptions nor counters.
    std::vector<std::thread> callers;
    for (int i = 0; i < 8; ++i) {
        callers.emplace_back([&] { assert(&sophiael::get_global_resonance_bus() == &bus); });
    }
    for (auto& t : callers) t.join();
    assert(bus.get_message_count() == 1);
    bus.unsubscribe("receipt", "monitor");
    assert(bus.get_subscriber_count("receipt") == 0);
}
