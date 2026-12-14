// F1: fused RMSNorm -> modulate (scale/shift per modality row) -> ConvRot Hadamard(256) -> row INT8 quant + DPAS packing (A8p, sa).
// Replaces: F.rms_norm, h.mul_(1+scale).add_(shift) per segment, torch.matmul(h, H256), _quant_rows/xg_quant. One thread per row, 3 passes over the row
// (sum of squares; amax of rotated values; quantise+store) -- the row (10.7 KB) stays in L1/L2, HBM traffic = 1 read of x + 0.5 write.
// bf16 intermediate roundings mimic the torch path: rms_norm out (bf16), h*sc1 (bf16), +sh (bf16), Hadamard matmul out (bf16), then quant.
// sc1 = bf16(1 + bf16(scale)) and sh = bf16(shift) tables [R][K] are prepared by the caller. K % 256 == 0, Mpad % 8 == 0.
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
using namespace sycl; using namespace sycl::ext::intel::esimd;
using bf16 = sycl::ext::oneapi::bfloat16;
namespace xmx = sycl::ext::intel::esimd::xmx; using PT = xmx::dpas_argument_type;
// Hadamard256 as H16 (x) H16 on XMX for one 256-chunk given as two A-operand tiles X0,X1 (bf16 pairs, row-major 16x16); result rounded to bf16 (like torch matmul output) in fp32 registers.
static inline void had_dpas(simd<int32_t, 64> X0, simd<int32_t, 64> X1, const simd<int32_t, 128> &Bh, const simd<int32_t, 64> &A0, const simd<int32_t, 64> &A1, simd<float, 128> &Y0, simd<float, 128> &Y1) {
  simd<float, 128> Z0 = 0.f, Z1 = 0.f;
  Z0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Z0, Bh, X0);
  Z1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Z1, Bh, X1);
  simd<bf16, 256> zh, zl;
