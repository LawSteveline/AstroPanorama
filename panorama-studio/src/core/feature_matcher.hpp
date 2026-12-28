#pragma once

#include <opencv2/stitching/detail/matchers.hpp>

namespace panorama {

// OpenCV searches in both directions. FLANN cannot return two neighbours
// from a single descriptor. Skip just this pair, keeping image indices
// intact for the range and snake-grid masks.
template<class Base>
class CheckedMatcher final : public Base {
public:
    using Base::Base;

protected:
    using Base::match;
    void match(const cv::detail::ImageFeatures& a, const cv::detail::ImageFeatures& b,
               cv::detail::MatchesInfo& result) override {
        if (a.descriptors.rows < 2 || b.descriptors.rows < 2) {
            result = cv::detail::MatchesInfo{};
            return;
        }
        Base::match(a, b, result);
    }
};

using PairMatcher = CheckedMatcher<cv::detail::BestOf2NearestMatcher>;
using RangeMatcher = CheckedMatcher<cv::detail::BestOf2NearestRangeMatcher>;

} // namespace panorama
