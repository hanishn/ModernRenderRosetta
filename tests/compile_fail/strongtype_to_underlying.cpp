#include "vksample/core/Types.hpp"

int main() {
    vksample::ResourceId id{7};
    vksample::uint64 raw = id;
    return static_cast<int>(raw);
}