#pragma unroll
  for (int p = 0; p < 8; p++) {
#pragma unroll
    for (int e = 0; e < 2; e++) {
      const int k = 2 * p + e; simd<float, 16> z = (k < 8) ? simd<float, 16>(Z0.template select<16, 1>(k * 16)) : simd<float, 16>(Z1.template select<16, 1>((k - 8) * 16));
      simd<bf16, 16> h = convert<bf16>(z); simd<float, 16> r = z - convert<float>(h);
      zh.template select<16, 2>(p * 32 + e) = h; zl.template select<16, 2>(p * 32 + e) = convert<bf16>(r);
    }
  }
  simd<int32_t, 128> Bz = zh.template bit_cast_view<int32_t>(), Bl = zl.template bit_cast_view<int32_t>();
  Y0 = 0.f; Y1 = 0.f;
  Y0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y0, Bz, A0); Y1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y1, Bz, A1);
  Y0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y0, Bl, A0); Y1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y1, Bl, A1);
  simd<bf16, 128> t0 = convert<bf16>(Y0), t1 = convert<bf16>(Y1); Y0 = convert<float>(t0); Y1 = convert<float>(t1);
}
struct F1 {
  const bf16 *x, *w, *sc1, *sh; const int32_t *midx; int32_t *Ap; float *sa; int M, K, nmg; float eps; const int32_t *hb = nullptr;
  static inline simd<float, 256> rbf(simd<float, 256> v) { simd<bf16, 256> t = convert<bf16>(v); return convert<float>(t); }
  static inline void h4(simd<float, 64> &a, simd<float, 64> &b, simd<float, 64> &c, simd<float, 64> &d) {
    simd<float, 64> y0 = a + b + c - d, y1 = a + b - c + d, y2 = a - b + c + d, y3 = b + c + d - a; a = y0; b = y1; c = y2; d = y3;
  }
  // x_chunk (256 floats, after modulation) -> Hadamard(256)/16, rounded to bf16 like the torch matmul output
  static inline simd<float, 256> had(simd<float, 256> v) {
    auto m = v.template bit_cast_view<float>().template bit_cast_view<float, 16, 16>();
    simd<float, 64> a, b, c, d;
    a = m.template select<16, 1, 4, 4>(0, 0); b = m.template select<16, 1, 4, 4>(0, 1); c = m.template select<16, 1, 4, 4>(0, 2); d = m.template select<16, 1, 4, 4>(0, 3); h4(a, b, c, d);
    m.template select<16, 1, 4, 4>(0, 0) = a; m.template select<16, 1, 4, 4>(0, 1) = b; m.template select<16, 1, 4, 4>(0, 2) = c; m.template select<16, 1, 4, 4>(0, 3) = d;
    a = m.template select<16, 1, 4, 1>(0, 0); b = m.template select<16, 1, 4, 1>(0, 4); c = m.template select<16, 1, 4, 1>(0, 8); d = m.template select<16, 1, 4, 1>(0, 12); h4(a, b, c, d);
    m.template select<16, 1, 4, 1>(0, 0) = a; m.template select<16, 1, 4, 1>(0, 4) = b; m.template select<16, 1, 4, 1>(0, 8) = c; m.template select<16, 1, 4, 1>(0, 12) = d;
    a = m.template select<4, 4, 16, 1>(0, 0); b = m.template select<4, 4, 16, 1>(1, 0); c = m.template select<4, 4, 16, 1>(2, 0); d = m.template select<4, 4, 16, 1>(3, 0); h4(a, b, c, d);
    m.template select<4, 4, 16, 1>(0, 0) = a; m.template select<4, 4, 16, 1>(1, 0) = b; m.template select<4, 4, 16, 1>(2, 0) = c; m.template select<4, 4, 16, 1>(3, 0) = d;
    a = m.template select<4, 1, 16, 1>(0, 0); b = m.template select<4, 1, 16, 1>(4, 0); c = m.template select<4, 1, 16, 1>(8, 0); d = m.template select<4, 1, 16, 1>(12, 0); h4(a, b, c, d);
    m.template select<4, 1, 16, 1>(0, 0) = a; m.template select<4, 1, 16, 1>(4, 0) = b; m.template select<4, 1, 16, 1>(8, 0) = c; m.template select<4, 1, 16, 1>(12, 0) = d;
    return rbf(v * 0.0625f);
  }
  inline simd<float, 256> chunk(const bf16 *xr, const bf16 *scr, const bf16 *shr, float rstd, int k) const {
    simd<float, 256> v = convert<float>(block_load<bf16, 256>(xr + k)), wv = convert<float>(block_load<bf16, 256>(w + k));
    v = rbf(v * rstd * wv);
    v = rbf(v * convert<float>(block_load<bf16, 256>(scr + k)));
    v = rbf(v + convert<float>(block_load<bf16, 256>(shr + k)));
    if (hb) {
      simd<bf16, 256> vb = convert<bf16>(v); simd<int32_t, 128> vi = vb.template bit_cast_view<int32_t>();
      simd<int32_t, 128> Bh = block_load<int32_t, 128>(hb); simd<int32_t, 64> A0 = block_load<int32_t, 64>(hb + 128), A1 = block_load<int32_t, 64>(hb + 192);
      simd<float, 128> Y0, Y1; had_dpas(vi.template select<64, 1>(0), vi.template select<64, 1>(64), Bh, A0, A1, Y0, Y1);
      simd<float, 256> y; y.template select<128, 1>(0) = Y0; y.template select<128, 1>(128) = Y1; return y;
    }
    return had(v);
  }
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int row = it.get_global_id(0); if (row >= nmg * 8) return;
    int KS = K / 32, mg = row / 8, r = row % 8;
    if (row >= M) {
      simd<int32_t, 8> z = 0;
      for (int kb = 0; kb < KS; kb++) block_store<int32_t, 8>(Ap + (size_t(mg * KS + kb) * 8 + r) * 8, z);
      sa[row] = 1.f; return;
    }
    const bf16 *xr = x + size_t(row) * K, *scr = sc1 + size_t(midx[row]) * K, *shr = sh + size_t(midx[row]) * K;
    simd<float, 256> ss = 0.f;
    for (int k = 0; k < K; k += 256) { simd<float, 256> v = convert<float>(block_load<bf16, 256>(xr + k)); ss += v * v; }
    float rstd = 1.f / sqrt(reduce<float>(ss, std::plus<>()) / K + eps);
    simd<float, 256> amx = 0.f;
    for (int k = 0; k < K; k += 256) amx = max(amx, abs(chunk(xr, scr, shr, rstd, k)));
    float s = hmax<float>(amx) / 127.f; s = s > 1e-30f ? s : 1e-30f; float inv = 1.f / s;
    for (int k = 0; k < K; k += 256) {
      simd<float, 256> v = chunk(xr, scr, shr, rstd, k);
      simd<float, 256> f = __ESIMD_NS::floor<float, 256>(v * inv + 0.5f); f = max(min(f, 127.f), -128.f);
      simd<int8_t, 256> qi = convert<int8_t>(convert<int32_t>(f));
      simd<int32_t, 64> d = qi.template bit_cast_view<int32_t>();
      int kb0 = k / 32;
      _Pragma("unroll") for (int i = 0; i < 8; i++) block_store<int32_t, 8>(Ap + (size_t(mg * KS + kb0 + i) * 8 + r) * 8, d.template select<8, 1>(i * 8));
    }
    sa[row] = s;
  }
};
extern "C" int f1_prep(void *qp, const void *x, const void *w, const void *sc1, const void *sh, const void *midx, void *Ap, void *sa, int M, int Mpad, int K, float eps) {
  if (K % 256 || Mpad % 8) return 1;
  queue &q = *(queue *)qp; int nmg = Mpad / 8; size_t g = size_t(nmg) * 8;
  q.submit([&](handler &h) { F1 k{(const bf16 *)x, (const bf16 *)w, (const bf16 *)sc1, (const bf16 *)sh, (const int32_t *)midx, (int32_t *)Ap, (float *)sa, M, K, nmg, eps}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}

// HQ: ConvRot Hadamard(256) + row INT8 quant, row-major output (for torch._int_mm): replaces torch.matmul(x, H) + the _quant_rows kernel on the layers that F1 does not feed (out_proj, fc2).
struct HQ {
  const bf16 *x; int8_t *q; float *sa; int M, K;
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int row = it.get_global_id(0); if (row >= M) return;
    const bf16 *xr = x + size_t(row) * K; int8_t *qr = q + size_t(row) * K;
    simd<float, 256> amx = 0.f;
    _Pragma("unroll 4") for (int k = 0; k < K; k += 256) amx = max(amx, abs(F1::had(convert<float>(block_load<bf16, 256>(xr + k)))));
    float s = hmax<float>(amx) / 127.f; s = s > 1e-30f ? s : 1e-30f; float inv = 1.f / s;
    _Pragma("unroll 4") for (int k = 0; k < K; k += 256) {
      simd<float, 256> v = F1::had(convert<float>(block_load<bf16, 256>(xr + k)));
      simd<float, 256> f = __ESIMD_NS::floor<float, 256>(v * inv + 0.5f); f = max(min(f, 127.f), -128.f);
      block_store<int8_t, 256>(qr + k, convert<int8_t>(convert<int32_t>(f)));
    }
    sa[row] = s;
  }
};
extern "C" int hq_prep(void *qp, const void *x, void *q, void *sa, int M, int K) {
  if (K % 256) return 1;
  queue &qu = *(queue *)qp; size_t g = (size_t(M) + 7) / 8 * 8;
  qu.submit([&](handler &h) { HQ k{(const bf16 *)x, (int8_t *)q, (float *)sa, M, K}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}

// HQ2: Hadamard256 = H16 (x) H16 on the XMX pipe. A 256-chunk is the 16x16 matrix X (row-major, exactly the DPAS A layout); Y = H16 X H16:
//   stage 1  Z = X.H16   (A = X tile, B = H16 in VNNI)          -> fp32 C tiles
//   stage 2  Y = H16.Z   (A = H16 rows, B = Z in VNNI built from the C registers, Z split into bf16 hi+lo for ~16-bit precision) -> fp32 C tiles
// no transposes: row r of the C tile is a register, VNNI pairs are formed by two strided register writes. Output tiles are rounded to bf16 (like the torch matmul) then quantised.
struct HQ2 {
  const bf16 *x; int8_t *q; float *sa; const int32_t *hb; int M, K;   // hb: [0,128) H16 as B (VNNI), [128,256) H16 row-major as A
  inline void chunk(const bf16 *xr, simd<int32_t, 128> &Bh, simd<int32_t, 64> &A0, simd<int32_t, 64> &A1, simd<float, 128> &Y0, simd<float, 128> &Y1) const {
    const int32_t *xi = (const int32_t *)xr;
    simd<int32_t, 64> X0 = block_load<int32_t, 64>(xi), X1 = block_load<int32_t, 64>(xi + 64);
    simd<float, 128> Z0 = 0.f, Z1 = 0.f;
    Z0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Z0, Bh, X0);
    Z1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Z1, Bh, X1);
    simd<bf16, 256> zh, zl;
#pragma unroll
    for (int p = 0; p < 8; p++) {
#pragma unroll
      for (int e = 0; e < 2; e++) {
        const int k = 2 * p + e; simd<float, 16> z = (k < 8) ? simd<float, 16>(Z0.template select<16, 1>(k * 16)) : simd<float, 16>(Z1.template select<16, 1>((k - 8) * 16));
        simd<bf16, 16> h = convert<bf16>(z); simd<float, 16> r = z - convert<float>(h);
        zh.template select<16, 2>(p * 32 + e) = h; zl.template select<16, 2>(p * 32 + e) = convert<bf16>(r);
      }
    }
    simd<int32_t, 128> Bz = zh.template bit_cast_view<int32_t>(), Bl = zl.template bit_cast_view<int32_t>();
    Y0 = 0.f; Y1 = 0.f;
    Y0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y0, Bz, A0); Y1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y1, Bz, A1);
    Y0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y0, Bl, A0); Y1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y1, Bl, A1);
    { simd<bf16, 128> t0 = convert<bf16>(Y0), t1 = convert<bf16>(Y1); Y0 = convert<float>(t0); Y1 = convert<float>(t1); }
  }
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int row = it.get_global_id(0); if (row >= M) return;
    simd<int32_t, 128> Bh = block_load<int32_t, 128>(hb); simd<int32_t, 64> A0 = block_load<int32_t, 64>(hb + 128), A1 = block_load<int32_t, 64>(hb + 192);
    const bf16 *xr = x + size_t(row) * K; int8_t *qr = q + size_t(row) * K;
    simd<float, 128> Y0, Y1, amx0 = 0.f, amx1 = 0.f;
    for (int k = 0; k < K; k += 256) { chunk(xr + k, Bh, A0, A1, Y0, Y1); amx0 = max(amx0, abs(Y0)); amx1 = max(amx1, abs(Y1)); }
    float s = hmax<float>(max(amx0, amx1)) / 127.f; s = s > 1e-30f ? s : 1e-30f; float inv = 1.f / s;
    for (int k = 0; k < K; k += 256) {
      chunk(xr + k, Bh, A0, A1, Y0, Y1);
      simd<float, 256> v; v.template select<128, 1>(0) = Y0; v.template select<128, 1>(128) = Y1;
      simd<float, 256> f = __ESIMD_NS::floor<float, 256>(v * inv + 0.5f); f = max(min(f, 127.f), -128.f);
      block_store<int8_t, 256>(qr + k, convert<int8_t>(convert<int32_t>(f)));
    }
    sa[row] = s;
  }
};
extern "C" int hq2_prep(void *qp, const void *x, void *q, void *sa, const void *hb, int M, int K) {
  if (K % 256) return 1;
  queue &qu = *(queue *)qp; size_t g = (size_t(M) + 7) / 8 * 8;
  qu.submit([&](handler &h) { HQ2 k{(const bf16 *)x, (int8_t *)q, (float *)sa, (const int32_t *)hb, M, K}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}

// HQ2S: same as HQ2 but the input row is [gate | up] (row stride 2K): x = bf16(bf16(silu(gate)) * up) is formed in registers (== silu(gate).mul_(up) of the bf16 torch path), so the K-wide
// swiglu tensor is never written/read. Rotation, rounding and quantisation are the HQ2 ones, unchanged.
struct HQ2S {
  const bf16 *x; int8_t *q; float *sa; const int32_t *hb; int M, K;
  inline void chunk(const bf16 *gr, const bf16 *ur, simd<int32_t, 128> &Bh, simd<int32_t, 64> &A0, simd<int32_t, 64> &A1, simd<float, 128> &Y0, simd<float, 128> &Y1) const {
    simd<float, 256> g = convert<float>(block_load<bf16, 256>(gr)); simd<float, 256> u = convert<float>(block_load<bf16, 256>(ur));
    simd<float, 256> e = __ESIMD_NS::exp<float, 256>(-g); simd<bf16, 256> sg = convert<bf16>(g / (1.f + e));
    simd<bf16, 256> xb = convert<bf16>(convert<float>(sg) * u);
    simd<int32_t, 128> xi = xb.template bit_cast_view<int32_t>();
    simd<int32_t, 64> X0 = xi.template select<64, 1>(0), X1 = xi.template select<64, 1>(64);
    simd<float, 128> Z0 = 0.f, Z1 = 0.f;
    Z0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Z0, Bh, X0);
    Z1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Z1, Bh, X1);
    simd<bf16, 256> zh, zl;
#pragma unroll
    for (int p = 0; p < 8; p++) {
#pragma unroll
      for (int ee = 0; ee < 2; ee++) {
        const int k = 2 * p + ee; simd<float, 16> z = (k < 8) ? simd<float, 16>(Z0.template select<16, 1>(k * 16)) : simd<float, 16>(Z1.template select<16, 1>((k - 8) * 16));
        simd<bf16, 16> h = convert<bf16>(z); simd<float, 16> r = z - convert<float>(h);
        zh.template select<16, 2>(p * 32 + ee) = h; zl.template select<16, 2>(p * 32 + ee) = convert<bf16>(r);
      }
    }
    simd<int32_t, 128> Bz = zh.template bit_cast_view<int32_t>(), Bl = zl.template bit_cast_view<int32_t>();
    Y0 = 0.f; Y1 = 0.f;
    Y0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y0, Bz, A0); Y1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y1, Bz, A1);
    Y0 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y0, Bl, A0); Y1 = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Y1, Bl, A1);
    { simd<bf16, 128> t0 = convert<bf16>(Y0), t1 = convert<bf16>(Y1); Y0 = convert<float>(t0); Y1 = convert<float>(t1); }
  }
  void operator()(nd_item<1> it) const SYCL_ESIMD_KERNEL {
    int row = it.get_global_id(0); if (row >= M) return;
    simd<int32_t, 128> Bh = block_load<int32_t, 128>(hb); simd<int32_t, 64> A0 = block_load<int32_t, 64>(hb + 128), A1 = block_load<int32_t, 64>(hb + 192);
    const bf16 *gr = x + size_t(row) * 2 * K, *ur = gr + K; int8_t *qr = q + size_t(row) * K;
    simd<float, 128> Y0, Y1, amx0 = 0.f, amx1 = 0.f;
    for (int k = 0; k < K; k += 256) { chunk(gr + k, ur + k, Bh, A0, A1, Y0, Y1); amx0 = max(amx0, abs(Y0)); amx1 = max(amx1, abs(Y1)); }
    float s = hmax<float>(max(amx0, amx1)) / 127.f; s = s > 1e-30f ? s : 1e-30f; float inv = 1.f / s;
    for (int k = 0; k < K; k += 256) {
      chunk(gr + k, ur + k, Bh, A0, A1, Y0, Y1);
      simd<float, 256> v; v.template select<128, 1>(0) = Y0; v.template select<128, 1>(128) = Y1;
      simd<float, 256> f = __ESIMD_NS::floor<float, 256>(v * inv + 0.5f); f = max(min(f, 127.f), -128.f);
      block_store<int8_t, 256>(qr + k, convert<int8_t>(convert<int32_t>(f)));
    }
    sa[row] = s;
  }
};
// x: [M][2K] bf16 ([gate|up] per row), K = width after swiglu
extern "C" int hq2s_prep(void *qp, const void *x, void *q, void *sa, const void *hb, int M, int K) {
  if (K % 256) return 1;
  queue &qu = *(queue *)qp; size_t g = (size_t(M) + 7) / 8 * 8;
  qu.submit([&](handler &h) { HQ2S k{(const bf16 *)x, (int8_t *)q, (float *)sa, (const int32_t *)hb, M, K}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}

extern "C" int f1_prep2(void *qp, const void *x, const void *w, const void *sc1, const void *sh, const void *midx, void *Ap, void *sa, const void *hb, int M, int Mpad, int K, float eps) {
  if (K % 256 || Mpad % 8) return 1;
  queue &q = *(queue *)qp; int nmg = Mpad / 8; size_t g = size_t(nmg) * 8;
  q.submit([&](handler &h) { F1 k{(const bf16 *)x, (const bf16 *)w, (const bf16 *)sc1, (const bf16 *)sh, (const int32_t *)midx, (int32_t *)Ap, (float *)sa, M, K, nmg, eps, (const int32_t *)hb}; h.parallel_for(nd_range<1>(range<1>(g), range<1>(8)), k); });
  return 0;
}
