// Tile SELECTOR for FAT-native sparse attention (Xe2 ESIMD, int8 DPAS).  NOT production.
//   Input  : projected (bilinear d=32) sampled queries / keys, int8, DPAS-ready layouts:
//            PQ [h][g][half][dw=8][n=16] int32 (dword = 4 projected dims of sampled query n), SQ [h][g][half][16] = per-query scale * softmax_scale * log2e
//            PK [h][kb][t*8+r][dw=8]   int32 (key 16kb+8t+r, 4 dims per dword) == int8 [h][Lp][32] contiguous, SKB [h][kb] per-16-key-block scale (keys quantised with ONE scale per block), BK [Lp] bias (0 / -1e30), only read in the tail chunk
//   S^T = K Q^T  (A = K tile 8 keys x 32 dims, B = Q^T 32 dims x 16 queries; ONE int8 K-step): 2 DPAS per 16-key block per 16 sampled queries; C: 8 keys x 16 lanes (queries).
//   Pass A: per-lane max over all keys (int32 vertical max, one float convert per block).   Pass B: l ~ SB-strided key-block sample of sum exp2(s-max) (SB=1 exact).
//   Pass C: p = exp2(s - (max + log2 l)) (normalisation folded into the exponent: ONE mad per row), per block lane-sum, then a 16-block butterfly lane reduction -> MASS[idx][kb] (fp32, 16 contiguous blocks per store).
//   No logits ever leave the registers.  One thread = (head, query group, half of 16 sampled queries).
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <cstdio>
#include <cmath>
using namespace sycl;
using namespace sycl::ext::intel::esimd;
namespace xmx = sycl::ext::intel::esimd::xmx;
using PT = xmx::dpas_argument_type;
#ifndef LWG
#define LWG 8
#endif
#ifndef UNA
#define UNA 8
#endif
#ifndef SA
#define SA 4
#endif
#ifdef ABL_NOEXP
static inline simd<float, 16> EXP2(simd<float, 16> x) { return x; }
#else
static inline simd<float, 16> EXP2(simd<float, 16> x) { return exp2(x); }
#endif
#ifdef SKIPC
#define CEND 16
#else
#define CEND nkb
#endif
#ifndef PD
#define PD 4
#endif
#ifndef QMAXK
#define QMAXK 127.f
#endif
#ifndef LNIT
#define LNIT 14
#endif
#ifndef QHD
#define QHD 2
#endif
#ifndef SB
#define SB 4
#endif
// real kernel: one thread = (head, 128-query group, part); a part handles QH halves of 16 sampled queries, so every K tile load feeds QH x 2 DPAS
template <int QH>
struct SEL2 {
  const int32_t *PQ, *PK; const float *SQ, *SKB, *BK; float *MASS; int G, NH, nkb, kbT;
  template <int W> static inline simd<float, 8> halve(simd<float, 16> x) {
    simd<float, 8> o;
#pragma unroll
    for (int s = 0; s < 8 / W; s++) o.template select<W, 1>(s * W) = x.template select<W, 1>(s * 2 * W) + x.template select<W, 1>(s * 2 * W + W);
    return o;
  }
  template <int W> static inline simd<float, 16> comb(simd<float, 16> a, simd<float, 16> b) { simd<float, 16> r; r.template select<8, 1>(0) = halve<W>(a); r.template select<8, 1>(8) = halve<W>(b); return r; }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL {
    const int idx = int(nit.get_global_id(0)); const int NP = NH / QH; const int h = idx / (G * NP);
    simd<int32_t, 128> qB[QH]; simd<float, 16> sqv[QH];
#pragma unroll
    for (int j = 0; j < QH; j++) { qB[j] = block_load<int32_t, 128>(PQ + size_t(idx * QH + j) * 128); sqv[j] = block_load<float, 16>(SQ + size_t(idx * QH + j) * 16); }
    const int32_t *pk = PK + size_t(h) * nkb * 128; const float *skb = SKB + size_t(h) * nkb;
    auto ldk = [&](int kb) SYCL_ESIMD_FUNCTION { return block_load<int32_t, 128>(pk + size_t(kb < nkb ? kb : nkb - 1) * 128); };
    auto qkt = [&](simd<int32_t, 128> kt, simd<int32_t, 128> (&S)[QH][2]) SYCL_ESIMD_FUNCTION {
      const simd<int32_t, 64> k0 = kt.select<64, 1>(0), k1 = kt.select<64, 1>(64);
#pragma unroll
      for (int j = 0; j < QH; j++) { S[j][0] = 0; S[j][1] = 0; S[j][0] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[j][0], qB[j], k0); S[j][1] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[j][1], qB[j], k1); }
    };
    auto qk = [&](int kb, simd<int32_t, 128> (&S)[QH][2]) SYCL_ESIMD_FUNCTION {
      const simd<int32_t, 64> k0 = block_load<int32_t, 64>(pk + size_t(kb) * 128), k1 = block_load<int32_t, 64>(pk + size_t(kb) * 128 + 64);
#pragma unroll
      for (int j = 0; j < QH; j++) { S[j][0] = 0; S[j][1] = 0; S[j][0] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[j][0], qB[j], k0); S[j][1] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[j][1], qB[j], k1); }
    };
    // ---- pass A: per-lane max over an SA-strided sample of the key blocks (reference only: the normaliser below is relative to it)
    simd<float, 16> mx[QH];
