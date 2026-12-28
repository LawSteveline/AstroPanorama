#pragma once
#include "core/project_types.hpp"
#include <opencv2/core.hpp>

namespace panorama {

struct TelePlacement {
    // Map full-resolution sensor coordinates to native overview pixels.
    cv::Matx33d transform = cv::Matx33d::eye();
    double sampling = 0.;
    int support = 0;
};

std::vector<TelePlacement> locateDetails(
    const cv::Mat& overview, const std::vector<SourceImage>& sources,
    const std::vector<cv::Mat>& previews, double wideFocalPixels,
    const ProgressCallback& progress, const std::atomic_bool& cancel);

} // namespace panorama
