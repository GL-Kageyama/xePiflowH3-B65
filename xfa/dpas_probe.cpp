// DPAS peak probe: s8xs8 vs s4xs4 (and u4) accumulate loops, no memory traffic. ops counted = 2*M*N*K per dpas (M=8 repeat, N=16 lanes, K=32 (s8) / 64 (s4)).
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <chrono>
#include <cstdio>
using namespace sycl; using namespace sycl::ext::intel::esimd; using namespace sycl::ext::intel::esimd::xmx;
template <dpas_argument_type PA, dpas_argument_type PB, int KDW> double run(queue &q, int iters, int groups) {
  int32_t *out = malloc_device<int32_t>(groups * 8, q);
  auto t0 = std::chrono::steady_clock::now();
  q.submit([&](handler &h) { h.parallel_for(nd_range<1>(range<1>(groups * 8), range<1>(8)), [=](nd_item<1> it) SYCL_ESIMD_KERNEL {
    simd<int32_t, 128> acc[12]; for (int i = 0; i < 12; i++) acc[i] = 0;
    simd<int32_t, 64> a = it.get_global_id(0) + 1; simd<int32_t, 128> b = it.get_global_id(0) * 3 + 1;
    for (int k = 0; k < iters; k++) {
      _Pragma("unroll") for (int i = 0; i < 12; i++) acc[i] = dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PB, PA>(acc[i], b, a);
    }
    simd<int32_t, 128> s = acc[0] + acc[1] + acc[2] + acc[3] + acc[4] + acc[5] + acc[6] + acc[7] + acc[8] + acc[9] + acc[10] + acc[11]; block_store<int32_t, 8>(out + it.get_global_id(0) * 8 % (groups * 8 - 8), s.select<8, 1>(0));
  }); }).wait();
  double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
  free(out, q); return dt;
}
int main() {
  queue q{gpu_selector_v}; printf("device %s\n", q.get_device().get_info<sycl::info::device::name>().c_str());
  int iters = 60000, groups = 160 * 8 * 8;   // plenty of threads
  for (int rep = 0; rep < 2; rep++) {
    double t8 = run<dpas_argument_type::s8, dpas_argument_type::s8, 8>(q, iters, groups);
    double ops8 = 2.0 * 8 * 16 * 32 * 12.0 * iters * groups;
    double t4 = run<dpas_argument_type::s4, dpas_argument_type::s4, 8>(q, iters, groups);
    double ops4 = 2.0 * 8 * 16 * 64 * 12.0 * iters * groups;
    printf("s8: %.3f s = %.0f TOPS | s4: %.3f s = %.0f TOPS (ops counted with K=64 per dpas)\n", t8, ops8 / t8 / 1e12, t4, ops4 / t4 / 1e12);
  }
}
