#include "core/tile_blend.hpp"
#include "core/exposure_balance.hpp"
#include <opencv2/imgproc.hpp>
#include <array>
#include <fstream>

namespace panorama {
namespace {
cv::Mat readContribution(const Contribution& c, cv::Size size) {
    std::ifstream file(c.path, std::ios::binary);
    int shape[2]{};
    file.read(reinterpret_cast<char*>(shape),sizeof(shape));
    if (!file || shape[0]<=0 || shape[1]<=0 || c.localX<0 || c.localY<0 ||
        shape[0]>size.width-c.localX || shape[1]>size.height-c.localY)
        throw EngineError("Ungültige Kachelgröße: " + c.path.string());
    cv::Mat source(shape[1],shape[0],CV_16UC4);
    if (!file.read(reinterpret_cast<char*>(source.data),source.total()*source.elemSize()))
        throw EngineError("Unvollständige Kachel: " + c.path.string());
    return source;
}

// Linear ProPhoto D50 to display sRGB D65, including chromatic adaptation.
// OpenCV stores channels in BGR order. Never apply this to DNG samples.
cv::Mat displayColor(const cv::Mat& src, double lift) {
    const cv::Matx33f convert(1.161455f,-.140734f,-.020721f,
                             .014775f,1.231753f,-.246528f,
                             -.306724f,-.727335f,2.034059f);
    cv::Mat rgb;
    cv::transform(src,rgb,convert);
    thread_local double cachedLift=0.;
    thread_local std::vector<float> curve;
    if(cachedLift!=lift) {
        curve.resize(65536);
        for(int i=0;i<65536;++i)
            curve[i]=float(65535.*displayChannel(i/65535.,lift));
        cachedLift=lift;
    }
    for(int y=0;y<rgb.rows;++y) {
        auto* p=rgb.ptr<float>(y);
        for(int x=0;x<rgb.cols*3;++x) p[x]=curve[cv::saturate_cast<ushort>(p[x])];
    }
    return rgb;
}

// Match only the fine luminance bands. The overview keeps its exposure,
// colour and low frequencies. All filters use the same halo on both sides
// of every tile so confidence and local brightness do not jump at tile edges.
cv::Mat fuseTele(const std::vector<Contribution>& files, cv::Size size, cv::Rect center,
                 const WideTile& wide, TileStatistics& stats) {
    const double inv=1./wide.scale;
    const auto at=wide.origin - center.tl();
    const double x=(at.x+.5)*inv-.5, y=(at.y+.5)*inv-.5;
    const auto bounds = cv::Rect(int(std::floor(x))-4,int(std::floor(y))-4,
                                 int(std::ceil(size.width*inv))+10,int(std::ceil(size.height*inv))+10)
                      & cv::Rect({},wide.image.size());
    cv::Mat base;
    cv::warpAffine(wide.image(bounds),base,
        cv::Matx23d(inv,0,x-bounds.x,0,inv,y-bounds.y),size,
        cv::WARP_INVERSE_MAP | cv::INTER_CUBIC,cv::BORDER_REPLICATE);
    base.convertTo(base,CV_32FC3);
    if(files.empty()) {
        stats.basePixels+=center.area();
        return base;
    }
    const int radius=std::clamp(int(std::lround(4*wide.scale))|1,5,17);
    const auto bands=[&](const cv::Mat& src,cv::Mat& low,cv::Mat& fine) {
        cv::Mat luma,soft;
        cv::cvtColor(src,luma,cv::COLOR_BGR2GRAY);
        cv::blur(luma,soft,{radius,radius});
        cv::blur(soft,low,{radius,radius});
        fine=luma-low;
    };
    cv::Mat low,detail;
    bands(base,low,detail);
    cv::Mat sum=cv::Mat::zeros(size,CV_32F), weights=sum.clone(), strength=sum.clone();
    for(const auto& file:files) {
        const auto src=readContribution(file,size);
        CV_Assert(src.size()==size);
        cv::Mat color,otherLow,other;
        cv::cvtColor(src,color,cv::COLOR_BGRA2BGR);
        color.convertTo(color,CV_32FC3);
        bands(color,otherLow,other);
        // Local normalized cross-correlation rejects moving objects and
        // parallax even in an otherwise well registered frame.
        cv::Mat energyA,energyB,cov;
        const cv::Size window(51,51);
        cv::blur(detail.mul(detail),energyA,window);
        cv::blur(other.mul(other),energyB,window);
        cv::blur(other.mul(detail),cov,window);
        for(int j=0;j<size.height;++j) {
            const auto* pix=src.ptr<cv::Vec4w>(j);
            auto* values=sum.ptr<float>(j);
            auto* weight=weights.ptr<float>(j);
            auto* confidence=strength.ptr<float>(j);
            for(int i=0;i<size.width;++i) {
                if(!pix[i][3]) continue;
                float a=energyA.at<float>(j,i), b=energyB.at<float>(j,i);
                float agreement=cov.at<float>(j,i)/std::sqrt((a+1600.f)*(b+1600.f));
                float quality=std::clamp((agreement-.085f)*2.5f,0.f,1.f);
                if(quality==0) continue;
                const float gain=std::clamp((low.at<float>(j,i)+300.f)/(otherLow.at<float>(j,i)+300.f),.25f,5.f);
                float high=other.at<float>(j,i)*gain;
                // Prefer a sharper source, without letting grain dominate flat areas.
                quality*=std::clamp((std::sqrt((b+1.f)/(a+1.f))*gain-.52f)*2.f,0.f,1.f);
                const float alpha=pix[i][3]/65535.f;
                const float w=quality*quality*alpha*alpha;
                weight[i]+=w;
                values[i]+=w*high;
                confidence[i]=std::max(confidence[i],quality*alpha);
            }
        }
    }
    cv::blur(strength,strength,{27,27});
    cv::Mat delta;
    cv::divide(sum,weights+1.e-6f,delta);
    delta-=detail;
    cv::Mat fade;
    cv::min(weights*50.f,1.f,fade);
    cv::multiply(strength,fade,strength);
    cv::multiply(delta,strength,delta);
    const int covered=cv::countNonZero(strength(center)>.02f);
    stats.detailPixels+=covered;
    stats.basePixels+=center.area()-covered;
    for(int y=0;y<size.height;++y) {
        auto* p=base.ptr<cv::Vec3f>(y);
        auto* d=delta.ptr<float>(y);
        for(int x=0;x<size.width;++x) p[x]+=cv::Vec3f::all(d[x]);
    }
    return base;
}

struct BlendBand {
    cv::Mat sum, weights;
    void add(const cv::Mat& color, const cv::Mat& weight) {
        if (sum.empty()) {
            sum=cv::Mat::zeros(color.size(),CV_32FC3);
            weights=cv::Mat::zeros(color.size(),CV_32F);
        }
        weights+=weight;
        for(int y=0;y<sum.rows;++y) {
            auto* dst=sum.ptr<cv::Vec3f>(y);
            auto* src=color.ptr<cv::Vec3f>(y);
            auto* w=weight.ptr<float>(y);
            for(int x=0;x<sum.cols;++x) dst[x]+=src[x]*w[x];
        }
    }
    void normalize() {
        for(int y=0;y<sum.rows;++y) {
            auto* dst=sum.ptr<cv::Vec3f>(y);
            auto* w=weights.ptr<float>(y);
            for(int x=0;x<sum.cols;++x)
                if(w[x]>0) dst[x]*=1.f/w[x];
        }
    }
};

} // namespace

cv::Mat compositeTile(const std::vector<Contribution>& contributions, int width, int height,
                      TileStatistics& statistics, cv::Mat* view, cv::Mat* linear, double displayLift, const WideTile* wide) {
    const cv::Size size(width+2*kHalo,height+2*kHalo);
    const cv::Rect center(kHalo,kHalo,width,height);
    std::array<BlendBand,kLevels+1> bands;
    for (const auto& c:contributions) {
        if (wide || !c.detail) continue;
        auto src=readContribution(c,size);
        cv::Mat rgb,alpha;
        cv::cvtColor(src,rgb,cv::COLOR_BGRA2BGR);
        cv::extractChannel(src,alpha,3);
        cv::Mat color,weight=cv::Mat::zeros(size,CV_32F);
        cv::copyMakeBorder(rgb,color,c.localY,size.height-c.localY-src.rows,
                           c.localX,size.width-c.localX-src.cols,cv::BORDER_REFLECT);
        color.convertTo(color,CV_32FC3);
        alpha.convertTo(weight(cv::Rect(c.localX,c.localY,src.cols,src.rows)),CV_32F,1./65535.);
        for(int level=0;level<kLevels;++level) {
            cv::Mat low,up,smaller;
            cv::pyrDown(color,low);
            cv::pyrUp(low,up,color.size());
            bands[level].add(color-up,weight);
            cv::pyrDown(weight,smaller);
            color=low;
            weight=smaller;
        }
        bands.back().add(color,weight);
    }
    cv::Mat output=cv::Mat::zeros(height,width,CV_16UC3);
    cv::Mat missing(height,width,CV_8U,cv::Scalar(255));
    cv::Mat detail,display;
    if(wide || !bands.front().sum.empty()) {
        for(auto& band:bands) band.normalize();
        cv::Mat reconstructed=wide ? fuseTele(contributions,size,center,*wide,statistics) : bands.back().sum;
        for(int level=kLevels-1;!wide && level>=0;--level) {
            cv::Mat up;
            cv::pyrUp(reconstructed,up,bands[level].sum.size());
            reconstructed=bands[level].sum+up;
        }
        reconstructed(center).convertTo(output,CV_16UC3);
        if (linear) {
            reconstructed=displayColor(reconstructed,displayLift);
            reconstructed(center).convertTo(display,CV_16UC3);
        }
        if (view) {
            // Compute luminance detail before cropping so no filter stops at a tile edge.
            cv::Mat gray, smooth;
            cv::cvtColor(reconstructed,gray,cv::COLOR_BGR2GRAY);
            cv::GaussianBlur(gray,smooth,{9,9},1.45);
            detail=gray(center)-smooth(center);
        }
        if(wide) missing.setTo(0);
        else missing=bands.front().weights(center)<=0;
    }
    int holes=cv::countNonZero(missing);
    if(!wide) statistics.detailPixels+=width*height-holes;
    cv::Mat missingBeforeFill;
    if(holes) {
        if(linear) missingBeforeFill=missing.clone();
        output.setTo(0,missing);
        for(const auto& c:contributions) {
            if(c.detail) continue;
            auto src=readContribution(c,size);
            cv::Rect roi(c.localX,c.localY,src.cols,src.rows), overlap=roi & center;
            if(overlap.empty()) continue;
            auto dst=overlap-center.tl();
            cv::Mat rgb,alpha;
            auto patch=src(overlap-roi.tl());
            cv::extractChannel(patch,alpha,3);
            cv::cvtColor(patch,rgb,cv::COLOR_BGRA2BGR);
            cv::Mat fill=missing(dst) & (alpha>0);
            rgb.copyTo(output(dst),fill);
            missing(dst).setTo(0,fill);
        }
        int remaining=cv::countNonZero(missing);
        statistics.basePixels+=holes-remaining;
        statistics.uncoveredPixels+=remaining;
    }
    if (linear) {
        *linear=output;
        if(holes) {
            cv::Mat tmp,converted;
            output.convertTo(tmp,CV_32FC3);
            displayColor(tmp,displayLift).convertTo(converted,CV_16UC3);
            if(display.empty()) display=converted;
            else converted.copyTo(display,missingBeforeFill);
        }
        output=display;
    }
    if (view) {
        view->create(output.size(),CV_16UC3);
        for (int y=0;y<height;++y) {
            const auto* src=output.ptr<cv::Vec3w>(y);
            auto* dst=view->ptr<cv::Vec3w>(y);
            for (int x=0;x<width;++x) {
                const auto color=src[x];
                const float luma=(color[0]*.114f+color[1]*.587f+color[2]*.299f)/65535.f;
                const float gain=2.45f/(1.f+1.45f*luma);
                float high=detail.empty() || missing.at<uchar>(y,x) ? 0.f : detail.at<float>(y,x);
                high=std::clamp(high-std::clamp(high,-130.f,130.f),-1600.f,1600.f);
                for (int c=0;c<3;++c)
                    dst[x][c]=cv::saturate_cast<ushort>((color[c]+.68f*high)*gain);
            }
        }
    }
    return output;
}

} // namespace panorama
