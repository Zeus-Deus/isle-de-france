"""Exercise the field writer and reader together, not a second story parser.

Substitute only the UE container/string surface and the ASCII checksum shim.
Compare the printed wire to zlib on padded code points. Test disk I/O in game.
"""
from pathlib import Path
import os, subprocess, tempfile, zlib

src=Path(__file__).resolve().parents[2]/'Source/Morne'
field=(src/'Fieldwork.cpp').read_text()
writer=field[field.index('    FString SaveData('):field.index('\n}',field.index('    bool ParseSaveData('))]
fixture=r'''
#include "ExpeditionState.h"
#include <cassert>
#include <cstdarg>
#include <cstdio>
#include <string>
#include <vector>
using uint32=std::uint32_t;
using TCHAR=char;
#define TEXT(a) a
template<class T> struct TArray:std::vector<T>
{
    int Num() const {return int(this->size());}
    const T& Last() const {return this->back();}
};
struct FString:std::string
{
    using std::string::string;
    FString(std::string S):std::string(S){}
    const char* operator*() const {return c_str();}
    int Len() const {return int(size());}
    bool IsEmpty() const {return empty();}
    FString LeftChop(int N) const {return substr(0,size()-N);}
    static FString Printf(const char* Fmt,...)
    {
        char Buf[256];va_list Args;va_start(Args,Fmt);
        int N=std::vsnprintf(Buf,sizeof(Buf),Fmt,Args);va_end(Args);
        assert(N>=0 && N<int(sizeof(Buf)));return Buf;
    }
    void ParseIntoArray(TArray<FString>& Out,const char* Sep,bool Cull) const
    {
        assert(!Cull);size_t Start=0;
        for(;;)
        {
            auto Stop=find(Sep,Start);Out.emplace_back(substr(Start,Stop-Start));
            if(Stop==npos)break;
            Start=Stop+1;
        }
    }
};
struct FCrc
{
    static uint32 StrCrc32(const char* P)
    {
        uint32 C=~0u;
        while(*P)
        {
            C^=uint32(*P++);
            for(int I=0;I<32;++I)C=(C>>1)^((C&1u)?0xedb88320u:0u);
        }
        return ~C;
    }
};
'''
exercise=r'''
using namespace Lemuria;
FString Wire(FString Head){return Head+FString::Printf(":%08x",FCrc::StrCrc32(*Head));}
int main()
{
    FExpeditionState Read;
    assert(ParseSaveData("LeMorne/2:2:1:0:37e0e5c6",Read) && !Read.ProofBits());
    for(auto Legacy:{"LeMorne/3:2:1:0:9:81684b76","LeMorne/4:2:1:0:9:1:ab720bb7",
                    "LeMorne/5:2:1:0:9:0:14315:af32900b","LeMorne/6:2:1:0:9:0:14315:1:79691e90",
                    "LeMorne/7:2:1:0:9:0:14315:0:15:1359ad17"})
    {
        assert(ParseSaveData(Legacy,Read) && !Read.ProofBits() && SaveData(Read)==Legacy);
        assert(Read.Shift.Ledger.Here()==(Read.CityBits()!=0));
    }
    assert(Read.RestoreProof(63u));
    assert(SaveData(Read)=="LeMorne/8:2:1:0:9:0:14315:0:15:63:3f605a4d" && "a reading is lost at restart");
    const auto Original=SaveData(Read);
    for(auto Broken:{"LeMorne/8:2:1:0:9:0:0:0:0:1","LeMorne/8:2:1:0:9:0:14315:0:5:1",
                     "LeMorne/8:2:0:0:9:0:14315:0:0:1","LeMorne/8:2:1:0:9:0:14315:0::1",
                     "LeMorne/8:2:1:0:9:0:14315:0:0:000001","LeMorne/8:2:1:0:9:0:14315:0:0:1x",
                     "LeMorne/8:2:1:0:9:0:14315:0:0","LeMorne/7:2:1:0:9:0:14315:0:0:1",
                     "LeMorne/8:2:1:0:9:0:14315:0:0:1:1","LeMorne/9:2:1:0:9:0:14315:0:0:1"})
        assert(!ParseSaveData(Wire(Broken),Read) && SaveData(Read)==Original);
    assert(!ParseSaveData(Original+"x",Read) && SaveData(Read)==Original);
    assert(!ParseSaveData("LeMorne/8:2:1:0:9:0:14315:0:15:63:3f605a40",Read) && SaveData(Read)==Original);
    for(unsigned City:{32u,8167u,14315u,30699u})for(unsigned Ward:{0u,1u,2u,3u,7u,15u})
    for(unsigned Coast:{0u,1u})for(unsigned Word=0;Word<270;++Word)
    {
        FProofVisit V;const bool Accept=V.Restore(Word);
        auto Saved=Wire(FString::Printf("LeMorne/8:2:1:0:9:1:%u:%u:%u:%u",City,Coast,Ward,Word));
        const auto Prior=SaveData(Read);
        assert(ParseSaveData(Saved,Read)==Accept);
        if(!Accept){assert(SaveData(Read)==Prior);continue;}
        assert(SaveData(Read)==Saved && Read.CityBits()==City && Read.WardBits()==Ward && Read.ProofBits()==Word);
        assert(Read.Margin.StrandBits()==Coast && Read.Margin.Bits()==1u && Read.Conversations==9u);
        std::puts(*Saved);
    }
}
'''
with tempfile.TemporaryDirectory() as work:
    exe=Path(work)/'probe'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-Wall','-Wextra','-Wshadow','-Werror','-O2',
                    '-I',src,'-x','c++','-','-o',exe],input=fixture+writer+exercise,text=True,check=True)
    rows=subprocess.check_output([exe],text=True).splitlines()
    assert len(set(rows))==len(rows)>500
    for row in rows:
        text,checksum=row.rsplit(':',1)
        assert checksum=='%08x'%zlib.crc32(text.encode('utf-32le'))
    print(len(rows),'distinct proof books; earlier formats untouched, damaged and unknown inputs refused')