#pragma unroll
    for (int j = 0; j < QH; j++) mx[j] = -INFINITY;
    auto blkmax = [&](int kb_, simd<float, 16> (&r)[QH]) SYCL_ESIMD_FUNCTION {
      simd<int32_t, 128> S[QH][2]; qk(kb_, S); const float sk_ = skb[kb_];
#pragma unroll
      for (int j = 0; j < QH; j++) {
        simd<int32_t, 128> m128 = max(S[j][0], S[j][1]);
        simd<int32_t, 64> m64 = max(simd<int32_t, 64>(m128.select<64, 1>(0)), simd<int32_t, 64>(m128.select<64, 1>(64)));
        simd<int32_t, 32> m32 = max(simd<int32_t, 32>(m64.select<32, 1>(0)), simd<int32_t, 32>(m64.select<32, 1>(32)));
        simd<int32_t, 16> m16 = max(simd<int32_t, 16>(m32.select<16, 1>(0)), simd<int32_t, 16>(m32.select<16, 1>(16)));
        r[j] = convert<float>(m16) * (sqv[j] * sk_);
      }
    };
    int kb = 0;
    for (; kb + SA * UNA <= kbT; kb += SA * UNA) {
      simd<float, 16> r[UNA][QH];
#pragma unroll
      for (int b = 0; b < UNA; b++) blkmax(kb + b * SA, r[b]);
#pragma unroll
      for (int b = 0; b < UNA; b++)
#pragma unroll
        for (int j = 0; j < QH; j++) mx[j] = max(mx[j], r[b][j]);
    }
    for (; kb < kbT; kb += SA) { simd<float, 16> r[QH]; blkmax(kb, r);
#pragma unroll
      for (int j = 0; j < QH; j++) mx[j] = max(mx[j], r[j]); }
    { simd<float, 16> r[QH]; blkmax(kbT - 1, r);
#pragma unroll
      for (int j = 0; j < QH; j++) mx[j] = max(mx[j], r[j]); }
    for (kb = kbT; kb < nkb; kb++) {   // tail: biased rows
      simd<int32_t, 128> S[QH][2]; qk(kb, S);
#pragma unroll
      for (int j = 0; j < QH; j++) { const simd<float, 16> C = sqv[j] * skb[kb];
#pragma unroll
        for (int t = 0; t < 2; t++) { simd<float, 128> Sf = convert<float>(S[j][t]);
#pragma unroll
          for (int r = 0; r < 8; r++) mx[j] = max(mx[j], Sf.template select<16, 1>(r * 16) * C + BK[kb * 16 + t * 8 + r]); } }
    }
    // ---- pass B: normaliser estimate l ~ SB-strided sample of sum exp2(s - mx)
    simd<float, 16> lsum[QH];
