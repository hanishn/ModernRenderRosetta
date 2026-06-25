#include "vksample/core/Types.hpp"

int main() {
    vksample::ResourceId resource{7};
    vksample::FrameIndex frame{7};
    resource = frame;
    return static_cast<int>(resource.value());
}
