#pragma once

#include <array>
#include <compare>
#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <type_traits>
#include <vector>

namespace vksample {

using int8 = std::int8_t;
using uint8 = std::uint8_t;
using int16 = std::int16_t;
using uint16 = std::uint16_t;
using int32 = std::int32_t;
using uint32 = std::uint32_t;
using int64 = std::int64_t;
using uint64 = std::uint64_t;

using float32 = float;
using float64 = double;

using String = std::string;
using StringView = std::string_view;

template <typename T> using Vector = std::vector<T>;

template <typename T, std::size_t Size> using Array = std::array<T, Size>;

template <typename T> using Optional = std::optional<T>;

template <typename T, std::size_t Extent = std::dynamic_extent> using Span = std::span<T, Extent>;

struct StrongEquality {};
struct StrongOrdering {};
struct StrongIncrement {};

namespace detail {

template <typename Capability, typename... Capabilities>
inline constexpr bool hasCapability = (std::is_same_v<Capability, Capabilities> || ...);

} // namespace detail

template <typename T, typename Tag, typename... Capabilities> class StrongType {
  public:
    using ValueType = T;
    using TagType = Tag;

    constexpr StrongType() = default;
    explicit constexpr StrongType(T value) noexcept(std::is_nothrow_move_constructible_v<T>) : value_(value) {}

    [[nodiscard]] constexpr T& value() noexcept {
        return value_;
    }
    [[nodiscard]] constexpr const T& value() const noexcept {
        return value_;
    }

    friend constexpr bool operator==(const StrongType& left,
                                     const StrongType& right) requires(detail::hasCapability<StrongEquality, Capabilities...> ||
                                                                       detail::hasCapability<StrongOrdering, Capabilities...>) {
        return left.value_ == right.value_;
    }

    friend constexpr auto operator<=>(const StrongType& left,
                                      const StrongType& right) requires(detail::hasCapability<StrongOrdering, Capabilities...>) {
        return left.value_ <=> right.value_;
    }

    constexpr StrongType& operator++() requires(detail::hasCapability<StrongIncrement, Capabilities...>) {
        ++value_;
        return *this;
    }

    constexpr StrongType operator++(int) requires(detail::hasCapability<StrongIncrement, Capabilities...>) {
        StrongType previous = *this;
        ++value_;
        return previous;
    }

  private:
    T value_{};
};

struct ResourceIdTag {};
struct FrameIndexTag {};
struct ImageIndexTag {};
struct ByteSizeTag {};

using ResourceId = StrongType<uint64, ResourceIdTag, StrongEquality, StrongOrdering>;
using FrameIndex = StrongType<uint32, FrameIndexTag, StrongEquality, StrongOrdering, StrongIncrement>;
using ImageIndex = StrongType<uint32, ImageIndexTag, StrongEquality, StrongOrdering, StrongIncrement>;
using ByteSize = StrongType<uint64, ByteSizeTag, StrongEquality, StrongOrdering>;

} // namespace vksample
