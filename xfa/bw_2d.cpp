// L1->GRF bandwidth: 1D block_load vs 2D block load (lsc_load_block2d) of the same bytes. usage: bw_2d MODE THREADS_PER_EU ; MODE: 1d512 1d1024 1d2048 2d512 2d1024 2d2048
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <cstdio>
#include <cstring>
#include <vector>
using namespace sycl; using namespace sycl::ext::intel::esimd;
template <int BYTES, bool D2, int U>
void run(queue &q, const int32_t *buf, int32_t *out, size_t threads, int iters, double &sec) {
  constexpr int DW = BYTES / 4; constexpr int ROWS = BYTES / 64;   // 2D block: 16 dwords (64 B) wide
  auto e = q.submit([&](handler &h) {
    sycl::ext::oneapi::experimental::properties pp{sycl::ext::intel::experimental::grf_size<256>};
    h.parallel_for(range<1>(threads), pp, [=](id<1> id) SYCL_ESIMD_KERNEL {
      const uint32_t t = id[0]; simd<int32_t, DW> acc(0);
      for (int i = 0; i < iters; i++) {
#pragma unroll
        for (int u = 0; u < U; u++) {
          const uint32_t blk = ((uint32_t(i) * 3 + uint32_t(u) * 5 + t) & 7);   // 8 distinct blocks of BYTES (<= 16 KB resident)
          simd<int32_t, DW> v;
          if constexpr (D2) v = load_2d<int32_t, 16, ROWS, 1, false, false>(buf, 64 - 1, 8 * ROWS - 1, 64 - 1, 0, int(blk * ROWS));
          else v = block_load<int32_t, DW>(buf + blk * DW);
          acc ^= v;
        }
      }
      acc.copy_to(out + size_t(t) * DW);
    });
  });
  e.wait(); sec = double(e.template get_profiling_info<sycl::info::event_profiling::command_end>() - e.template get_profiling_info<sycl::info::event_profiling::command_start>()) * 1e-9;
}
int main(int argc, char **argv) {
  const char *m = argv[1]; int tpe = atoi(argv[2]); queue q{property::queue::enable_profiling{}};
  std::vector<int32_t> h(16 * 8 * 32 + 4096); for (size_t i = 0; i < h.size(); i++) h[i] = int32_t(i);
  int32_t *buf = malloc_device<int32_t>(h.size(), q); q.memcpy(buf, h.data(), h.size() * 4).wait();
  size_t threads = size_t(160) * tpe; int32_t *out = malloc_device<int32_t>(threads * 512 + 4096, q);
  int iters = 2500; double best = 1e9; int bytes = 0;
  for (int r = 0; r < 4; r++) { double s = 0;
    if (!strcmp(m, "1d512")) { bytes = 512; run<512, false, UNR>(q, buf, out, threads, iters, s); } else if (!strcmp(m, "1d1024")) { bytes = 1024; run<1024, false, UNR>(q, buf, out, threads, iters, s); }
    else if (!strcmp(m, "1d2048")) { bytes = 2048; run<2048, false, UNR>(q, buf, out, threads, iters, s); } else if (!strcmp(m, "2d512")) { bytes = 512; run<512, true, UNR>(q, buf, out, threads, iters, s); }
    else if (!strcmp(m, "2d1024")) { bytes = 1024; run<1024, true, UNR>(q, buf, out, threads, iters, s); } else { bytes = 2048; run<2048, true, UNR>(q, buf, out, threads, iters, s); }
    if (s < best) best = s; }
  // correctness of the last 2D load pattern: thread 0 acc is XOR of 8*iters blocks -> just print a checksum
  std::vector<int32_t> o(bytes / 4); q.memcpy(o.data(), out, bytes).wait(); long cs = 0; for (auto x : o) cs += x;
  double tot = double(threads) * iters * UNR * bytes;
  printf("%-7s thr/EU=%d: %.2f TB/s (%.0f B/clk/core @2.4GHz) U=%d checksum %ld\n", m, tpe, tot / best * 1e-12, tot / best / 20 / 2.4e9, UNR, cs);
}
