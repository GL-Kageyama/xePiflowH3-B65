// Streaming bandwidth of the real FAI2 access pattern: T threads, each walks the SAME head's K/V stream (HEAD_BYTES per head) in 512 B block_loads (12 per block = 6 KB),
// threads of one work-group (LWG) in lockstep, nheads concurrent heads. Reports TB/s of load traffic and the miss behaviour as a function of the working set.
// usage: bw_l2 HEAD_KB THREADS_PER_HEAD NHEADS [LWG]
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace sycl; using namespace sycl::ext::intel::esimd;
int main(int argc, char **argv) {
  size_t head_kb = atoi(argv[1]); int tph = atoi(argv[2]), nh = atoi(argv[3]); int lwg = argc > 4 ? atoi(argv[4]) : 8;
  queue q{property::queue::enable_profiling{}};
  size_t head_dw = head_kb * 256, tot_dw = head_dw * nh; int32_t *buf = malloc_device<int32_t>(tot_dw + 4096, q); q.memset(buf, 1, (tot_dw + 4096) * 4).wait();
  size_t threads = size_t(tph) * nh; int32_t *out = malloc_device<int32_t>(threads * 16 + 64, q);
  const int blocks = int(head_dw / (12 * 128));   // 12 loads of 128 dwords per block
  double best = 1e9;
  for (int r = 0; r < 4; r++) {
    auto e = q.submit([&](handler &h) {
      h.parallel_for(nd_range<1>(range<1>(threads), range<1>(lwg)), [=](nd_item<1> it) SYCL_ESIMD_KERNEL {
        const size_t t = it.get_global_id(0); const int head = int(t / tph); const int32_t *p = buf + size_t(head) * head_dw;
        simd<int32_t, 128> acc = 0;
        for (int b = 0; b < blocks; b++) {
#pragma unroll
          for (int i = 0; i < 12; i++) acc ^= block_load<int32_t, 128>(p + size_t(b * 12 + i) * 128);
        }
        block_store<int32_t, 16>(out + t * 16, acc.select<16, 1>(0));
      });
    }); e.wait();
    double s = double(e.template get_profiling_info<sycl::info::event_profiling::command_end>() - e.template get_profiling_info<sycl::info::event_profiling::command_start>()) * 1e-9;
    if (s < best) best = s; }
  double bytes = double(threads) * blocks * 12 * 512;
  printf("head=%zu KB tph=%d heads=%d lwg=%d ws=%.1f MB: %.2f TB/s load traffic (%.0f B/clk/core @2.4GHz), %.2f ms\n", head_kb, tph, nh, lwg, double(head_kb * nh) / 1024, bytes / best * 1e-12, bytes / best / 20 / 2.4e9, best * 1e3);
}
