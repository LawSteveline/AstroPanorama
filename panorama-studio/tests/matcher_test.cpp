#include "core/feature_matcher.hpp"
#include <iostream>

namespace {
cv::detail::ImageFeatures makeFeatures(int index, int count) {
    cv::detail::ImageFeatures f;
    f.img_idx = index;
    f.img_size = {640, 480};
    if (count) {
        cv::Mat descriptors = cv::Mat::zeros(count, 128, CV_32F);
        for (int i = 0; i < count; ++i) {
            descriptors.at<float>(i, i) = 1.f;
            f.keypoints.emplace_back(50.f + 45.f * (i % 5) + index, 30.f + 60.f * (i / 5), 3.f);
        }
        descriptors.copyTo(f.descriptors);
    }
    return f;
}

bool check(cv::detail::FeaturesMatcher& matcher) {
    const std::vector<cv::detail::ImageFeatures> images = {
        makeFeatures(0, 20), makeFeatures(1, 1), makeFeatures(2, 20), makeFeatures(3, 0)
    };
    cv::detail::MatchesInfo result;
    for (int sparse : {1, 3}) {
        for (int direction : {0, 1}) {
            matcher(images[0], images[2], result);
            if (result.num_inliers < 8) return false;
            matcher(images[direction ? sparse : 0], images[direction ? 0 : sparse], result);
            if (!result.matches.empty() || !result.H.empty() || result.num_inliers || result.confidence) return false;
        }
    }
    // Exercise OpenCV's batch dispatch used by Stitcher, including the range matcher.
    std::vector<cv::detail::MatchesInfo> pairs;
    matcher(images, pairs);
    return pairs.size() == 16 && pairs[2].num_inliers >= 8 && pairs[8].num_inliers >= 8 &&
           pairs[1].matches.empty() && pairs[6].matches.empty() && pairs[11].matches.empty();
}
}

int main() {
    panorama::PairMatcher all(false, .4f, 8, 8);
    panorama::RangeMatcher range(3, false, .4f, 8, 8);
    if (!check(all) || !check(range)) {
        std::cerr << "Sparse image interrupted feature matching or left stale matches.\n";
        return 1;
    }
}
