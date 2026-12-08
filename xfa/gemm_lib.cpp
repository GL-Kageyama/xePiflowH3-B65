// Fused INT8 GEMM (ESIMD + DPAS) for Xe2: out[M][N] (bf16) = (A8[M][K] * W8[N][K]^T) * sa[row] * sw[col] (+ bias[col]); no int32 intermediate in VRAM.
//  A8p [M/8][K/32][r=8][dw=8] (int32 dwords = 4 consecutive K bytes of row r), W8p [N/16][K/32][dw=8][n=16]  (see test_xgemm.py for the packing)
//  Thread tile: GM m-groups(8 rows) x GN n-groups(16 cols); K stepped by 32 with one-stage register double buffering.
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <cstdint>
using namespace sycl;
using namespace sycl::ext::intel::esimd;
namespace xmx = sycl::ext::intel::esimd::xmx;
using PT = xmx::dpas_argument_type;
using bf16 = sycl::ext::oneapi::bfloat16;
#ifndef GM
#define GM 4
#endif
#ifndef GN
#define GN 4
#endif
#ifndef EPI
#define EPI 0
#endif
#ifndef SMR
#define SMR 64   // m-tiles per super-row (16: 36 TOPS->; 64 best on qkv 174 TOPS, N=5376 shapes 140-150 TOPS)
#endif
#ifndef LWG
#define LWG 8
#endif

#ifdef ALIGNED
static constexpr properties LP{alignment<64>};
#define BL(N, p) block_load<int32_t, N>(p, LP)
#else
#define BL(N, p) block_load<int32_t, N>(p)
#endif
struct XG {
  const int32_t *Ap, *Wp; const float *sa, *sw, *bias; bf16 *out; int M, N, K, NT, total;
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int tid = it.get_global_id(0); if (tid >= total) return;
    int MT = total / NT, blk = tid / (SMR * NT), idx = tid % (SMR * NT), msz = min(SMR, MT - blk * SMR);
    int mt = blk * SMR + idx % msz, nt = idx / msz, KS = K / 32;
    const int32_t *ap0 = Ap + size_t(mt * GM * KS) * 64, *wp0 = Wp + size_t(nt * GN * KS) * 128;
#define AP(g) (ap0 + size_t(g) * KS * 64)
#define WP(j) (wp0 + size_t(j) * KS * 128)
    simd<int32_t, 128> acc[GM][GN];
    _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++) acc[g][j] = 0;
    simd<int32_t, 64> a[2][GM]; simd<int32_t, 128> b[2][GN];
    _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = BL(64, AP(g));
    _Pragma("unroll") for (int j = 0; j < GN; j++) b[0][j] = BL(128, WP(j));
    for (int ks = 0; ks < KS; ks += 2) {
#ifndef NOLOAD
      _Pragma("unroll") for (int g = 0; g < GM; g++) a[1][g] = BL(64, AP(g) + size_t(ks + 1) * 64);
      _Pragma("unroll") for (int j = 0; j < GN; j++) b[1][j] = BL(128, WP(j) + size_t(ks + 1) * 128);
#else
      _Pragma("unroll") for (int g = 0; g < GM; g++) a[1][g] = a[0][g] + ks; for (int j = 0; j < GN; j++) b[1][j] = b[0][j] + ks;
#endif
      _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++)
        acc[g][j] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(acc[g][j], b[0][j], a[0][g]);
#ifndef NOLOAD
      if (ks + 2 < KS) {
        _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = BL(64, AP(g) + size_t(ks + 2) * 64);
        _Pragma("unroll") for (int j = 0; j < GN; j++) b[0][j] = BL(128, WP(j) + size_t(ks + 2) * 128);
      }
#else
      _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = a[1][g] + 1; for (int j = 0; j < GN; j++) b[0][j] = b[1][j] + 1;
#endif
      _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++)
        acc[g][j] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(acc[g][j], b[1][j], a[1][g]);
    }
    int colb = nt * GN * 16;
#if EPI == 2
    simd<float, GN * 16> acc_sum = 0;
#endif
    simd<float, GN * 16> swv, bv;
    _Pragma("unroll") for (int j = 0; j < GN; j++) { swv.template select<16, 1>(j * 16) = block_load<float, 16>(sw + colb + j * 16); bv.template select<16, 1>(j * 16) = bias ? simd<float, 16>(block_load<float, 16>(bias + colb + j * 16)) : simd<float, 16>(0.f); }
    _Pragma("unroll") for (int g = 0; g < GM; g++) {
      int row0 = (mt * GM + g) * 8; simd<float, 8> sav = block_load<float, 8>(sa + row0);
      _Pragma("unroll") for (int r = 0; r < 8; r++) {
        simd<float, GN * 16> o;
        _Pragma("unroll") for (int j = 0; j < GN; j++) o.template select<16, 1>(j * 16) = simd<float, 16>(acc[g][j].template select<16, 1>(r * 16));
#if EPI == 0
        o = o * swv * float(sav[r]) + bv;
        block_store<bf16, GN * 16>(out + size_t(row0 + r) * N + colb, convert<bf16>(o));
#elif EPI == 1
        block_store<bf16, GN * 16>(out + size_t(row0 + r) * N + colb, convert<bf16>(o));
#elif EPI == 2
        acc_sum += o;
#endif
      }
    }
#if EPI == 2
    if (tid == 0 || acc_sum[0] == 12345.f) block_store<float, GN * 16>((float *)out + size_t(tid) * GN * 16, acc_sum);
#endif
  }
};

extern "C" int xg_gemm(void *qp, const void *Ap, const void *Wp, const void *sa, const void *sw, const void *bias, void *out, int M, int N, int K) {
  // requirements: M % (8*GM) == 0, N % (16*GN) == 0, K % 64 == 0
  if (M % (8 * GM) || N % (16 * GN) || K % 64) return 1;
  queue &q = *(queue *)qp; int NT = N / (16 * GN), MT = M / (8 * GM), total = NT * MT;
  size_t g = (size_t(total) + LWG - 1) / LWG * LWG;
  q.submit([&](handler &h) {
    XG k{(const int32_t *)Ap, (const int32_t *)Wp, (const float *)sa, (const float *)sw, (const float *)bias, (bf16 *)out, M, N, K, NT, total};
    h.parallel_for(nd_range<1>(range<1>(g), range<1>(LWG)), k);
  });
  return 0;
}
