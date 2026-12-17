// Automatic policy is a no-op on large BAR, UMA and unrecognized buffer recipes.
#include "../linux/UploadChoice.h"
#include <cassert>
using namespace Morne;
int main() {
    VkPhysicalDeviceMemoryProperties mem{};
    mem.memoryHeapCount=3;
    mem.memoryHeaps[0]={8ull<<30,VK_MEMORY_HEAP_DEVICE_LOCAL_BIT};
    mem.memoryHeaps[1]={16ull<<30,0};
    mem.memoryHeaps[2]={256ull<<20,VK_MEMORY_HEAP_DEVICE_LOCAL_BIT};
    mem.memoryTypeCount=4;
    mem.memoryTypes[0]={VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,0};
    mem.memoryTypes[1]={VK_MEMORY_PROPERTY_HOST_COHERENT_BIT|VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT,1};
    mem.memoryTypes[2]={VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT|mem.memoryTypes[1].propertyFlags,2};
    mem.memoryTypes[3]={VK_MEMORY_PROPERTY_HOST_CACHED_BIT|mem.memoryTypes[1].propertyFlags,1};
    auto p=ChooseUploads(mem,VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU);
    assert(p.allowed(0xf)==0xb && p.allowed(0x5)==0x5 && p.allowed(0x1)==1 && p.allowed(0x7)==3 && p.allowed(0xf0)==0xf0);
    assert(ChooseUploads(mem,VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU).allowed(0xf)==0xf);
    mem.memoryHeaps[2].size=8ull<<30;
    assert(ChooseUploads(mem,VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU).allowed(0xf)==0xf);
    mem.memoryHeaps[2].size=256ull<<20;
    mem.memoryTypes[1].propertyFlags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT;
    assert(ChooseUploads(mem,VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU).allowed(0x7)==7);
    VkBufferCreateInfo b{};b.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO;b.size=1024ull*1024;
    b.usage=VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT|VK_BUFFER_USAGE_SHADER_BINDING_TABLE_BIT_KHR;
    assert(IsUpload(b));b.size/=2;assert(!IsUpload(b));b.size*=2;
    b.flags=VK_BUFFER_CREATE_SPARSE_BINDING_BIT;assert(!IsUpload(b));b.flags=0;b.pNext=&b;assert(!IsUpload(b));b.pNext=nullptr;
    b.usage|=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT;assert(!IsUpload(b));b.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT;assert(!IsUpload(b));
}