#pragma unroll
    for (int j = 0; j < QH; j++) lsum[j] = 0.f;
    for (kb = 0; kb < kbT; kb += SB) {
      simd<int32_t, 128> S[QH][2]; qk(kb, S); const float sk_ = skb[kb];
#pragma unroll
      for (int j = 0; j < QH; j++) { const simd<float, 16> C = sqv[j] * sk_; const simd<float, 16> nm = -mx[j];
#pragma unroll
        for (int t = 0; t < 2; t++) { simd<float, 128> Sf = convert<float>(S[j][t]);
#pragma unroll
          for (int r = 0; r < 8; r++) lsum[j] += exp2(Sf.template select<16, 1>(r * 16) * C + nm); } }
    }
#pragma unroll
    for (int j = 0; j < QH; j++) lsum[j] *= float(SB);
    for (kb = kbT; kb < nkb; kb++) {
      simd<int32_t, 128> S[QH][2]; qk(kb, S);
#pragma unroll
      for (int j = 0; j < QH; j++) { const simd<float, 16> C = sqv[j] * skb[kb];
#pragma unroll
        for (int t = 0; t < 2; t++) { simd<float, 128> Sf = convert<float>(S[j][t]);
#pragma unroll
          for (int r = 0; r < 8; r++) lsum[j] += exp2(Sf.template select<16, 1>(r * 16) * C + BK[kb * 16 + t * 8 + r] - mx[j]); } }
    }
    simd<float, 16> nc[QH];
#pragma unroll
    for (int j = 0; j < QH; j++) nc[j] = -(mx[j] + log2(lsum[j]));
    // ---- pass C: normalised per-block mass, 16 blocks per store
    simd<int32_t, 128> kr[PD];
#pragma unroll
    for (int i = 0; i < PD; i++) kr[i] = ldk(i);
    for (int kb0 = 0; kb0 < CEND; kb0 += 16) {
      simd<float, 16> u[QH][16];
      if (kb0 + 16 <= kbT) {   // branch-free fast chunk (the old per-block branch serialised load -> DPAS -> math per block)
#pragma unroll
        for (int b = 0; b < 16; b++) {
          simd<int32_t, 128> S[QH][2]; qkt(kr[b % PD], S); kr[b % PD] = ldk(kb0 + b + PD); const float sk_ = skb[kb0 + b];
#pragma unroll
          for (int j = 0; j < QH; j++) { const simd<float, 16> C = sqv[j] * sk_; simd<float, 16> a = 0.f;
#pragma unroll
            for (int t = 0; t < 2; t++) { simd<float, 128> Sf = convert<float>(S[j][t]);
#pragma unroll
              for (int r = 0; r < 8; r++) a += EXP2(Sf.template select<16, 1>(r * 16) * C + nc[j]); }
            u[j][b] = a;
          }
        }
      } else {
#pragma unroll
        for (int b = 0; b < 16; b++) {
          simd<int32_t, 128> S[QH][2]; qkt(kr[b % PD], S); kr[b % PD] = ldk(kb0 + b + PD); const float sk_ = skb[kb0 + b];
#pragma unroll
          for (int j = 0; j < QH; j++) { const simd<float, 16> C = sqv[j] * sk_; simd<float, 16> a = 0.f;
#pragma unroll
            for (int t = 0; t < 2; t++) { simd<float, 128> Sf = convert<float>(S[j][t]);
#pragma unroll
              for (int r = 0; r < 8; r++) a += EXP2(Sf.template select<16, 1>(r * 16) * C + nc[j] + BK[(kb0 + b) * 16 + t * 8 + r]); }
            u[j][b] = a;
          }
        }
      }
#pragma unroll
      for (int j = 0; j < QH; j++) {
        simd<float, 16> v1[8], v2[4], v3[2];
#pragma unroll
        for (int i = 0; i < 8; i++) v1[i] = comb<8>(u[j][2 * i], u[j][2 * i + 1]);
#pragma unroll
        for (int i = 0; i < 4; i++) v2[i] = comb<4>(v1[2 * i], v1[2 * i + 1]);
#pragma unroll
        for (int i = 0; i < 2; i++) v3[i] = comb<2>(v2[2 * i], v2[2 * i + 1]);
        block_store<float, 16>(MASS + size_t(idx * QH + j) * nkb + kb0, comb<1>(v3[0], v3[1]));
      }
    }
  }
};

