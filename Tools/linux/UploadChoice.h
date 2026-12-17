#pragma once
#include <vulkan/vulkan.h>

namespace Morne {
// This is an eligibility policy, not a memory allocator. Only SUBTRACT a
// small BAR from a transient buffer's candidates, never add a memory type.
struct UploadMask {
    uint32_t ordinary = 0;
    uint32_t smallBar = 0;
    uint32_t allowed(uint32_t driver) const {
        return (ordinary & driver) ? driver & ~smallBar : driver;
    }
};

inline UploadMask ChooseUploads(const VkPhysicalDeviceMemoryProperties &p, VkPhysicalDeviceType kind) {
    UploadMask mask;
    if (kind != VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU) return mask;
    constexpr VkMemoryPropertyFlags coherent = VK_MEMORY_PROPERTY_HOST_COHERENT_BIT | VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT;
    for (uint32_t i = 0; i < p.memoryTypeCount; ++i) {
        const auto m = p.memoryTypes[i];
        if ((m.propertyFlags & coherent) != coherent || m.heapIndex >= p.memoryHeapCount) continue;
        if (m.propertyFlags & (VK_MEMORY_PROPERTY_PROTECTED_BIT | VK_MEMORY_PROPERTY_LAZILY_ALLOCATED_BIT)) continue;
        const auto heap = p.memoryHeaps[m.heapIndex];
        if (!(m.propertyFlags & VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)) {
            if (!(heap.flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT)) mask.ordinary |= 1u << i;
        } else if (heap.size <= (512ull << 20)) mask.smallBar |= 1u << i;
    }
    return mask;
}

// UE 5.9 VulkanDevice.cpp: temp blocks, ray tracing pipeline path only. Do
// not catch other-sized blocks, shared/external handles or general data.
inline bool IsUpload(const VkBufferCreateInfo &b) {
    constexpr auto recipe = VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT | VK_BUFFER_USAGE_TRANSFER_SRC_BIT |
                            VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT | VK_BUFFER_USAGE_SHADER_BINDING_TABLE_BIT_KHR;
    return b.size == (1024u << 10) && b.flags == 0 && !b.pNext &&
           b.sharingMode == VK_SHARING_MODE_EXCLUSIVE && b.usage == recipe;
}
} // namespace Morne
