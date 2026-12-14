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
#ifdef S4
#define XG_PT PT::s4   // W4A4: each dword holds 8 nibbles; K arguments below are PHYSICAL int8-equivalent K (= logical K / 2)
#else
#define XG_PT PT::s8
#endif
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
        acc[g][j] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, XG_PT, XG_PT>(acc[g][j], b[0][j], a[0][g]);
#ifndef NOLOAD
      if (ks + 2 < KS) {
        _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = BL(64, AP(g) + size_t(ks + 2) * 64);
        _Pragma("unroll") for (int j = 0; j < GN; j++) b[0][j] = BL(128, WP(j) + size_t(ks + 2) * 128);
      }
#else
      _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = a[1][g] + 1; for (int j = 0; j < GN; j++) b[0][j] = b[1][j] + 1;
#endif
      _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++)
        acc[g][j] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, XG_PT, XG_PT>(acc[g][j], b[1][j], a[1][g]);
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

// ---- fc1 GEMM + SwiGLU epilogue (no [M][2*Nff] intermediate): W is the ordinary fc1 packed weight [N=2*Nff rows = gate | up]. A thread tile covers GN/2 gate 16-col groups (slabs nt*GN/2+j)
// and the matching GN/2 up groups (slabs Nff/16 + nt*GN/2+j) -- pure pointer arithmetic, the packed weights are NOT re-laid-out. Epilogue per row: g = bf16(acc*sw*sa), u likewise,
// out = bf16(bf16(silu(g)) * u)  (== silu(gate).mul_(up) of the bf16 torch path) -> out[M][Nff] bf16. Needs bias == null (fc1 has none), GN even.
struct XGS {
  const int32_t *Ap, *Wp; const float *sa, *sw; bf16 *out; int M, Nff, K, NT, total;
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int tid = it.get_global_id(0); if (tid >= total) return;
    int MT = total / NT, blk = tid / (SMR * NT), idx = tid % (SMR * NT), msz = min(SMR, MT - blk * SMR);
    int mt = blk * SMR + idx % msz, nt = idx / msz, KS = K / 32; constexpr int GH = GN / 2;
    const int32_t *ap0 = Ap + size_t(mt * GM * KS) * 64;
    const int32_t *wg0 = Wp + size_t(nt * GH * KS) * 128, *wu0 = Wp + size_t(Nff / 16 + nt * GH) * KS * 128;
#define AP(g) (ap0 + size_t(g) * KS * 64)
#define WPS(j) ((j) < GH ? wg0 + size_t(j) * KS * 128 : wu0 + size_t((j) - GH) * KS * 128)
    simd<int32_t, 128> acc[GM][GN];
    _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++) acc[g][j] = 0;
    simd<int32_t, 64> a[2][GM]; simd<int32_t, 128> b[2][GN];
    _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = BL(64, AP(g));
    _Pragma("unroll") for (int j = 0; j < GN; j++) b[0][j] = BL(128, WPS(j));
    for (int ks = 0; ks < KS; ks += 2) {
      _Pragma("unroll") for (int g = 0; g < GM; g++) a[1][g] = BL(64, AP(g) + size_t(ks + 1) * 64);
      _Pragma("unroll") for (int j = 0; j < GN; j++) b[1][j] = BL(128, WPS(j) + size_t(ks + 1) * 128);
      _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++)
        acc[g][j] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, XG_PT, XG_PT>(acc[g][j], b[0][j], a[0][g]);
      if (ks + 2 < KS) {
        _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = BL(64, AP(g) + size_t(ks + 2) * 64);
        _Pragma("unroll") for (int j = 0; j < GN; j++) b[0][j] = BL(128, WPS(j) + size_t(ks + 2) * 128);
      }
      _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++)
        acc[g][j] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, XG_PT, XG_PT>(acc[g][j], b[1][j], a[1][g]);
    }
    int colb = nt * GH * 16;
    simd<float, GH * 16> swg, swu;
    _Pragma("unroll") for (int j = 0; j < GH; j++) { swg.template select<16, 1>(j * 16) = block_load<float, 16>(sw + colb + j * 16); swu.template select<16, 1>(j * 16) = block_load<float, 16>(sw + Nff + colb + j * 16); }
    _Pragma("unroll") for (int g = 0; g < GM; g++) {
      int row0 = (mt * GM + g) * 8; simd<float, 8> sav = block_load<float, 8>(sa + row0);
      _Pragma("unroll") for (int r = 0; r < 8; r++) {
        simd<float, GH * 16> og, ou;
        _Pragma("unroll") for (int j = 0; j < GH; j++) {
          og.template select<16, 1>(j * 16) = simd<float, 16>(acc[g][j].template select<16, 1>(r * 16));
          ou.template select<16, 1>(j * 16) = simd<float, 16>(acc[g][j + GH].template select<16, 1>(r * 16));
        }
        og = convert<float>(convert<bf16>(og * swg * float(sav[r]))); ou = convert<float>(convert<bf16>(ou * swu * float(sav[r])));
        simd<float, GH * 16> e = __ESIMD_NS::exp<float, GH * 16>(-og);
        simd<float, GH * 16> sg = convert<float>(convert<bf16>(og / (1.f + e)));
        block_store<bf16, GH * 16>(out + size_t(row0 + r) * Nff + colb, convert<bf16>(sg * ou));
      }
    }
