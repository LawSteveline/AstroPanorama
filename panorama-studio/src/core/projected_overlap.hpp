#pragma once

#include <opencv2/core.hpp>
#include <algorithm>
#include <array>
#include <cmath>

namespace panorama {

// Both the crop and the homography use the uncropped panorama coordinate system.
// Intersect before converting to integers: even finite projected corners can
// be far outside the range of an OpenCV Rect.
inline cv::Rect projectedOverlap(cv::Size source, const cv::Matx33d& transform, cv::Rect crop) {
    if (source.empty() || crop.empty()) return {};
    const double w = source.width, h = source.height;
    std::array<cv::Point2d, 4> corners{{{0, 0}, {w, 0}, {w, h}, {0, h}}};
    double left = crop.br().x, top = crop.br().y, right = crop.x, bottom = crop.y;
    for (auto& corner : corners) {
        const auto p = transform * cv::Vec3d(corner.x, corner.y, 1.);
        // A pole within a single frame makes its footprint unbounded.
        if (p[2] == 0. || std::signbit(p[2]) != std::signbit(transform(2, 2))) return {};
        corner = {p[0] / p[2], p[1] / p[2]};
        if (!std::isfinite(corner.x) || !std::isfinite(corner.y)) return {};
        left = std::min(left, corner.x);
        top = std::min(top, corner.y);
        right = std::max(right, corner.x);
        bottom = std::max(bottom, corner.y);
    }
    left = std::max(left, double(crop.x));
    top = std::max(top, double(crop.y));
    right = std::min(right, double(crop.br().x));
    bottom = std::min(bottom, double(crop.br().y));
    if (left >= right || top >= bottom) return {};

    // A tilted frame can miss the crop even when the bounding boxes overlap.
    const cv::Point2d center((left + right) / 2., (top + bottom) / 2.);
    for (size_t i = 0; i < corners.size(); ++i) {
        const auto edge = corners[(i + 1) % corners.size()] - corners[i];
        const cv::Point2d normal(-edge.y, edge.x);
        const double radius = (std::abs(normal.x) * (right - left) +
                               std::abs(normal.y) * (bottom - top)) / 2.;
        double low = normal.dot(corners.front() - center), high = low;
        for (auto corner : corners) {
            const double value = normal.dot(corner - center);
            low = std::min(low, value);
            high = std::max(high, value);
        }
        if (low >= radius || high <= -radius) return {};
    }
    return cv::Rect(cv::Point(int(std::floor(left)), int(std::floor(top))),
                    cv::Point(int(std::ceil(right)), int(std::ceil(bottom))));
}

} // namespace panorama
