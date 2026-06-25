#include "vksample/core/Types.hpp"

int main() {
    vksample::ByteSize bytes{64};
    ++bytes;
    return static_cast<int>(bytes.value());
}