#undef WPS
  }
};
extern "C" int xg_gemm_sw(void *qp, const void *Ap, const void *Wp, const void *sa, const void *sw, void *out, int M, int Nff, int K) {
  if (M % (8 * GM) || Nff % (16 * GN / 2) || K % 64 || GN % 2) return 1;
  queue &q = *(queue *)qp; int NT = Nff / (16 * GN / 2), MT = M / (8 * GM), total = NT * MT;
  size_t g = (size_t(total) + LWG - 1) / LWG * LWG;
  q.submit([&](handler &h) {
    XGS k{(const int32_t *)Ap, (const int32_t *)Wp, (const float *)sa, (const float *)sw, (bf16 *)out, M, Nff, K, NT, total};
    h.parallel_for(nd_range<1>(range<1>(g), range<1>(LWG)), k);
  });
  return 0;
}

// ---- activation quantisation + DPAS packing: x bf16 [M][K] (K % 256 == 0) -> A8p [Mpad/8][K/32][r=8][dw=8], sa[Mpad]; rows >= M are zero (scale 1).
// same math as the Triton _quant_rows: s = max(amax/127, 1e-30); q = clamp(floor(x/s + 0.5), -128, 127)
struct XQ {
  const bf16 *x; int32_t *Ap; float *sa; int M, K, nmg;
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int row = it.get_global_id(0); if (row >= nmg * 8) return;
    int KS = K / 32, mg = row / 8, r = row % 8;
    {
      if (row >= M) {
        simd<int32_t, 8> z = 0;
        for (int kb = 0; kb < KS; kb++) block_store<int32_t, 8>(Ap + (size_t(mg * KS + kb) * 8 + r) * 8, z);
        sa[row] = 1.f; return;
      }
      const bf16 *xr = x + size_t(row) * K;
      simd<float, 256> amx = 0.f;
      for (int k = 0; k < K; k += 256) { simd<float, 256> v = convert<float>(block_load<bf16, 256>(xr + k)); amx = max(amx, abs(v)); }
      float s = hmax<float>(amx) / 127.f; s = s > 1e-30f ? s : 1e-30f; float inv = 1.f / s;
      for (int k = 0; k < K; k += 256) {
        simd<float, 256> v = convert<float>(block_load<bf16, 256>(xr + k));
        simd<float, 256> f = __ESIMD_NS::floor<float, 256>(v * inv + 0.5f); f = max(min(f, 127.f), -128.f);
        simd<int8_t, 256> qi = convert<int8_t>(convert<int32_t>(f));
        simd<int32_t, 64> d = qi.template bit_cast_view<int32_t>();
        int kb0 = k / 32;
        _Pragma("unroll") for (int i = 0; i < 8; i++) block_store<int32_t, 8>(Ap + (size_t(mg * KS + kb0 + i) * 8 + r) * 8, d.template select<8, 1>(i * 8));
      }
      sa[row] = s;
    }
  }
};
extern "C" int xg_quant(void *qp, const void *x, void *Ap, void *sa, int M, int Mpad, int K) {
  if (K % 256 || Mpad % 8) return 1;
  queue &q = *(queue *)qp; int nmg = Mpad / 8; size_t g = size_t(nmg) * 8;
  q.submit([&](handler &h) { XQ k{(const bf16 *)x, (int32_t *)Ap, (float *)sa, M, K, nmg}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}

// ---- INT4 activation quantisation + DPAS packing: x bf16 [M][K] (K % 512 == 0, logical) -> A4p laid out as the int8 slab with K/2 bytes: [Mpad/8][K/64][r=8][dw=8] (8 nibbles/dword along K), sa[Mpad]. q in [-8,7], s = amax/7.
struct XQ4 {
  const bf16 *x; int32_t *Ap; float *sa; int M, K, nmg;
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int row = it.get_global_id(0); if (row >= nmg * 8) return;
    int KS = K / 64, mg = row / 8, r = row % 8;
    if (row >= M) { simd<int32_t, 8> z = 0; for (int kb = 0; kb < KS; kb++) block_store<int32_t, 8>(Ap + (size_t(mg * KS + kb) * 8 + r) * 8, z); sa[row] = 1.f; return; }
    const bf16 *xr = x + size_t(row) * K;
    simd<float, 256> amx = 0.f;
    for (int k = 0; k < K; k += 256) { simd<float, 256> v = convert<float>(block_load<bf16, 256>(xr + k)); amx = max(amx, abs(v)); }
    float s = hmax<float>(amx) / 7.f; s = s > 1e-30f ? s : 1e-30f; float inv = 1.f / s;
    for (int k = 0; k < K; k += 256) {
      simd<float, 256> v = convert<float>(block_load<bf16, 256>(xr + k));
      simd<float, 256> f = __ESIMD_NS::floor<float, 256>(v * inv + 0.5f); f = max(min(f, 7.f), -8.f);
      simd<uint32_t, 256> u = convert<uint32_t>(convert<int32_t>(f)) & 0xFu;
      simd<uint32_t, 32> d = 0;
#pragma unroll
      for (int i = 0; i < 8; i++) d |= (u.template select<32, 8>(i) << (4 * i));
      int kb0 = k / 64;
#pragma unroll
      for (int i = 0; i < 4; i++) block_store<int32_t, 8>(Ap + (size_t(mg * KS + kb0 + i) * 8 + r) * 8, d.template select<8, 1>(i * 8).template bit_cast_view<int32_t>());
    }
    sa[row] = s;
  }
};
extern "C" int xg_quant4(void *qp, const void *x, void *Ap, void *sa, int M, int Mpad, int K) {
  if (K % 256 || Mpad % 8) return 1;
  queue &q = *(queue *)qp; int nmg = Mpad / 8; size_t g = size_t(nmg) * 8;
  q.submit([&](handler &h) { XQ4 k{(const bf16 *)x, (int32_t *)Ap, (float *)sa, M, K, nmg}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}

#ifdef S4
// ---- K-group-64 W4A4: per-token scale per 64-element K group (= exactly one s4 dpas). Activation scales sag[mg][kb][r] (float, kb = K/64), weights keep one scale per output row (sw, epilogue).
// out[row][col] = sw[col] * sum_kb sag[row][kb] * dot_int4(row, col, kb) + bias[col]; every dpas starts from a zero int32 accumulator, is converted to float and accumulated with the group scale (ALU work inside the K loop).
struct XG64 {
  const int32_t *Ap, *Wp; const float *sag, *sw, *bias; bf16 *out; int M, N, K, NT, total;
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int tid = it.get_global_id(0); if (tid >= total) return;
    int MT = total / NT, blk = tid / (SMR * NT), idx = tid % (SMR * NT), msz = min(SMR, MT - blk * SMR);
    int mt = blk * SMR + idx % msz, nt = idx / msz, KS = K / 32;
    const int32_t *ap0 = Ap + size_t(mt * GM * KS) * 64, *wp0 = Wp + size_t(nt * GN * KS) * 128; const float *sg0 = sag + size_t(mt * GM) * KS * 8;
    simd<float, 128> accf[GM][GN];
    _Pragma("unroll") for (int g = 0; g < GM; g++) for (int j = 0; j < GN; j++) accf[g][j] = 0;
    simd<int32_t, 64> a[2][GM]; simd<int32_t, 128> b[2][GN]; simd<int32_t, 128> zero = 0;
    _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = block_load<int32_t, 64>(AP(g));
    _Pragma("unroll") for (int j = 0; j < GN; j++) b[0][j] = block_load<int32_t, 128>(WP(j));
    for (int ks = 0; ks < KS; ks += 2) {
      _Pragma("unroll") for (int g = 0; g < GM; g++) a[1][g] = block_load<int32_t, 64>(AP(g) + size_t(ks + 1) * 64);
      _Pragma("unroll") for (int j = 0; j < GN; j++) b[1][j] = block_load<int32_t, 128>(WP(j) + size_t(ks + 1) * 128);
      _Pragma("unroll") for (int g = 0; g < GM; g++) {
        simd<float, 8> sv = block_load<float, 8>(sg0 + (size_t(g) * KS + ks) * 8); simd<float, 128> rs = sv.template replicate_vs_w_hs<8, 1, 16, 0>(0);
        _Pragma("unroll") for (int j = 0; j < GN; j++) { simd<int32_t, 128> t = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, XG_PT, XG_PT>(zero, b[0][j], a[0][g]); accf[g][j] += convert<float>(t) * rs; }
      }
      if (ks + 2 < KS) {
        _Pragma("unroll") for (int g = 0; g < GM; g++) a[0][g] = block_load<int32_t, 64>(AP(g) + size_t(ks + 2) * 64);
        _Pragma("unroll") for (int j = 0; j < GN; j++) b[0][j] = block_load<int32_t, 128>(WP(j) + size_t(ks + 2) * 128);
      }
      _Pragma("unroll") for (int g = 0; g < GM; g++) {
        simd<float, 8> sv = block_load<float, 8>(sg0 + (size_t(g) * KS + ks + 1) * 8); simd<float, 128> rs = sv.template replicate_vs_w_hs<8, 1, 16, 0>(0);
        _Pragma("unroll") for (int j = 0; j < GN; j++) { simd<int32_t, 128> t = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, XG_PT, XG_PT>(zero, b[1][j], a[1][g]); accf[g][j] += convert<float>(t) * rs; }
      }
    }
    int colb = nt * GN * 16; simd<float, GN * 16> swv, bv;
    _Pragma("unroll") for (int j = 0; j < GN; j++) { swv.template select<16, 1>(j * 16) = block_load<float, 16>(sw + colb + j * 16); bv.template select<16, 1>(j * 16) = bias ? simd<float, 16>(block_load<float, 16>(bias + colb + j * 16)) : simd<float, 16>(0.f); }
    _Pragma("unroll") for (int g = 0; g < GM; g++) {
      int row0 = (mt * GM + g) * 8;
      _Pragma("unroll") for (int r = 0; r < 8; r++) {
        simd<float, GN * 16> o;
        _Pragma("unroll") for (int j = 0; j < GN; j++) o.template select<16, 1>(j * 16) = accf[g][j].template select<16, 1>(r * 16);
        o = o * swv + bv; block_store<bf16, GN * 16>(out + size_t(row0 + r) * N + colb, convert<bf16>(o));
      }
    }
  }
};
extern "C" int xg_gemm_g64(void *qp, const void *Ap, const void *Wp, const void *sag, const void *sw, const void *bias, void *out, int M, int N, int K) {
  if (M % (8 * GM) || N % (16 * GN) || K % 64) return 1;
  queue &q = *(queue *)qp; int NT = N / (16 * GN), MT = M / (8 * GM), total = NT * MT; size_t g = (size_t(total) + LWG - 1) / LWG * LWG;
  q.submit([&](handler &h) { XG64 k{(const int32_t *)Ap, (const int32_t *)Wp, (const float *)sag, (const float *)sw, (const float *)bias, (bf16 *)out, M, N, K, NT, total}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(LWG)), k); });
  return 0;
}
// ---- INT4 quantise + pack with a scale per 64-K group: s = max(amax_group * clip / 7, 1e-30), q = clamp(floor(v/s + .5), -8, 7). Rows >= M: zero words, scale 1.
struct XQ4G {
  const bf16 *x; int32_t *Ap; float *sag; int M, K, nmg; float clip;
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int row = it.get_global_id(0); if (row >= nmg * 8) return;
    int KS = K / 64, mg = row / 8, r = row % 8;
    for (int kb = 0; kb < KS; kb++) {
      size_t o = (size_t(mg * KS + kb) * 8 + r);
      if (row >= M) { simd<int32_t, 8> z = 0; block_store<int32_t, 8>(Ap + o * 8, z); sag[o] = 1.f; continue; }
      simd<float, 64> v = convert<float>(block_load<bf16, 64>(x + size_t(row) * K + kb * 64));
      float s = hmax<float>(abs(v)) * clip / 7.f; s = s > 1e-30f ? s : 1e-30f; float inv = 1.f / s;
      simd<float, 64> f = __ESIMD_NS::floor<float, 64>(v * inv + 0.5f); f = max(min(f, 7.f), -8.f);
      simd<uint32_t, 64> u = convert<uint32_t>(convert<int32_t>(f)) & 0xFu; simd<uint32_t, 8> d = 0;
      _Pragma("unroll") for (int i = 0; i < 8; i++) d |= (u.template select<8, 8>(i) << (4 * i));
      block_store<int32_t, 8>(Ap + o * 8, d.template bit_cast_view<int32_t>()); sag[o] = s;
    }
  }
};
extern "C" int xg_quant4g(void *qp, const void *x, void *Ap, void *sag, int M, int Mpad, int K, float clip) {
  if (K % 64 || Mpad % 8) return 1;
  queue &q = *(queue *)qp; int nmg = Mpad / 8; size_t g = size_t(nmg) * 8;
  q.submit([&](handler &h) { XQ4G k{(const bf16 *)x, (int32_t *)Ap, (float *)sag, M, K, nmg, clip}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}
#endif
