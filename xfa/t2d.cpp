#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <cstdio>
#include <vector>
using namespace sycl; using namespace sycl::ext::intel::esimd;
int main() {
  queue q; std::vector<int32_t> h(1 << 16); for (size_t i = 0; i < h.size(); i++) h[i] = int32_t(i);
  int32_t *buf = malloc_device<int32_t>(h.size(), q); q.memcpy(buf, h.data(), h.size() * 4).wait();
  int32_t *out = malloc_device<int32_t>(256 * 4, q);
  for (int mode = 0; mode < 3; mode++) {
    q.parallel_for(range<1>(1), [=](id<1>) SYCL_ESIMD_KERNEL {
      simd<int32_t, 256> v;
      if (mode == 0) v = load_2d<int32_t, 16, 16, 1, false, false>(buf, 63u, (1u << 22) - 1, 63u, 0, 5);
      else if (mode == 1) v = load_2d<int32_t, 16, 16, 1, false, false>(buf, 64u, 4095u, 64u, 0, 5);
      else v = load_2d<int32_t, 16, 16, 1, false, false>(buf, 64u, (1u << 22) - 1, 64u, 0, 5);
      v.copy_to(out);
    }).wait();
    std::vector<int32_t> o(256); q.memcpy(o.data(), out, 1024).wait();
    int bad = 0; for (int i = 0; i < 256; i++) if (o[i] != 5 * 16 + i) bad++;
    printf("mode %d: bad=%d first %d %d %d (expect %d)\n", mode, bad, o[0], o[1], o[16], 80);
  }
}
