#include "core/projected_overlap.hpp"
#include <limits>

using panorama::projectedOverlap;

int main() {
    const cv::Size source(10, 10);
    const auto offset = [](double x, double y) {
        return cv::Matx33d(1, 0, x, 0, 1, y, 0, 0, 1);
    };
    // A registered frame inside the original mosaic can be entirely outside
    // the final crop. The right edge of a touching frame is exclusive.
    const cv::Rect crop(-20, 35, 40, 30);
    if (!projectedOverlap(source, offset(25, 35), crop).empty()) return 1;
    if (!projectedOverlap(source, offset(-30, 35), crop).empty()) return 2;
    if (projectedOverlap(source, offset(-24, 58), crop) != cv::Rect(-20, 58, 6, 7)) return 3;
    if (projectedOverlap(source, offset(-4.25, 37.5), crop) != cv::Rect(-5, 37, 11, 11)) return 4;
    if (projectedOverlap({100, 100}, offset(-50, 0), crop) != crop) return 5;

    // The projected diamond and the crop have overlapping bounding boxes
    // but no common area. Moving one pixel inwards must retain a real sliver.
    const cv::Matx33d diamond(1, -1, 0, 1, 1, 0, 0, 0, 1);
    if (!projectedOverlap(source, diamond, {8, 1, 4, 6}).empty()) return 6;
    if (projectedOverlap(source, diamond, {8, 1, 4, 8}).empty()) return 7;
    const cv::Matx33d pole(1, 0, 0, 0, 1, 0, -.2, 0, 1);
    if (!projectedOverlap(source, pole, {-10, -10, 20, 20}).empty()) return 8;
    if (!projectedOverlap(source, offset(std::numeric_limits<double>::infinity(), 42), crop).empty()) return 9;
    if (!projectedOverlap(source, offset(1e20, 42), crop).empty()) return 10;
    if (projectedOverlap(source, -offset(4, 40), crop) != cv::Rect(4, 40, 10, 10)) return 11;
}
