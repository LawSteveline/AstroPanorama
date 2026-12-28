#include "core/tele_detail.hpp"
#include "core/tile_blend.hpp"
#include <opencv2/imgproc.hpp>
#include <fstream>
#include <iostream>

using namespace panorama;

static bool testRegistration() {
    cv::RNG rng(451);
    cv::Mat overview(512,800,CV_8UC3);
    rng.fill(overview,cv::RNG::UNIFORM,10,245);
    cv::GaussianBlur(overview,overview,{5,5},1.);
    const cv::Rect crop(193,101,380,250);
    cv::Mat tele;
    cv::resize(overview(crop),tele,{},2.,2.,cv::INTER_CUBIC);
    tele.convertTo(tele,-1,.45);
    cv::Mat unrelated(tele.size(),tele.type());
    rng.fill(unrelated,cv::RNG::UNIFORM,0,255);
    std::vector<cv::Mat> images{overview,tele,cv::Mat::zeros(tele.size(),tele.type()),unrelated};
    std::vector<SourceImage> sources(images.size());
    for(int i=0;i<int(images.size());++i) {
        auto& s=sources[i];
        s.originalIndex=i;
        s.isDetail=i!=0;
        s.width=images[i].cols;
        s.height=images[i].rows;
        s.focalLengthMm=72;
    }
    const std::atomic_bool cancelled{false};
    auto p=locateDetails(overview,sources,images,760.,{},cancelled);
    const auto c=p[1].transform*cv::Vec3d(379.5,249.5,1.);
    std::cout<<"Scale "<<p[1].sampling<<", center "<<c<<", support "<<p[1].support<<"\n";
    return !p[0].support && !p[2].support && !p[3].support && p[1].support>=7 &&
        cv::norm(c-cv::Vec3d(382.5,225.5,1))<.8 && std::abs(p[1].sampling-2.)<.02;
}

int main() {
    if(!testRegistration()) return 1;
    constexpr int w=384,h=128;
    cv::Mat overview(h,w,CV_16UC3);
    cv::RNG rng(59);
    rng.fill(overview,cv::RNG::UNIFORM,10000,46000);
    cv::GaussianBlur(overview,overview,{7,7},1.6);
    cv::Mat hi;
    cv::copyMakeBorder(overview,hi,kHalo,kHalo,kHalo,kHalo,cv::BORDER_REPLICATE);
    hi.convertTo(hi,-1,.45);
    cv::cvtColor(hi,hi,cv::COLOR_BGR2BGRA);
    for(int j=0;j<hi.rows;++j) for(int i=0;i<hi.cols;++i) {
        auto& v=hi.at<cv::Vec4w>(j,i);
        if(i<kHalo+64) v[3]=0;
        else for(int k=0;k<3;++k) v[k]+=((i+j)%2==0?380:-380);
    }
    const fs::path file="tele-fusion-test.tile";
    if(fs::exists(file)) return 2;
    auto compose=[&](int origin,int width) {
        auto roi=hi(cv::Rect(origin,0,width+2*kHalo,hi.rows)).clone();
        std::ofstream out(file,std::ios::binary);
        int shape[]={roi.cols,roi.rows};
        out.write(reinterpret_cast<const char*>(shape),sizeof(shape));
        out.write(reinterpret_cast<const char*>(roi.data),roi.total()*roi.elemSize());
        out.close();
        TileStatistics stats;
        WideTile wide{overview,{origin,0},1.};
        auto result=compositeTile({{file,true,0,0}},width,h,stats,nullptr,nullptr,1.,&wide);
        if(stats.basePixels+stats.detailPixels!=width*h || stats.uncoveredPixels) throw EngineError("Coverage");
        return result;
    };
    auto full=compose(0,w);
    const auto left=compose(0,w/2),right=compose(w/2,w/2);
    fs::remove(file);
    cv::Mat joined;
    cv::hconcat(left,right,joined);
    const double seam=cv::norm(joined,full,cv::NORM_INF);
    std::cout<<"Maximum tile delta "<<seam<<"\n";
    if(seam>1.) return 3;
    if(cv::norm(overview.colRange(0,64),full.colRange(0,64),cv::NORM_INF)>0) return 4;
    if(cv::norm(overview,full,cv::NORM_INF)<200) return 5;
    if(std::abs(cv::mean(overview)[1]-cv::mean(full)[1])>25) return 6;
    TileStatistics empty;
    WideTile wide{overview,{0,0},2.};
    auto scaled=compositeTile({},w*2,h*2,empty,nullptr,nullptr,1.,&wide);
    if(empty.basePixels!=4*w*h || empty.detailPixels || empty.uncoveredPixels || scaled.empty()) return 7;
}
