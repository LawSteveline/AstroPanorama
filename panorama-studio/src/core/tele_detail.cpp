#include "core/tele_detail.hpp"

#include <opencv2/calib3d.hpp>
#include <opencv2/features2d.hpp>
#include <opencv2/imgproc.hpp>
#include <algorithm>
#include <cmath>

namespace panorama {
namespace {

struct Features {
    std::vector<cv::KeyPoint> keys;
    cv::Mat descriptors;
};

cv::Mat enhance(const cv::Mat& image) {
    cv::Mat gray;
    cv::cvtColor(image, gray, cv::COLOR_BGR2GRAY);
    gray.convertTo(gray, CV_8U, std::clamp(85. / (cv::mean(gray)[0] + 1.), 1., 7.));
    cv::createCLAHE(2.5, {std::max(2, gray.cols/96), std::max(2, gray.rows/96)})->apply(gray,gray);
    return gray;
}

Features extract(const cv::Mat& gray) {
    Features f;
    // Divide large mosaics into overlapping windows to bound the SIFT pyramid.
    const auto sift = cv::SIFT::create(0, 3, .016);
    for (int y=0; y<gray.rows; y+=1024) for (int x=0; x<gray.cols; x+=1024) {
        const cv::Rect tile(x,y,1024,1024);
        const auto roi = cv::Rect(x-48,y-48,1120,1120) & cv::Rect({}, gray.size());
        cv::Mat d;
        std::vector<cv::KeyPoint> keys;
        sift->detectAndCompute(gray(roi), cv::noArray(), keys, d);
        for (int j=0; j<d.rows; ++j) {
            auto k = keys[j];
            k.pt += cv::Point2f(roi.tl());
            if (!tile.contains(k.pt)) continue;
            cv::normalize(d.row(j), d.row(j), 1., 0., cv::NORM_L1);
            f.keys.push_back(k);
            f.descriptors.push_back(d.row(j));
        }
    }
    if (!f.descriptors.empty()) cv::sqrt(f.descriptors, f.descriptors);
    return f;
}

// Check a landmark hypothesis against independent texture patches. Search
// within a few pixels only, so a nearby repeated pattern cannot relocate a frame.
cv::Mat refine(const cv::Mat& gray, const cv::Mat& reference, const cv::Mat& affine, int& support) {
    cv::Mat projected;
    cv::warpAffine(reference, projected, affine, gray.size(), cv::INTER_LINEAR | cv::WARP_INVERSE_MAP);
    const int stride = std::clamp(std::min(gray.cols,gray.rows)/7, 24, 80);
    std::vector<cv::Point2f> src, dst;
    cv::Matx23d initial(affine);
    for (int y=21; y<gray.rows-21; y+=stride) for (int x=21; x<gray.cols-21; x+=stride) {
        const auto tile = gray(cv::Rect(x-14,y-14,29,29));
        cv::Mat scores;
        cv::matchTemplate(projected(cv::Rect(x-20,y-20,41,41)), tile, scores, cv::TM_CCOEFF_NORMED);
        cv::Point p;
        double peak;
        cv::minMaxLoc(scores, nullptr, &peak, nullptr, &p);
        if (peak<.52 || p.x==0 || p.y==0 || p.x==12 || p.y==12) continue;
        const auto sub = [&](int dx,int dy) {
            const double a = scores.at<float>(p.y-dy,p.x-dx);
            const double b = scores.at<float>(p.y+dy,p.x+dx);
            return .5*(b-a)/std::max(1e-6,2*peak-a-b);
        };
        auto q = initial * cv::Vec3d(x+p.x-6+sub(1,0), y+p.y-6+sub(0,1), 1.);
        src.emplace_back(float(x),float(y));
        dst.emplace_back(float(q[0]),float(q[1]));
    }
    if (src.size()<7) return {};
    cv::Mat valid;
    cv::Mat result = cv::estimateAffine2D(src,dst,valid,cv::RANSAC,1.35);
    if (result.empty()) return {};
    support = cv::countNonZero(valid);
    if (support<7 || support*2<int(src.size())) return {};
    std::vector<cv::Point2f> inliers;
    for (int i=0; i<valid.rows; ++i) if (valid.at<uchar>(i)) inliers.push_back(src[i]);
    const auto box = cv::boundingRect(inliers);
    if (box.width<gray.cols*.15 || box.height<gray.rows*.15) return {};
    return result;
}

TelePlacement matchFrame(const cv::Mat& preview, const SourceImage& source, double expected,
                         const cv::Mat& reference, const Features& map,
                         cv::FlannBasedMatcher& matcher, double scale) {
    cv::Mat image;
    const auto factor = std::clamp(expected * scale * source.width / preview.cols,
                                   std::min(1.,220./std::max(preview.cols,preview.rows)),1.);
    cv::resize(preview,image,{},factor,factor,cv::INTER_AREA);
    const auto gray = enhance(image);
    const auto f = extract(gray);
    if (f.descriptors.rows<5) return {};
    std::vector<std::vector<cv::DMatch>> matches;
    matcher.knnMatch(f.descriptors,matches,2);
    std::vector<cv::Point2f> a,b;
    for (const auto& pair:matches) {
        if (pair.size()!=2 || pair[0].distance>=.86f*pair[1].distance) continue;
        a.push_back(f.keys[pair[0].queryIdx].pt);
        b.push_back(map.keys[pair[0].trainIdx].pt);
    }
    if (a.size()<5) return {};
    cv::Mat mask;
    const auto rough = cv::estimateAffinePartial2D(a,b,mask,cv::RANSAC,2.4,4000);
    if (rough.empty() || cv::countNonZero(mask)<5) return {};
    int support=0;
    const auto fit = refine(gray,reference,rough,support);
    if (fit.empty()) return {};
    const cv::Matx23d m(fit);
    const double sx = std::hypot(m(0,0),m(1,0)), sy=std::hypot(m(0,1),m(1,1));
    const double determinant = m(0,0)*m(1,1)-m(1,0)*m(0,1);
    if (!(determinant>.94*sx*sy && sx>.77*sy && sy>.77*sx)) return {};
    const double dx = double(image.cols)/source.width, dy = double(image.rows)/source.height;
    const double mapped = std::sqrt(determinant*dx*dy)/scale;
    if (expected>0 && (mapped<expected*.6 || mapped>expected*1.6)) return {};
    const cv::Matx33d query(dx,0,(dx-1)/2, 0,dy,(dy-1)/2, 0,0,1);
    const cv::Matx33d back(1./scale,0,(1./scale-1)/2,0,1./scale,(1./scale-1)/2,0,0,1);
    return {back * cv::Matx33d(m(0,0),m(0,1),m(0,2),m(1,0),m(1,1),m(1,2),0,0,1) * query,1./mapped,support};
}
} // namespace

std::vector<TelePlacement> locateDetails(const cv::Mat& overview, const std::vector<SourceImage>& sources,
    const std::vector<cv::Mat>& previews, double wideFocalPixels,
    const ProgressCallback& progress, const std::atomic_bool& cancel) {
    const double scale = std::min(1., std::sqrt(12500000./overview.total()));
    cv::Mat small;
    cv::resize(overview,small,{},scale,scale,cv::INTER_AREA);
    const auto reference=enhance(small);
    auto map=extract(reference);
    std::vector<TelePlacement> output(sources.size());
    if (map.descriptors.rows<5) return output;
    cv::FlannBasedMatcher matcher(cv::makePtr<cv::flann::KDTreeIndexParams>(4),
                                  cv::makePtr<cv::flann::SearchParams>(72));
    matcher.add(std::vector<cv::Mat>{map.descriptors});
    matcher.train();
    std::vector<int> ids;
    for (const auto& s:sources) if (s.isDetail) ids.push_back(s.originalIndex);
    const int n=int(ids.size());
    for (int start=0; start<n; start+=16) {
        if (cancel) throw EngineError("Abgebrochen");
        if (progress) progress({"Tele zuordnen","Kontrollpunkte und lokale Struktur prüfen",start,n});
        cv::parallel_for_(cv::Range(start,std::min(start+16,n)),[&](cv::Range part) {
            for (int i=part.start; i<part.end; ++i) {
                const int id=ids[i];
                const auto& s=sources[id];
                const double expected = s.focalLengthMm>0 ?
                    wideFocalPixels*36./(s.focalLengthMm*std::max(s.width,s.height)) : 0.;
                output[id]=matchFrame(previews[id],s,expected,reference,map,matcher,scale);
            }
        });
    }
    return output;
}

} // namespace panorama
