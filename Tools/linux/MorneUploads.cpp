// Optional, explicitly requested Vulkan layer for this Linux game. Restricts
// the memory types offered for exactly one UE 5.9 upload-buffer recipe. No
// changes to physical-device properties, allocation calls, errors or images.
#include "UploadChoice.h"
#include <vulkan/vk_layer.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <mutex>
#include <unordered_map>
#include <unordered_set>

namespace {
using namespace Morne;
struct Instance {
    VkInstance handle;
    PFN_vkGetInstanceProcAddr next;
    PFN_GetPhysicalDeviceProcAddr physical;
};
struct Device {
    UploadMask mask;
    bool trace = false;
    PFN_vkGetDeviceProcAddr next;
    PFN_vkDestroyDevice destroy;
    PFN_vkCreateBuffer createBuffer;
    PFN_vkDestroyBuffer destroyBuffer;
    PFN_vkGetBufferMemoryRequirements2 requirements;
    PFN_vkGetBufferMemoryRequirements2KHR requirementsKHR;
    PFN_vkAllocateMemory allocate;
    PFN_vkFreeMemory release;
    PFN_vkBindBufferMemory2 bind;
    PFN_vkBindBufferMemory2KHR bindKHR;
    std::mutex guard;
    std::unordered_set<VkBuffer> candidates, selected;
    std::unordered_map<VkDeviceMemory, uint32_t> backing;
};
std::mutex tables;
std::unordered_map<void *, Instance> instances;
std::unordered_map<void *, std::shared_ptr<Device>> devices;

// Linux loader dispatchable handles start with the chain dispatch pointer.
void *key(const void *handle) {
    void *result=nullptr;
    if (handle) std::memcpy(&result,handle,sizeof(result));
    return result;
}
Instance lookup(const void *instance) {
    std::lock_guard lock(tables);
    const auto it=instances.find(key(instance));
    return it==instances.end() ? Instance{} : it->second;
}
std::shared_ptr<Device> lookup(VkDevice device) {
    std::lock_guard lock(tables);
    const auto it=devices.find(key(device));
    return it==devices.end() ? nullptr : it->second;
}
template<class T> T *link(const void *start,VkStructureType type) {
    for (auto *n=(const VkBaseInStructure *)start; n; n=n->pNext) {
        if (n->sType==type && ((const T *)n)->function==VK_LAYER_LINK_INFO) return (T *)n;
    }
    return nullptr;
}
VkResult VKAPI_CALL makeInstance(const VkInstanceCreateInfo *c,const VkAllocationCallbacks *a,VkInstance *out) {
    auto *l=link<VkLayerInstanceCreateInfo>(c->pNext,VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO);
    if (!l || !l->u.pLayerInfo) return VK_ERROR_INITIALIZATION_FAILED;
    auto next=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    auto phys=l->u.pLayerInfo->pfnNextGetPhysicalDeviceProcAddr;
    l->u.pLayerInfo=l->u.pLayerInfo->pNext;
    const auto fn=(PFN_vkCreateInstance)next(nullptr,"vkCreateInstance");
    if (!fn) return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r=fn(c,a,out);
    if (r==VK_SUCCESS) {
        std::lock_guard lock(tables);
        instances[key(*out)]={*out,next,phys};
    }
    return r;
}
void VKAPI_CALL dropInstance(VkInstance h,const VkAllocationCallbacks *a) {
    if (!h) return;
    const auto i=lookup(h);
    const auto destroy=(PFN_vkDestroyInstance)i.next(h,"vkDestroyInstance");
    {std::lock_guard lock(tables);instances.erase(key(h));}
    destroy(h,a);
}
VkResult VKAPI_CALL makeDevice(VkPhysicalDevice gpu,const VkDeviceCreateInfo *c,const VkAllocationCallbacks *a,VkDevice *out) {
    const auto i=lookup(gpu);
    auto *l=link<VkLayerDeviceCreateInfo>(c->pNext,VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO);
    if (!i.next || !l || !l->u.pLayerInfo) return VK_ERROR_INITIALIZATION_FAILED;
    auto gi=l->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    auto gd=l->u.pLayerInfo->pfnNextGetDeviceProcAddr;
    l->u.pLayerInfo=l->u.pLayerInfo->pNext;
    const auto fn=(PFN_vkCreateDevice)gi(i.handle,"vkCreateDevice");
    if (!fn) return VK_ERROR_INITIALIZATION_FAILED;
    VkResult r=fn(gpu,c,a,out);
    if (r!=VK_SUCCESS) return r;
    VkPhysicalDeviceMemoryProperties mem{};
    VkPhysicalDeviceProperties props{};
    ((PFN_vkGetPhysicalDeviceMemoryProperties)i.next(i.handle,"vkGetPhysicalDeviceMemoryProperties"))(gpu,&mem);
    ((PFN_vkGetPhysicalDeviceProperties)i.next(i.handle,"vkGetPhysicalDeviceProperties"))(gpu,&props);
    auto d=std::make_shared<Device>();
    d->mask=ChooseUploads(mem,props.deviceType);
    d->trace=std::getenv("MORNE_UPLOAD_TRACE")!=nullptr;
    d->next=gd;
#define LOAD(member,name) d->member=(PFN_vk##name)gd(*out,"vk" #name)
    LOAD(destroy,DestroyDevice);
    LOAD(createBuffer,CreateBuffer); LOAD(destroyBuffer,DestroyBuffer);
    LOAD(requirements,GetBufferMemoryRequirements2); LOAD(requirementsKHR,GetBufferMemoryRequirements2KHR);
    LOAD(allocate,AllocateMemory); LOAD(release,FreeMemory);
    LOAD(bind,BindBufferMemory2); LOAD(bindKHR,BindBufferMemory2KHR);
#undef LOAD
    if (d->trace) std::fprintf(stderr,"MorneUploads: %s coherent=0x%x small_bar=0x%x\n",props.deviceName,d->mask.ordinary,d->mask.smallBar);
    {std::lock_guard lock(tables);devices[key(*out)]=d;}
    return r;
}
void VKAPI_CALL dropDevice(VkDevice h,const VkAllocationCallbacks *a) {
    if (!h) return;
    auto d=lookup(h);
    {std::lock_guard lock(tables);devices.erase(key(h));}
    d->destroy(h,a);
}
VkResult VKAPI_CALL makeBuffer(VkDevice h,const VkBufferCreateInfo *b,const VkAllocationCallbacks *a,VkBuffer *out) {
    auto d=lookup(h);
    VkResult r=d->createBuffer(h,b,a,out);
    if (r==VK_SUCCESS && d->mask.smallBar && d->mask.ordinary && IsUpload(*b)) {
        std::lock_guard lock(d->guard);d->candidates.insert(*out);
    }
    return r;
}
void VKAPI_CALL dropBuffer(VkDevice h,VkBuffer b,const VkAllocationCallbacks *a) {
    auto d=lookup(h);
    {std::lock_guard lock(d->guard); d->candidates.erase(b);d->selected.erase(b);}
    d->destroyBuffer(h,b,a);
}
template<bool KHR> void VKAPI_CALL requirements(VkDevice h,const VkBufferMemoryRequirementsInfo2 *info,VkMemoryRequirements2 *out) {
    auto d=lookup(h);
    (KHR?d->requirementsKHR:d->requirements)(h,info,out);
    auto &m=out->memoryRequirements;
    if (m.size!=(1024u<<10) || !d->mask.smallBar || info->pNext) return;
    std::lock_guard lock(d->guard);
    const uint32_t driver=m.memoryTypeBits;
    if (!d->candidates.count(info->buffer) || d->mask.allowed(driver)==driver) return;
    m.memoryTypeBits=d->mask.allowed(driver);
    if (d->trace) {
        d->selected.insert(info->buffer);
        std::fprintf(stderr,"MorneUploads: dedicated=1024KiB eligible=0x%x coherent=0x%x small_bar=0x%x selected=0x%x\n",driver,d->mask.ordinary,d->mask.smallBar,m.memoryTypeBits);
    }
}
// Diagnostics are off in normal play. Only observe allocation/binding; the
// exact native return values and UE error handling must be preserved.
VkResult VKAPI_CALL allocate(VkDevice h,const VkMemoryAllocateInfo *info,const VkAllocationCallbacks *a,VkDeviceMemory *out) {
    auto d=lookup(h);
    VkResult r=d->allocate(h,info,a,out);
    if (r==VK_SUCCESS && d->trace) {
        std::lock_guard lock(d->guard);d->backing[*out]=info->memoryTypeIndex;
    }
    return r;
}
void VKAPI_CALL release(VkDevice h,VkDeviceMemory memory,const VkAllocationCallbacks *a) {
    auto d=lookup(h);
    if (d->trace) {std::lock_guard lock(d->guard);d->backing.erase(memory);}
    d->release(h,memory,a);
}
template<bool KHR> VkResult VKAPI_CALL bindBuffers(VkDevice h,uint32_t count,const VkBindBufferMemoryInfo *binds) {
    auto d=lookup(h);
    VkResult r=(KHR?d->bindKHR:d->bind)(h,count,binds);
    if (d->trace && r==VK_SUCCESS) {
        std::lock_guard lock(d->guard);
        for (uint32_t j=0;j<count;++j) if (d->selected.count(binds[j].buffer)) {
            auto it=d->backing.find(binds[j].memory);
            if (it!=d->backing.end() && (d->mask.ordinary & (1u<<it->second)))
                std::fprintf(stderr,"MorneUploads: bound coherent type=%u\n",it->second);
            else std::fprintf(stderr,"MorneUploads: invalid backing\n");
        }
    }
    return r;
}
#define ENTRY(name,func) if (!std::strcmp(n,"vk" #name)) return (PFN_vkVoidFunction)func
PFN_vkVoidFunction deviceFn(const char *n) {
    ENTRY(DestroyDevice,dropDevice); ENTRY(CreateBuffer,makeBuffer); ENTRY(DestroyBuffer,dropBuffer);
    ENTRY(GetBufferMemoryRequirements2,requirements<false>); ENTRY(GetBufferMemoryRequirements2KHR,requirements<true>);
    ENTRY(AllocateMemory,allocate); ENTRY(FreeMemory,release);
    ENTRY(BindBufferMemory2,bindBuffers<false>); ENTRY(BindBufferMemory2KHR,bindBuffers<true>);
    return nullptr;
}
PFN_vkVoidFunction VKAPI_CALL gdpa(VkDevice h,const char *n) {
    ENTRY(GetDeviceProcAddr,gdpa);
    auto d=lookup(h);
    if (!d) return nullptr;
    const auto f=d->next(h,n);
    if (!f || !d->mask.smallBar || !d->mask.ordinary) {
        ENTRY(DestroyDevice,dropDevice);
        return f;
    }
    if (auto local=deviceFn(n)) return local;
    return f;
}
PFN_vkVoidFunction VKAPI_CALL gipa(VkInstance h,const char *n) {
    ENTRY(GetInstanceProcAddr,gipa); ENTRY(GetDeviceProcAddr,gdpa);
    ENTRY(CreateInstance,makeInstance); ENTRY(CreateDevice,makeDevice); ENTRY(DestroyInstance,dropInstance);
    auto i=lookup(h);
    if (!i.next) return nullptr;
    const auto f=i.next(h,n);
    if (f) if (auto local=deviceFn(n)) return local;
    return f;
}
PFN_vkVoidFunction VKAPI_CALL phys(VkInstance h,const char *n) {
    auto i=lookup(h);
    return i.physical ? i.physical(h,n) : nullptr;
}
#undef ENTRY
} // namespace
extern "C" __attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL
vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface *v) {
    if (!v || v->loaderLayerInterfaceVersion<2) return VK_ERROR_INITIALIZATION_FAILED;
    v->loaderLayerInterfaceVersion=2;
    v->pfnGetInstanceProcAddr=gipa;v->pfnGetDeviceProcAddr=gdpa;v->pfnGetPhysicalDeviceProcAddr=phys;
    return VK_SUCCESS;
}
