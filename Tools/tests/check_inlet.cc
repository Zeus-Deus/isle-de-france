#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include "PilotChart.h"
#if __has_include("Inlet.h")
#include "Inlet.h"
#endif

// Above the original offshore ledge, rock is higher than sand by 44 cm.
// A moving swimmer needs the knee and fin envelope as well as a point depth.
int main(int argc,char** argv)
{
#if !__has_include("Inlet.h")
    (void)argc;(void)argv;std::fputs("the swim and pilot chart miss the exposed offshore ledges\n",stderr);return 1;
#else
    using namespace Lemuria;assert(argc==3);
    std::ifstream Bed(argv[1],std::ios::binary),Inlet(argv[2],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(Bed)),{}),rock((std::istreambuf_iterator<char>(Inlet)),{});
    FPilotChart C;assert(C.Bind(bed.data(),bed.size()));assert(C.Depth(0.,-25.5)>1.21);
    const auto Read=[&](){return C.BindRocks(rock.data(),rock.size());};
    assert(!C.BindRocks(nullptr,rock.size()) && !C.BindRocks(rock.data(),rock.size()-1));
    rock[2]^=1;assert(!Read());rock[2]^=1;assert(Read());
    const double Ledge=C.Depth(0.,-25.5);
    std::printf("inlet %.3f m; hand envelope %.3f m; original channel %.3f m\n",Ledge,C.RadiusDepth(0.,-25.5),C.Depth(-422.,-580.));
    assert(Ledge>.69 && Ledge<.80 && C.RadiusDepth(0.,-25.5)<.743 && C.RadiusDepth(0.,-25.5)>.54);
    assert(C.Depth(-422.,-580.)>4.5 && C.Depth(-445.,-761.)>145.);
    assert(C.Depth(41.,-12.)>.88 && C.Depth(0.,-96.)<2.1);
    double Jump=0.;int Affected=0;
    for(int J=0;J<10000;++J){const double Y=-8.-J*.01,D=C.RadiusDepth(0.,Y);assert(std::isfinite(D) && D<=C.Depth(0.,Y)+1.e-6);Affected+=C.Depth(0.,Y)-D>.03;Jump=std::max(Jump,std::abs(C.RadiusDepth(0.,Y-.01)-D));}
    std::printf("toe approach: %d wider samples, peak 1cm jump %.4f m\n",Affected,Jump);
    assert(Affected>500 && Jump<.08);
    assert(C.Bind(bed.data(),bed.size()) && C.Depth(0.,-25.5)>1.21);
#endif
}