// ---- projection kernels (bilinear d=32), bf16 DPAS.  X = bf16 [rows][srow] (head h at column h*128).  PT = projection matrix packed as bf16 A tiles [h][tile 4][step 8][8 rows(out dims)][8 dwords(16 in dims)].
//   out^T tile (8 out dims x 16 rows) = PT-tile x X^T-step (B operand: lane = row n, dword d = X[row n][16s+2d..+1], gathered), 4 tiles x 8 steps = 32 DPAS per 16 rows.
// keys: one thread per (head, 16-key block): ONE int8 scale per block (max |.| over the 32 dims x 16 keys) -> PK (DPAS A-tile layout: key-major, 8 dwords/key) + SKB.  rows >= Lv are zero.
// queries: one thread per (head, group, half): lane = sampled query (row = g*128 + roff + lane*NH*stride...), per-lane int8 scale (vertical max) -> PQ (B layout [dw][n]) + SQ = scale*sq_mul.
inline simd<float, 16> rnd_(simd<float, 16> x) { return x + merge(simd<float, 16>(0.5f), simd<float, 16>(-0.5f), x >= 0.f); }
static inline simd<int32_t, 128> bgather(const uint16_t *X, simd<uint32_t, 16> boff, int s) {   // B operand of step s: [8 dwords][16 lanes]
  simd<int32_t, 128> b;
#pragma unroll
  for (int d = 0; d < 8; d++) b.template select<16, 1>(d * 16) = gather<int32_t, 16>(reinterpret_cast<const int32_t *>(X), boff + uint32_t((16 * s + 2 * d) * 2));
  return b;
}
struct PROJK {
  const uint16_t *X; const int32_t *PTm; int32_t *PK; float *SKB; long srow; int Lv, nkb;
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL {
    const int id = int(nit.get_global_id(0)); const int h = id / nkb, kb = id % nkb;
    simd<int32_t, 16> lane(0, 1); simd<int32_t, 16> row = kb * 16 + lane; const simd<int32_t, 16> okm = merge(simd<int32_t, 16>(1), simd<int32_t, 16>(0), row < Lv); simd<int32_t, 16> rr = merge(row, simd<int32_t, 16>(Lv - 1), row < Lv);
    simd<uint32_t, 16> boff = (simd<uint32_t, 16>(rr) * uint32_t(srow) + uint32_t(h * 128)) * 2u;
    simd<float, 128> C[4]; for (int t = 0; t < 4; t++) C[t] = 0.f;
    const int32_t *pt = PTm + size_t(h) * 4 * 8 * 64;
#pragma unroll
    for (int s = 0; s < 8; s++) {
      const simd<int32_t, 128> B = bgather(X, boff, s);
#pragma unroll
      for (int t = 0; t < 4; t++) C[t] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(C[t], B, block_load<int32_t, 64>(pt + (t * 8 + s) * 64));
    }
    simd<float, 16> mxl = 0.f;
#pragma unroll
    for (int t = 0; t < 4; t++)
#pragma unroll
      for (int r = 0; r < 8; r++) { C[t].template select<16, 1>(r * 16).merge(simd<float, 16>(0.f), okm == 0); mxl = max(mxl, abs(simd<float, 16>(C[t].template select<16, 1>(r * 16)))); }
    float mxb = 0.f;
#pragma unroll
    for (int i = 0; i < 16; i++) mxb = mxb > float(mxl[i]) ? mxb : float(mxl[i]);
    const float sc = mxb > 0.f ? mxb / QMAXK : 1e-12f; const float inv = 1.f / sc;
    simd<uint32_t, 16> offs = (simd<uint32_t, 16>(lane) + uint32_t((size_t(h) * nkb + kb) * 16)) * 8u * 4u;
#pragma unroll
    for (int t = 0; t < 4; t++) {
      simd<int32_t, 16> qv[8];
#pragma unroll
      for (int r = 0; r < 8; r++) qv[r] = convert<int32_t>(rnd_(simd<float, 16>(C[t].template select<16, 1>(r * 16)) * inv)) & 0xff;
#pragma unroll
      for (int dh = 0; dh < 2; dh++) {   // dword dw = 2t+dh holds out dims 8t+4dh..+3
        simd<int32_t, 16> w = qv[4 * dh] | (qv[4 * dh + 1] << 8) | (qv[4 * dh + 2] << 16) | (qv[4 * dh + 3] << 24);
        scatter<int32_t, 16>(PK, offs + uint32_t((2 * t + dh) * 4), w);
      }
    }
    SKB[size_t(h) * nkb + kb] = sc;
  }
};
struct PROJQ {
  const uint16_t *X; const int32_t *PTm; int32_t *PQ; float *SQ; long srow; int Lv, G, NH, rstride, roff; float sqmul;
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL {
    const int id = int(nit.get_global_id(0)); const int h = id / (G * NH), g = (id / NH) % G, half_ = id % NH;
    simd<int32_t, 16> lane(0, 1); simd<int32_t, 16> row = g * 128 + roff + (lane * NH + half_) * rstride; row = merge(row, simd<int32_t, 16>(Lv - 1), row < Lv);
    simd<uint32_t, 16> boff = (simd<uint32_t, 16>(row) * uint32_t(srow) + uint32_t(h * 128)) * 2u;
    simd<float, 128> C[4]; for (int t = 0; t < 4; t++) C[t] = 0.f;
    const int32_t *pt = PTm + size_t(h) * 4 * 8 * 64;
#pragma unroll
    for (int s = 0; s < 8; s++) {
      const simd<int32_t, 128> B = bgather(X, boff, s);
#pragma unroll
      for (int t = 0; t < 4; t++) C[t] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(C[t], B, block_load<int32_t, 64>(pt + (t * 8 + s) * 64));
    }
    simd<float, 16> mxl = 0.f;
#pragma unroll
    for (int t = 0; t < 4; t++)
#pragma unroll
      for (int r = 0; r < 8; r++) mxl = max(mxl, abs(simd<float, 16>(C[t].template select<16, 1>(r * 16))));
    const simd<float, 16> sc = merge(mxl / QMAXK, simd<float, 16>(1e-12f), mxl > 0.f); const simd<float, 16> inv = 1.f / sc;
#pragma unroll
    for (int t = 0; t < 4; t++) {
      simd<int32_t, 16> qv[8];
#pragma unroll
      for (int r = 0; r < 8; r++) qv[r] = convert<int32_t>(rnd_(simd<float, 16>(C[t].template select<16, 1>(r * 16)) * inv)) & 0xff;
#pragma unroll
      for (int dh = 0; dh < 2; dh++) { simd<int32_t, 16> w = qv[4 * dh] | (qv[4 * dh + 1] << 8) | (qv[4 * dh + 2] << 16) | (qv[4 * dh + 3] << 24); block_store<int32_t, 16>(PQ + size_t(id) * 128 + (2 * t + dh) * 16, w); }
    }
    block_store<float, 16>(SQ + size_t(id) * 16, sc * sqmul);
  }
};
// ---- tile-list generation: per (head, 128-query group): sum the NH sampled-query halves, find by bisection the largest threshold t with #{block mass >= t} >= K (count-based top-f, NO sort),
//      then compact the kept block indices in ascending order into LST[(h*G+g)*maxl ..] / CNT. The last real block is always kept. One thread per (head, group).
struct LIST {
  const float *MASS; int32_t *LST, *CNT; int NH, nkb, nkb0, K, maxl;
  inline simd<float, 16> ld(const float *m0, int kb0) const { simd<float, 16> v = block_load<float, 16>(m0 + kb0); if (NH > 1) v += block_load<float, 16>(m0 + nkb + kb0); return v; }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL {
    const int hg = int(nit.get_global_id(0)); const float *m0 = MASS + size_t(hg) * NH * nkb; const int nch = (nkb0 + 15) / 16;
    simd<float, 16> mxv = 0.f;
    for (int c = 0; c < nch; c++) mxv = max(mxv, ld(m0, c * 16));
    float mxs = 0.f;
#pragma unroll
    for (int i = 0; i < 16; i++) mxs = mxs > float(mxv[i]) ? mxs : float(mxv[i]);
    // bisection in the LOG domain: thr = mxs * 2^-t, t in [0, 24] octaves (block masses span many octaves; a linear bisection needs >14 steps); finds the smallest t with #{mass >= thr} >= K
    float lo = 0.f, hi = 24.f;
    for (int it = 0; it < LNIT; it++) {
      const float mid = 0.5f * (lo + hi); const float thr = mxs * sycl::exp2(-mid); simd<int32_t, 16> acc = 0;
      for (int c = 0; c < nch; c++) { const simd<float, 16> v = ld(m0, c * 16); const int rem = nkb0 - c * 16; simd<int32_t, 16> one = 1; simd<int32_t, 16> lane(0, 1); acc.merge(acc + one, (v >= thr) & (lane < rem)); }
      int cnt = 0;
#pragma unroll
      for (int i = 0; i < 16; i++) cnt += int(acc[i]);
      if (cnt >= K) hi = mid; else lo = mid;
    }
    lo = mxs * sycl::exp2(-hi);
    int32_t *l = LST + size_t(hg) * maxl; int cn = 0;
    for (int c = 0; c < nch; c++) {
      simd<float, 16> v = ld(m0, c * 16);
#pragma unroll
      for (int i = 0; i < 16; i++) { const int kb = c * 16 + i; const float x = v[i]; if (kb < nkb0 && ((x >= lo && x > 0.f) || kb == nkb0 - 1) && cn < maxl) l[cn++] = kb; }
    }
    CNT[hg] = cn;
  }
};
struct LISTH {
  const float *MASS; int32_t *LST, *CNT; const int32_t *KH; int G, NH, nkb, nkb0, maxl;
  inline simd<float, 16> ld(const float *m0, int kb0) const { simd<float, 16> v = block_load<float, 16>(m0 + kb0); if (NH > 1) v += block_load<float, 16>(m0 + nkb + kb0); return v; }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL {
    const int hg = int(nit.get_global_id(0)); const int K = KH[hg / G]; const float *m0 = MASS + size_t(hg) * NH * nkb; const int nch = (nkb0 + 15) / 16;
    simd<float, 16> mxv = 0.f;
    for (int c = 0; c < nch; c++) mxv = max(mxv, ld(m0, c * 16));
    float mxs = 0.f;
#pragma unroll
    for (int i = 0; i < 16; i++) mxs = mxs > float(mxv[i]) ? mxs : float(mxv[i]);
    // bisection in the LOG domain: thr = mxs * 2^-t, t in [0, 24] octaves (block masses span many octaves; a linear bisection needs >14 steps); finds the smallest t with #{mass >= thr} >= K
    float lo = 0.f, hi = 24.f;
    for (int it = 0; it < LNIT; it++) {
      const float mid = 0.5f * (lo + hi); const float thr = mxs * sycl::exp2(-mid); simd<int32_t, 16> acc = 0;
      for (int c = 0; c < nch; c++) { const simd<float, 16> v = ld(m0, c * 16); const int rem = nkb0 - c * 16; simd<int32_t, 16> one = 1; simd<int32_t, 16> lane(0, 1); acc.merge(acc + one, (v >= thr) & (lane < rem)); }
      int cnt = 0;
#pragma unroll
      for (int i = 0; i < 16; i++) cnt += int(acc[i]);
      if (cnt >= K) hi = mid; else lo = mid;
    }
    lo = mxs * sycl::exp2(-hi);
    int32_t *l = LST + size_t(hg) * maxl; int cn = 0;
    for (int c = 0; c < nch; c++) {
      simd<float, 16> v = ld(m0, c * 16);
#pragma unroll
      for (int i = 0; i < 16; i++) { const int kb = c * 16 + i; const float x = v[i]; if (kb < nkb0 && ((x >= lo && x > 0.f) || kb == nkb0 - 1 || K >= nkb0) && cn < maxl) l[cn++] = kb; }
    }
    CNT[hg] = cn;
  }
};
extern "C" {
// H heads, G groups (128 queries) per head, NH halves of 16 sampled queries per group, nkb blocks (multiple of 16), kbT = fully valid blocks
void xsel_mass(void *qptr, const void *PQ, const void *PK, const void *SQ, const void *SKB, const void *BK, void *MASS, int H, int G, int NH, int nkb, int kbT) {
  queue &q = *reinterpret_cast<queue *>(qptr); const int QHv = QHD < NH ? QHD : NH; size_t th = size_t(H) * G * (NH / QHv); if (th % LWG || nkb % 16) { fprintf(stderr, "xsel_mass: threads %% LWG or nkb %% 16 (th=%zu)\n", th); return; }
#define RSEL(N) if (QHv == N) { q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), SEL2<N>{(const int32_t *)PQ, (const int32_t *)PK, (const float *)SQ, (const float *)SKB, (const float *)BK, (float *)MASS, G, NH, nkb, kbT}); return; }
  RSEL(1) RSEL(2)
}
void xsel_list(void *qptr, const void *MASS, void *LST, void *CNT, int HG, int NH, int nkb, int nkb0, int K, int maxl) {
  queue &q = *reinterpret_cast<queue *>(qptr); if (HG % LWG) { fprintf(stderr, "xsel_list: HG %% LWG\n"); return; }
  q.parallel_for(nd_range<1>(range<1>(size_t(HG)), range<1>(LWG)), LIST{(const float *)MASS, (int32_t *)LST, (int32_t *)CNT, NH, nkb, nkb0, K, maxl});
}
void xsel_projk(void *qptr, const void *X, const void *PTm, void *PK, void *SKB, long srow, int Lv, int H, int nkb) {
  queue &q = *reinterpret_cast<queue *>(qptr); size_t th = size_t(H) * nkb; if (th % LWG) { fprintf(stderr, "xsel_projk: th %% LWG\n"); return; }
  q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), PROJK{(const uint16_t *)X, (const int32_t *)PTm, (int32_t *)PK, (float *)SKB, srow, Lv, nkb});
}
void xsel_projq(void *qptr, const void *X, const void *PTm, void *PQ, void *SQ, long srow, int Lv, int H, int G, int NH, int rstride, int roff, float sqmul) {
  queue &q = *reinterpret_cast<queue *>(qptr); size_t th = size_t(H) * G * NH; if (th % LWG) { fprintf(stderr, "xsel_projq: th %% LWG\n"); return; }
  q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), PROJQ{(const uint16_t *)X, (const int32_t *)PTm, (int32_t *)PQ, (float *)SQ, srow, Lv, G, NH, rstride, roff, sqmul});
}
void xsel_list_h(void *qptr, const void *MASS, void *LST, void *CNT, const void *KH, int HG, int G, int NH, int nkb, int nkb0, int maxl) {
  queue &q = *reinterpret_cast<queue *>(qptr); if (HG % LWG) { fprintf(stderr, "xsel_list_h: HG %% LWG\n"); return; }
  q.parallel_for(nd_range<1>(range<1>(size_t(HG)), range<1>(LWG)), LISTH{(const float *)MASS, (int32_t *)LST, (int32_t *)CNT, (const int32_t *)KH, G, NH, nkb, nkb0, maxl});
}
}
