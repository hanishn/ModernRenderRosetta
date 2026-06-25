#include "vksample/core/Types.hpp"

#include <type_traits>

int checkGpuResourceContracts();
int checkRenderGraphContract();

namespace {

struct EqualityOnlyTag {};
using EqualityOnly = vksample::StrongType<vksample::uint32, EqualityOnlyTag, vksample::StrongEquality>;

template <typename T> concept HasPreIncrement = requires(T value) {
    ++value;
};

template <typename T> concept HasPostIncrement = requires(T value) {
    value++;
};

template <typename T> concept HasLessThan = requires(T left, T right) {
    left < right;
};

static_assert(sizeof(vksample::int8) == 1);
static_assert(sizeof(vksample::uint8) == 1);
static_assert(sizeof(vksample::int16) == 2);
static_assert(sizeof(vksample::uint16) == 2);
static_assert(sizeof(vksample::int32) == 4);
static_assert(sizeof(vksample::uint32) == 4);
static_assert(sizeof(vksample::int64) == 8);
static_assert(sizeof(vksample::uint64) == 8);
static_assert(sizeof(vksample::float32) == 4);
static_assert(sizeof(vksample::float64) == 8);

static_assert(std::is_same_v<vksample::String::value_type, char>);
static_assert(std::is_same_v<vksample::StringView::value_type, char>);
static_assert(std::is_same_v<vksample::Vector<vksample::uint32>::value_type, vksample::uint32>);
static_assert(std::is_same_v<vksample::Array<vksample::uint32, 2>::value_type, vksample::uint32>);
static_assert(std::is_same_v<vksample::Optional<vksample::uint32>::value_type, vksample::uint32>);
static_assert(std::is_same_v<vksample::Span<vksample::uint32>::element_type, vksample::uint32>);

static_assert(!std::is_convertible_v<vksample::ResourceId, vksample::uint64>);
static_assert(!std::is_convertible_v<vksample::uint64, vksample::ResourceId>);
static_assert(!std::is_assignable_v<vksample::ResourceId&, vksample::FrameIndex>);
static_assert(!std::is_assignable_v<vksample::FrameIndex&, vksample::ImageIndex>);

static_assert(requires(vksample::ResourceId left, vksample::ResourceId right) { left == right; });
static_assert(HasLessThan<vksample::ResourceId>);
static_assert(HasPreIncrement<vksample::FrameIndex>);
static_assert(HasPostIncrement<vksample::ImageIndex>);
static_assert(!HasPreIncrement<vksample::ByteSize>);
static_assert(!HasLessThan<EqualityOnly>);

constexpr bool checkPostIncrement() {
    vksample::ImageIndex image{4};
    const vksample::ImageIndex previous = image++;
    return previous.value() == 4 && image.value() == 5;
}

static_assert(checkPostIncrement());

} // namespace

int main() {
    if (const int result = checkGpuResourceContracts(); result != 0) {
        return result;
    }
    return checkRenderGraphContract();
}
