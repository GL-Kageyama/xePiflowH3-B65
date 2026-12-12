// Dense bf16 FlashAttention for Xe2 (ESIMD + DPAS), head_dim 128. Physical layouts are derived from the DPAS operand registers:
//  Qp [h][qg=L/8][s=8][r=8][dw=8]      A operand (8 rows x 16 dims bf16) of dim-step s: row r contiguous, 64 dwords per tile
//  Kp [h][kb=L/32][t=2][s=8][dw=8][n=16]  B operand of S=QK^T: dword (pair of dims 16s+2dw,+1) of key 16t+n  (128 dwords per tile)
//  Vp [h][kb][ks=2][dn=8][p=8][n=16]   B operand of O+=PV: dword = (V[key 16ks+2p][dim 16dn+n], V[key+1][..]) (128 dwords per tile)
// S accumulators hold keys in the 16 lanes of each row, so P = bf16(S) is directly the A operand of PV (no shuffle).
// usage: fa_dense G H L [check]
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <random>
using namespace sycl;
using namespace sycl::ext::intel::esimd;
namespace xmx = sycl::ext::intel::esimd::xmx;
using PT = xmx::dpas_argument_type;
using bf16 = sycl::ext::oneapi::bfloat16;
constexpr int D = 128;
#ifdef HL
#ifdef HLB
#define LB 8
#endif
#ifndef LB
#define LB 4
#endif
#ifndef PBITS
#define PBITS 12
#endif
#define PMAXF ((1 << PBITS) - 1)
#endif
#ifndef LWG
#define LWG 8
#endif
#ifndef PFMASK
#define PFMASK 0xFFF   // bit i = prefetch tile i (0-3 K int8, 4-11 V bf16)
#endif

template <int G, int NB>
struct FAI2 {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,12): 4 int8 K tiles then 8 bf16 V tiles
#ifdef T2D   // 2D block load of each 512 B tile (16 dwords x 8 rows)
    return i < 4 ? load_2d<int32_t, 16, 8, 1, false, false>(kp, 63u, (1u << 22) - 1, 63u, 0, int((size_t(kb * 4 + i) * 128) / 16)) : load_2d<int32_t, 16, 8, 1, false, false>(vp, 63u, (1u << 22) - 1, 63u, 0, int((size_t(kb * 8 + (i - 4)) * 128) / 16));
#else
    return i < 4 ? block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + (i - 4)) * 128);
#endif
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G];
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    const int nkb = L / 16;
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, 0, i);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[G]; simd<int32_t, 64> pa[G];
#if defined(PFD) && !defined(PFSPREAD)
      if (kb + PFD < nkb) {   // L1/L2 prefetch of the K/V tiles PFD blocks ahead (no GRF cost): hides the L2->L1 latency that the 3-deep register ring cannot
        sycl::ext::oneapi::experimental::properties pfp{cache_hint_L1<cache_hint::cached>, cache_hint_L2<cache_hint::cached>};
#pragma unroll
        for (int i = 0; i < 12; i++) { if (!((PFMASK >> i) & 1)) continue; const int32_t *pp = i < 4 ? kp + size_t((kb + PFD) * 4 + i) * 128 : vp + size_t((kb + PFD) * 8 + (i - 4)) * 128; prefetch<int32_t, 64>(pp, pfp); prefetch<int32_t, 64>(pp + 64, pfp); }
      }
#endif
#pragma unroll
      for (int g = 0; g < G; g++) S[g] = 0;
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 12; i++) {
#ifndef ABL4
#if defined(SKIPV)   // traffic-model test: skip loading 4 of the 8 V tiles (wrong output)
        { const int j = i + NB - 1; const int kbj = (j >= 12) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; if ((j % 12) < 8 || (j % 12) >= 12 - 0) ring[j % NB] = ld(kp, vp, kbj, j % 12); }
#elif defined(SKIPK)  // skip all 4 K tile loads
        { const int j = i + NB - 1; const int kbj = (j >= 12) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; if ((j % 12) >= 4) ring[j % NB] = ld(kp, vp, kbj, j % 12); }
#else
        { const int j = i + NB - 1; const int kbj = (j >= 12) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB] = ld(kp, vp, kbj, j % 12); }
#endif
#endif
#if defined(PFD) && defined(PFSPREAD)   // prefetch of tile i (PFD blocks ahead) issued at iteration i, interleaved with the DPAS/ALU stream
        if ((((PFMASK) >> i) & 1) && kb + PFD < nkb) { sycl::ext::oneapi::experimental::properties pfp{cache_hint_L1<cache_hint::cached>, cache_hint_L2<cache_hint::cached>};
          const int32_t *pp = i < 4 ? kp + size_t((kb + PFD) * 4 + i) * 128 : vp + size_t((kb + PFD) * 8 + (i - 4)) * 128; prefetch<int32_t, 64>(pp, pfp); prefetch<int32_t, 64>(pp + 64, pfp); }
#endif
        if (i < 4) {
#pragma unroll
          for (int g = 0; g < G; g++) S[g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g], ring[i % NB], qa[g][i]);
        } else {
          if (i == 4) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> Sf = convert<float>(S[g]);
              Sf = Sf * sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
              simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
              simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
              simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
#ifdef ABL5   // timing-only ablation: no row-max tree (rm = first 8 scores; wrong output)
              simd<float, 8> rm = Sf.template select<8, 1>(0); (void)f3;
#else
              simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
#endif
#ifdef LAZY_TH
              // lazy rescale (FA3-style): keep the stale row max unless some row max grew by more than LAZY_TH (log2 units); p = exp2(S - m_stale) <= 2^LAZY_TH is exact in fp32/bf16 range
              simd<float, 8> mn = max(m[g], rm);
              if ((mn - m[g] > float(LAZY_TH)).any()) {
                simd<float, 128> ab = exp2(m[g] - mn).template replicate_vs_w_hs<8, 1, 16, 0>(0);
                l[g] = l[g] * ab;
#pragma unroll
                for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
                m[g] = mn;
              }
              simd<float, 128> p0 = exp2(Sf - m[g].template replicate_vs_w_hs<8, 1, 16, 0>(0));
              l[g] += p0;
#else
#if defined(ABL3)   // timing-only ablation: no softmax at all (P = S)
              simd<float, 128> p0 = Sf; (void)rm;
#else
              simd<float, 8> mn = max(m[g], rm); simd<float, 8> alpha = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> ab = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
#if defined(ABL2)   // no exp2 on the 128 scores
              simd<float, 128> p0 = Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0);
#else
              simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
#endif
              l[g] = l[g] * ab + p0;
#if !defined(ABL1)  // ABL1: no O rescale
#pragma unroll
              for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
#endif
#endif
#endif
              simd<bf16, 128> b0 = convert<bf16>(p0);
              pa[g] = b0.template bit_cast_view<int32_t>();
            }
          }
          const int dn = i - 4;
#pragma unroll
          for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[g][dn], ring[i % NB], pa[g]);
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ls = l[g];
      simd<float, 64> f1 = ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = Oacc[g][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};
#ifndef NB4
#define NB4 3
#endif
template <int G, int NB>
struct FSK {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo; int KS; float *Part;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,12): 4 int8 K tiles then 8 bf16 V tiles
#ifdef T2D   // 2D block load of each 512 B tile (16 dwords x 8 rows)
    return i < 4 ? load_2d<int32_t, 16, 8, 1, false, false>(kp, 63u, (1u << 22) - 1, 63u, 0, int((size_t(kb * 4 + i) * 128) / 16)) : load_2d<int32_t, 16, 8, 1, false, false>(vp, 63u, (1u << 22) - 1, 63u, 0, int((size_t(kb * 8 + (i - 4)) * 128) / 16));
#else
    return i < 4 ? block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + (i - 4)) * 128);
#endif
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int ks = int(id[0]) % KS; const int rr = int(id[0]) / KS; const int h = rr / NQT; const int qt = rr % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G];
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    const int nkb = L / 16; const int per = nkb / KS; const int kb0 = ks * per, kb1 = kb0 + per;
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, kb0, i);
    for (int kb = kb0; kb < kb1; kb++) {
      simd<int32_t, 128> S[G]; simd<int32_t, 64> pa[G];
#ifdef PFD
      if (kb + PFD < nkb) {   // L1/L2 prefetch of the K/V tiles PFD blocks ahead (no GRF cost): hides the L2->L1 latency that the 3-deep register ring cannot
        sycl::ext::oneapi::experimental::properties pfp{cache_hint_L1<cache_hint::cached>, cache_hint_L2<cache_hint::cached>};
#pragma unroll
        for (int i = 0; i < 12; i++) { const int32_t *pp = i < 4 ? kp + size_t((kb + PFD) * 4 + i) * 128 : vp + size_t((kb + PFD) * 8 + (i - 4)) * 128; prefetch<int32_t, 64>(pp, pfp); prefetch<int32_t, 64>(pp + 64, pfp); }
      }
#endif
#pragma unroll
      for (int g = 0; g < G; g++) S[g] = 0;
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 12; i++) {
#ifndef ABL4
#if defined(SKIPV)   // traffic-model test: skip loading 4 of the 8 V tiles (wrong output)
        { const int j = i + NB - 1; const int kbj = (j >= 12) ? (kb + 1 < kb1 ? kb + 1 : kb) : kb; if ((j % 12) < 8 || (j % 12) >= 12 - 0) ring[j % NB] = ld(kp, vp, kbj, j % 12); }
#elif defined(SKIPK)  // skip all 4 K tile loads
        { const int j = i + NB - 1; const int kbj = (j >= 12) ? (kb + 1 < kb1 ? kb + 1 : kb) : kb; if ((j % 12) >= 4) ring[j % NB] = ld(kp, vp, kbj, j % 12); }
#else
        { const int j = i + NB - 1; const int kbj = (j >= 12) ? (kb + 1 < kb1 ? kb + 1 : kb) : kb; ring[j % NB] = ld(kp, vp, kbj, j % 12); }
#endif
#endif
        if (i < 4) {
#pragma unroll
          for (int g = 0; g < G; g++) S[g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g], ring[i % NB], qa[g][i]);
        } else {
          if (i == 4) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> Sf = convert<float>(S[g]);
              Sf = Sf * sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
              simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
              simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
              simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
              simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
#ifdef LAZY_TH
              // lazy rescale (FA3-style): keep the stale row max unless some row max grew by more than LAZY_TH (log2 units); p = exp2(S - m_stale) <= 2^LAZY_TH is exact in fp32/bf16 range
              simd<float, 8> mn = max(m[g], rm);
              if ((mn - m[g] > float(LAZY_TH)).any()) {
                simd<float, 128> ab = exp2(m[g] - mn).template replicate_vs_w_hs<8, 1, 16, 0>(0);
                l[g] = l[g] * ab;
#pragma unroll
                for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
                m[g] = mn;
              }
              simd<float, 128> p0 = exp2(Sf - m[g].template replicate_vs_w_hs<8, 1, 16, 0>(0));
              l[g] += p0;
#else
#if defined(ABL3)   // timing-only ablation: no softmax at all (P = S)
              simd<float, 128> p0 = Sf; (void)rm;
#else
              simd<float, 8> mn = max(m[g], rm); simd<float, 8> alpha = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> ab = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
#if defined(ABL2)   // no exp2 on the 128 scores
              simd<float, 128> p0 = Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0);
#else
              simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
#endif
              l[g] = l[g] * ab + p0;
#if !defined(ABL1)  // ABL1: no O rescale
#pragma unroll
              for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
#endif
#endif
#endif
              simd<bf16, 128> b0 = convert<bf16>(p0);
              pa[g] = b0.template bit_cast_view<int32_t>();
            }
          }
          const int dn = i - 4;
#pragma unroll
          for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[g][dn], ring[i % NB], pa[g]);
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ls = l[g];
      simd<float, 64> f1 = ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      float *pp = Part + ((size_t(h) * (L / 8) + size_t(qt * G + g)) * KS + ks) * 1040;   // [O 8x128 fp32 | m 8 | l 8]
#pragma unroll
      for (int dn = 0; dn < 8; dn++) block_store<float, 128>(pp + dn * 128, Oacc[g][dn]);
      block_store<float, 8>(pp + 1024, m[g]); block_store<float, 8>(pp + 1032, rl);
    }
  }
};
// merge of Split-KV partials: O = sum_i w_i O_i / sum_i w_i l_i, w_i = 2^(m_i - m_final)
struct MRG {
  const float *Part; bf16 *Ob; int L; int ldo; int KS;
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const size_t id = nit.get_global_id(0); const int tiles = L / 8; const int h = int(id / tiles); const int tile = int(id % tiles);
    const float *pp = Part + id * size_t(KS) * 1040;
    simd<float, 8> mf = -INFINITY;
    for (int i = 0; i < KS; i++) mf = max(mf, block_load<float, 8>(pp + i * 1040 + 1024));
    simd<float, 8> lf = 0.f; simd<float, 128> w[16];
    for (int i = 0; i < KS; i++) { simd<float, 8> wi = exp2(block_load<float, 8>(pp + i * 1040 + 1024) - mf); lf += wi * block_load<float, 8>(pp + i * 1040 + 1032); w[i] = wi.template replicate_vs_w_hs<8, 1, 16, 0>(0); }
    simd<float, 128> ib = (1.0f / lf).template replicate_vs_w_hs<8, 1, 16, 0>(0);
    for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = 0.f;
      for (int i = 0; i < KS; i++) o += block_load<float, 128>(pp + i * 1040 + dn * 128) * w[i];
      o = o * ib;
#pragma unroll
      for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (size_t(tile) * 8 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
  }
};
// FAI4: output-dim split over a thread PAIR. Thread p of a pair owns q-tile tq (rows 8) for QK+softmax and the 64 output dims [64p,64p+64) of BOTH tiles; P tiles and alpha are exchanged through SLM (1 barrier per 16-key block).
struct FAI4 {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i, int p) const {   // i in [0,8): 4 int8 K tiles then this thread's 4 bf16 V tiles
    return i < 4 ? block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + 4 * p + (i - 4)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    slm_init<6144>();
    const int NT = L / 8; const int h = int(id[0]) / NT; const int tq = int(id[0]) % NT; const int p = tq & 1; const int pi = int(nit.get_local_id(0)) >> 1;
    const int32_t *qp = Q8p + (size_t(h) * NT + size_t(tq)) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[4]; simd<float, 8> sqr = block_load<float, 8>(sq + size_t(h) * L + size_t(tq) * 8);
#pragma unroll
    for (int s = 0; s < 4; s++) qa[s] = block_load<int32_t, 64>(qp + s * 64);
    simd<float, 8> m = -INFINITY; simd<float, 128> l = 0.f; simd<float, 128> Oacc[2][4];
#pragma unroll
    for (int t = 0; t < 2; t++)
#pragma unroll
      for (int dn = 0; dn < 4; dn++) Oacc[t][dn] = 0.f;
    const int nkb = L / 16;
    simd<int32_t, 128> ring[NB4];
#pragma unroll
    for (int i = 0; i < NB4 - 1; i++) ring[i] = ld(kp, vp, 0, i, p);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S = 0; simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
      const uint32_t base = uint32_t(((kb & 1) * 4 + pi) * 2) * 320;
      simd<int32_t, 64> pa, P0, P1; simd<float, 128> A0, A1;
#pragma unroll
      for (int i = 0; i < 8; i++) {
        { const int j = i + NB4 - 1; const int kbj = (j >= 8) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB4] = ld(kp, vp, kbj, j % 8, p); }
        if (i < 4) S = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S, ring[i % NB4], qa[i]);
        if (i == 3) {
          simd<float, 128> Sf = convert<float>(S);
          Sf = Sf * sqr.template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
          simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
          simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
          simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
          simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
          simd<float, 8> mn = max(m, rm); simd<float, 8> alpha = exp2(m - mn); m = mn;
          simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
          l = l * alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0) + p0;
          simd<bf16, 128> b0 = convert<bf16>(p0); pa = b0.template bit_cast_view<int32_t>();
          slm_block_store<int32_t, 64>(base + p * 320, pa); slm_block_store<float, 8>(base + p * 320 + 256, alpha);
#ifndef NOBAR
          barrier();
#endif
          P0 = slm_block_load<int32_t, 64>(base); P1 = slm_block_load<int32_t, 64>(base + 320);
          A0 = slm_block_load<float, 8>(base + 256).template replicate_vs_w_hs<8, 1, 16, 0>(0); A1 = slm_block_load<float, 8>(base + 320 + 256).template replicate_vs_w_hs<8, 1, 16, 0>(0);
        }
        if (i >= 4) {
          const int dn = i - 4;
          Oacc[0][dn] *= A0; Oacc[1][dn] *= A1;
          Oacc[0][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[0][dn], ring[i % NB4], P0);
          Oacc[1][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[1][dn], ring[i % NB4], P1);
        }
      }
    }
    {   // finalise: exchange the per-row denominators of both tiles through SLM
      simd<float, 64> f1 = l.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + l.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      const uint32_t fb = 5120 + uint32_t(pi * 2) * 32;
      slm_block_store<float, 8>(fb + p * 32, rl); barrier();
      const size_t rowp = size_t(tq & ~1) * 8;
#pragma unroll
      for (int t = 0; t < 2; t++) {
        simd<float, 128> ib = (1.0f / slm_block_load<float, 8>(fb + t * 32)).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#pragma unroll
        for (int dn = 0; dn < 4; dn++) { simd<float, 128> o = Oacc[t][dn] * ib;
#pragma unroll
          for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (rowp + t * 8 + r) * size_t(ldo) + h * D + (4 * p + dn) * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
      }
    }
  }
};
// FAI5: pair split by output dims with RECOMPUTE: both threads of a pair compute QK+softmax for both q-tiles (no SLM, no barrier) and PV for their own 64 output dims.
struct FAI5 {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i, int p) const {
    return i < 4 ? block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + 4 * p + (i - 4)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NT = L / 8; const int h = int(id[0]) / NT; const int tq = int(id[0]) % NT; const int p = tq & 1; const int tp = tq & ~1;
    const int32_t *qp = Q8p + (size_t(h) * NT + size_t(tp)) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[2][4]; simd<float, 8> sqr[2], m[2]; simd<float, 128> l[2], Oacc[2][4];
#pragma unroll
    for (int t = 0; t < 2; t++) {
      sqr[t] = block_load<float, 8>(sq + size_t(h) * L + size_t(tp + t) * 8); m[t] = -INFINITY; l[t] = 0.f;
#pragma unroll
      for (int s = 0; s < 4; s++) qa[t][s] = block_load<int32_t, 64>(qp + (t * 4 + s) * 64);
#pragma unroll
      for (int dn = 0; dn < 4; dn++) Oacc[t][dn] = 0.f;
    }
    const int nkb = L / 16;
    simd<int32_t, 128> ring[NB4];
#pragma unroll
    for (int i = 0; i < NB4 - 1; i++) ring[i] = ld(kp, vp, 0, i, p);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[2]; simd<int32_t, 64> pa[2]; simd<float, 128> ab[2];
      S[0] = 0; S[1] = 0; simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 8; i++) {
        { const int j = i + NB4 - 1; const int kbj = (j >= 8) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB4] = ld(kp, vp, kbj, j % 8, p); }
        if (i < 4) {
#pragma unroll
          for (int t = 0; t < 2; t++) S[t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[t], ring[i % NB4], qa[t][i]);
        }
        if (i == 3) {
#pragma unroll
          for (int t = 0; t < 2; t++) {
            simd<float, 128> Sf = convert<float>(S[t]);
            Sf = Sf * sqr[t].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
            simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
            simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
            simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
            simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
            simd<float, 8> mn = max(m[t], rm); simd<float, 8> alpha = exp2(m[t] - mn); m[t] = mn;
            simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
            ab[t] = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
            l[t] = l[t] * ab[t] + p0;
            simd<bf16, 128> b0 = convert<bf16>(p0); pa[t] = b0.template bit_cast_view<int32_t>();
          }
        }
        if (i >= 4) {
          const int dn = i - 4;
#pragma unroll
          for (int t = 0; t < 2; t++) { Oacc[t][dn] *= ab[t]; Oacc[t][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[t][dn], ring[i % NB4], pa[t]); }
        }
      }
    }
    const size_t rowp = size_t(tp) * 8;
#pragma unroll
    for (int t = 0; t < 2; t++) {
      simd<float, 64> f1 = l[t].template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + l[t].template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#pragma unroll
      for (int dn = 0; dn < 4; dn++) { simd<float, 128> o = Oacc[t][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (rowp + t * 8 + r) * size_t(ldo) + h * D + (4 * p + dn) * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};

template <int GQ>
struct FAI7 {
  static_assert(8 % NB4 == 0, "FAI7: ring slot j%NB4 must continue across kb boundary -> NB4 must divide 8 (1,2,4,8); NB4=3 gives wrong results");
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i, int p) const {
    return i < 4 ? block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + 4 * p + (i - 4)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NPAIR = L / (8 * GQ); const int h = int(id[0]) / (2 * NPAIR); const int tq = int(id[0]) % (2 * NPAIR); const int p = tq & 1; const int tp = (tq >> 1) * GQ;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(tp)) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[GQ][4]; simd<float, 8> sqr[GQ], m[GQ]; simd<float, 128> l[GQ], Oacc[GQ][4];
#pragma unroll
    for (int t = 0; t < GQ; t++) {
      sqr[t] = block_load<float, 8>(sq + size_t(h) * L + size_t(tp + t) * 8); m[t] = -INFINITY; l[t] = 0.f;
#pragma unroll
      for (int s = 0; s < 4; s++) qa[t][s] = block_load<int32_t, 64>(qp + (t * 4 + s) * 64);
#pragma unroll
      for (int dn = 0; dn < 4; dn++) Oacc[t][dn] = 0.f;
    }
    const int nkb = L / 16;
    simd<int32_t, 128> ring[NB4];
#pragma unroll
    for (int i = 0; i < NB4 - 1; i++) ring[i] = ld(kp, vp, 0, i, p);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[GQ]; simd<int32_t, 64> pa[GQ];
#pragma unroll
      for (int t = 0; t < GQ; t++) S[t] = 0;
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 8; i++) {
        { const int j = i + NB4 - 1; const int kbj = (j >= 8) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB4] = ld(kp, vp, kbj, j % 8, p); }
        if (i < 4) {
#pragma unroll
          for (int t = 0; t < GQ; t++) S[t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[t], ring[i % NB4], qa[t][i]);
        }
        if (i == 3) {
#pragma unroll
          for (int t = 0; t < GQ; t++) {
            simd<float, 128> Sf = convert<float>(S[t]);
            Sf = Sf * sqr[t].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
            simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
            simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
            simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
            simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
            simd<float, 8> mn = max(m[t], rm); simd<float, 8> alpha = exp2(m[t] - mn); m[t] = mn;
            simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
            simd<float, 128> abt = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
            l[t] = l[t] * abt + p0;
#pragma unroll
            for (int dn = 0; dn < 4; dn++) Oacc[t][dn] *= abt;
            simd<bf16, 128> b0 = convert<bf16>(p0); pa[t] = b0.template bit_cast_view<int32_t>();
          }
        }
        if (i >= 4) {
          const int dn = i - 4;
#pragma unroll
          for (int t = 0; t < GQ; t++) { Oacc[t][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[t][dn], ring[i % NB4], pa[t]); }
        }
      }
    }
    const size_t rowp = size_t(tp) * 8;
#pragma unroll
    for (int t = 0; t < GQ; t++) {
      simd<float, 64> f1 = l[t].template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + l[t].template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#pragma unroll
      for (int dn = 0; dn < 4; dn++) { simd<float, 128> o = Oacc[t][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (rowp + t * 8 + r) * size_t(ldo) + h * D + (4 * p + dn) * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};
// FAI6: 64-key softmax. One super-block = 4 key blocks of 16: QK for all 4 (S tiles kept), ONE row-max reduction / alpha / O-rescale over 64 keys (4x fewer lane reductions, rescales and l-updates), then PV for the 4 blocks.
// Tile stream per super-block (48 tiles): 16 K tiles (block j: 4 tiles) then 32 V tiles (block j: 8 tiles). Requires Lp % 64 == 0 (padded keys carry bias -1e30).
template <int G, int NB>
struct FAI6 {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int sb, int i) const {
    if (i < 16) return block_load<int32_t, 128>(kp + size_t((sb * 4 + i / 4) * 4 + (i % 4)) * 128);
    const int id = i - 16; return block_load<int32_t, 128>(vp + size_t((sb * 4 + id / 8) * 8 + (id % 8)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G];
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    const int nsb = L / 64;
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, 0, i);
    for (int sb = 0; sb < nsb; sb++) {
      simd<int32_t, 128> S[G][4]; simd<int32_t, 64> pa[G][4];
#pragma unroll
      for (int g = 0; g < G; g++)
#pragma unroll
        for (int j = 0; j < 4; j++) S[g][j] = 0;
#pragma unroll
      for (int i = 0; i < 48; i++) {
        { const int j = i + NB - 1; const int sbj = (j >= 48) ? (sb + 1 < nsb ? sb + 1 : sb) : sb; ring[j % NB] = ld(kp, vp, sbj, j % 48); }
        if (i < 16) {
#pragma unroll
          for (int g = 0; g < G; g++) S[g][i / 4] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g][i / 4], ring[i % NB], qa[g][i % 4]);
        } else {
          if (i == 16) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> Sf[4]; simd<float, 128> mx;
#pragma unroll
              for (int j = 0; j < 4; j++) {
                simd<float, 16> skv = block_load<float, 16>(skp + (sb * 4 + j) * 16), bkv = block_load<float, 16>(bk + (sb * 4 + j) * 16);
                Sf[j] = convert<float>(S[g][j]) * sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
              }
              mx = max(max(Sf[0], Sf[1]), max(Sf[2], Sf[3]));
              simd<float, 64> f1 = max(simd<float, 64>(mx.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(mx.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
              simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
              simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
              simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
              simd<float, 8> mn = max(m[g], rm); simd<float, 8> alpha = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> ab = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0), mb = mn.template replicate_vs_w_hs<8, 1, 16, 0>(0), lsum = 0.f;
#pragma unroll
              for (int j = 0; j < 4; j++) { simd<float, 128> p0 = exp2(Sf[j] - mb); lsum += p0; simd<bf16, 128> b0 = convert<bf16>(p0); pa[g][j] = b0.template bit_cast_view<int32_t>(); }
              l[g] = l[g] * ab + lsum;
#pragma unroll
              for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
            }
          }
          const int dn = (i - 16) % 8, jb = (i - 16) / 8;
#pragma unroll
          for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[g][dn], ring[i % NB], pa[g][jb]);
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ls = l[g];
      simd<float, 64> f1 = ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = Oacc[g][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};
template <int G, int NB>
struct FAI3 {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,12): 4 int8 K tiles then 8 bf16 V tiles
    return i < 4 ? block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + (i - 4)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G];
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    const int nkb = L / 16;
    // software-pipelined: QK(kb+1) DPAS (async) overlaps softmax(kb) on the vector pipe; PV(kb) follows. Ring slot sequence per iteration: K(kb+1) x4, V(kb) x8.
    auto tile = [&](int kbx, int jj) SYCL_ESIMD_FUNCTION { return jj < 4 ? block_load<int32_t, 128>(kp + size_t((kbx + 1 < nkb ? kbx + 1 : nkb - 1) * 4 + jj) * 128) : block_load<int32_t, 128>(vp + size_t(kbx * 8 + (jj - 4)) * 128); };
    simd<int32_t, 128> Sa[G], Sb[G]; simd<int32_t, 64> pa[G];
#pragma unroll
    for (int g = 0; g < G; g++) Sa[g] = 0;
    {   // prologue: S(0) = QK(0) with K tiles of block 0
#pragma unroll
      for (int i = 0; i < 4; i++) { simd<int32_t, 128> kt = block_load<int32_t, 128>(kp + size_t(i) * 128);
#pragma unroll
        for (int g = 0; g < G; g++) Sa[g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(Sa[g], kt, qa[g][i]); }
    }
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = tile(0, i);
    auto step = [&](simd<int32_t, 128> (&Sc)[G], simd<int32_t, 128> (&Sn)[G], int kb) SYCL_ESIMD_FUNCTION {
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int g = 0; g < G; g++) Sn[g] = 0;
#pragma unroll
      for (int i = 0; i < 12; i++) {
        { const int j = i + NB - 1; const int kbj = (j >= 12) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB] = tile(kbj, j % 12); }
        if (i < 4) {
#pragma unroll
          for (int g = 0; g < G; g++) Sn[g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(Sn[g], ring[i % NB], qa[g][i]);
        } else {
          if (i == 4) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> Sf = convert<float>(Sc[g]);
              Sf = Sf * sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
              simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
              simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
              simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
              simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
              simd<float, 8> mn = max(m[g], rm); simd<float, 8> alpha = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> ab = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
              l[g] = l[g] * ab + p0;
#pragma unroll
              for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
              simd<bf16, 128> b0 = convert<bf16>(p0);
              pa[g] = b0.template bit_cast_view<int32_t>();
            }
          }
          const int dn = i - 4;
#pragma unroll
          for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[g][dn], ring[i % NB], pa[g]);
        }
      }
    };
    for (int kb = 0; kb < nkb; kb += 2) { step(Sa, Sb, kb); if (kb + 1 < nkb) step(Sb, Sa, kb + 1); }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ls = l[g];
      simd<float, 64> f1 = ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = Oacc[g][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};

// ---------------- packing kernels (plain SYCL, one work-item per row / row-pair) ----------------
// x: bf16 [rows][H][D] with row stride srow (elements). Lv valid rows, Lp padded rows (multiple of 16).
static void pack_q(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *Q8p, float *sq, float mul) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * Lp + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * Lp) return;
    int h = int(gi / Lp), row = int(gi % Lp); const int qg = row / 8, r = row % 8; const size_t base = size_t(h) * (Lp / 8) + qg;
    float v[D]; float mx = 0.f;
    if (row < Lv) { const bf16 *p = x + size_t(row) * srow + h * D;
      for (int d = 0; d < D; d++) { v[d] = float(p[d]); mx = sycl::fmax(mx, sycl::fabs(v[d])); } }
    else for (int d = 0; d < D; d++) v[d] = 0.f;
    float s = mx / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s;
    sq[size_t(h) * Lp + row] = s * mul;
    for (int s4 = 0; s4 < 4; s4++) for (int dw = 0; dw < 8; dw++) { uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int8_t b = int8_t(sycl::rint(v[32 * s4 + 4 * dw + e] * inv)); w |= uint32_t(uint8_t(b)) << (8 * e); }
      Q8p[(base * 4 + s4) * 64 + r * 8 + dw] = int32_t(w); }
  });
}
static void pack_k(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *K8p, float *sk, float *bk) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * Lp + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * Lp) return;
    int h = int(gi / Lp), row = int(gi % Lp); const int kb = row / 16, n = row % 16;
    float v[D]; float mx = 0.f;
    if (row < Lv) { const bf16 *p = x + size_t(row) * srow + h * D;
      for (int d = 0; d < D; d++) { v[d] = float(p[d]); mx = sycl::fmax(mx, sycl::fabs(v[d])); } }
    else for (int d = 0; d < D; d++) v[d] = 0.f;
    float s = mx / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s;
    sk[size_t(h) * Lp + row] = s; if (h == 0) bk[row] = row < Lv ? 0.f : -1e30f;
    for (int s4 = 0; s4 < 4; s4++) for (int dw = 0; dw < 8; dw++) { uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int8_t b = int8_t(sycl::rint(v[32 * s4 + 4 * dw + e] * inv)); w |= uint32_t(uint8_t(b)) << (8 * e); }
      K8p[((size_t(h) * (Lp / 16) + kb) * 4 + s4) * 128 + dw * 16 + n] = int32_t(w); }
  });
}
static void pack_v(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *Vp) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * (Lp / 2) * 8 + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * (Lp / 2) * 8) return;   // item = (h, row pair j, dn)
    size_t t = gi; int dn = int(t % 8); t /= 8; int j = int(t % (Lp / 2)); int h = int(t / (Lp / 2));
    const int kb = j / 8, p = j % 8; const int r0 = 2 * j, r1 = 2 * j + 1;
    for (int n = 0; n < 16; n++) { int d = dn * 16 + n;
      bf16 a = r0 < Lv ? x[size_t(r0) * srow + h * D + d] : bf16(0.f), b = r1 < Lv ? x[size_t(r1) * srow + h * D + d] : bf16(0.f);
      uint16_t ua = sycl::bit_cast<uint16_t>(a), ub = sycl::bit_cast<uint16_t>(b);
      Vp[((size_t(h) * (Lp / 16) + kb) * 8 + dn) * 128 + p * 16 + n] = int32_t(uint32_t(ua) | (uint32_t(ub) << 16)); }
  });
}

static inline simd<float, 8> rowmax8(simd<float, 128> x) {
  simd<float, 64> f1 = max(simd<float, 64>(x.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(x.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
  simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
  simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
  return max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
}
static inline simd<float, 8> rowsum8(simd<float, 128> x) {
  simd<float, 64> f1 = simd<float, 64>(x.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)) + simd<float, 64>(x.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8));
  simd<float, 32> f2 = simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)) + simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4));
  simd<float, 16> f3 = simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)) + simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2));
  return simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)) + simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1));
}
template <int G, int NB>
struct FAJ2 {
  const int32_t *Q8p, *K8p, *V8p; const float *sq, *sk, *sv, *bk; bf16 *Ob; int L; int qz; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,16): 8 K tiles (t*4+s), 8 V tiles (dn)
    return i < 8 ? block_load<int32_t, 128>(kp + size_t(kb * 8 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + (i - 8)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 32) * 8 * 128;
    const int32_t *vp = V8p + size_t(h) * (L / 32) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<float, 8> sqr[G]; simd<float, 8> m[G]; simd<float, 128> l[G]; simd<int32_t, 128> Oacc[G][8];
#ifdef HL2
    simd<int32_t, 128> Ohi[G][8];
#endif
#ifdef QRES
    simd<int32_t, 64> qres[G][4];
#pragma unroll
    for (int g = 0; g < G; g++)
#pragma unroll
      for (int s = 0; s < 4; s++) qres[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
#endif
    simd<float, 128> dith; { simd<float, 128> idx; for (int i = 0; i < 128; i++) idx[i] = float(i); dith = idx * 0.6180339887f; dith = dith - convert<float>(convert<int32_t>(dith)); }
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8); m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) {
        Oacc[g][dn] = 0;
#ifdef HL2
        Ohi[g][dn] = 0;
#endif
      }
    }
    const int nkb = L / 32;
#ifdef HL
    simd<int32_t, 128> zero = 0; simd<int32_t, 128> tb[2][G];
#pragma unroll
    for (int g = 0; g < G; g++) { tb[0][g] = 0; tb[1][g] = 0; }
#endif
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, 0, i);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[G][2]; simd<int32_t, 64> pa[G];
#ifdef HL
      simd<int32_t, 64> pl[G];
#endif
#ifdef HLS
      bool hot[G];
#endif
#pragma unroll
      for (int g = 0; g < G; g++) { S[g][0] = 0; S[g][1] = 0; }
      simd<float, 16> sk0 = block_load<float, 16>(skp + kb * 32), sk1 = block_load<float, 16>(skp + kb * 32 + 16); simd<float, 16> bk0 = block_load<float, 16>(bk + kb * 32), bk1 = block_load<float, 16>(bk + kb * 32 + 16);
      const float dk = float(kb) * 0.381966011f;
#pragma unroll
      for (int i = 0; i < 16; i++) {
        { const int j = i + NB - 1; const int kbj = (j >= 16) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB] = ld(kp, vp, kbj, j & 15); }
        if (i < 8) {
          const int t = i >> 2, s = i & 3;
#pragma unroll
          for (int g = 0; g < G; g++) {
#ifdef QRES
            S[g][t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g][t], ring[i % NB], qres[g][s]);
#else
            simd<int32_t, 64> a = block_load<int32_t, 64>(qp + (g * 4 + s) * 64 + kb * qz);
            S[g][t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g][t], ring[i % NB], a);
#endif
          }
        } else {
          if (i == 8) {
#if defined(HL) && !defined(HLS)
#pragma unroll
            for (int g = 0; g < G; g++) Oacc[g][7] = Oacc[g][7] + (tb[1][g] << LB);
#endif
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> srow = sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> f0 = convert<float>(S[g][0]) * srow * sk0.template replicate<8>() + bk0.template replicate<8>();
              simd<float, 128> f1 = convert<float>(S[g][1]) * srow * sk1.template replicate<8>() + bk1.template replicate<8>();
              simd<float, 8> rmx = max(rowmax8(f0), rowmax8(f1)); simd<float, 8> mn = max(m[g], rmx);
#ifdef HLS
#ifdef HLS0
              hot[g] = false;
#else
              hot[g] = ((rmx - mn) > -4.01f).any();
#endif
#endif   // hi byte can only be non-zero if some p >= 255/4095 of the running max
              if ((mn > m[g]).any()) {                       // rare: a row max grew -> rescale l and the s32 accumulators
                simd<float, 128> ab = exp2(m[g] - mn).template replicate_vs_w_hs<8, 1, 16, 0>(0);
                l[g] = l[g] * ab;
#pragma unroll
                for (int dn = 0; dn < 8; dn++) {
                  Oacc[g][dn] = convert<int32_t>(convert<float>(Oacc[g][dn]) * ab);
#ifdef HL2
                  Ohi[g][dn] = convert<int32_t>(convert<float>(Ohi[g][dn]) * ab);
#endif
                }
                m[g] = mn;
              }
              simd<float, 128> mb = m[g].template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> p0 = exp2(f0 - mb), p1 = exp2(f1 - mb);
              l[g] += p0 + p1;
              simd<float, 128> dd = dith + dk; dd = dd - convert<float>(convert<int32_t>(dd));
#ifdef HL   // PB-bit fixed point P = hi*2^LB + lo, two u8 operands
              simd<int32_t, 128> q0 = convert<int32_t>(p0 * float(PMAXF) + dd), q1 = convert<int32_t>(p1 * float(PMAXF) + dd);
#ifdef HLB   // split by bytes: lo = byte0 (8 bit), hi = byte1 (PBITS-8 bit), P = hi*256 + lo ; no ALU, only strided register copies
              simd<uint8_t, 256> pbh, pbl;
              auto vh = pbh.template bit_cast_view<uint8_t, 8, 32>(); auto vl = pbl.template bit_cast_view<uint8_t, 8, 32>();
              { auto b0 = q0.template bit_cast_view<uint8_t, 8, 64>(); auto b1 = q1.template bit_cast_view<uint8_t, 8, 64>();
                vl.template select<8, 1, 16, 1>(0, 0) = b0.template select<8, 1, 16, 4>(0, 0);
                vl.template select<8, 1, 16, 1>(0, 16) = b1.template select<8, 1, 16, 4>(0, 0);
                vh.template select<8, 1, 16, 1>(0, 0) = b0.template select<8, 1, 16, 4>(0, 1);
                vh.template select<8, 1, 16, 1>(0, 16) = b1.template select<8, 1, 16, 4>(0, 1); }
#else
              simd<uint8_t, 128> h0 = convert<uint8_t>(q0 >> LB), h1 = convert<uint8_t>(q1 >> LB), o0 = convert<uint8_t>(q0 & ((1 << LB) - 1)), o1 = convert<uint8_t>(q1 & ((1 << LB) - 1));
              simd<uint8_t, 256> pbh, pbl;
              auto vh = pbh.template bit_cast_view<uint8_t, 8, 32>(); auto vl = pbl.template bit_cast_view<uint8_t, 8, 32>();
              vh.template select<8, 1, 16, 1>(0, 0) = h0.template bit_cast_view<uint8_t, 8, 16>(); vh.template select<8, 1, 16, 1>(0, 16) = h1.template bit_cast_view<uint8_t, 8, 16>();
              vl.template select<8, 1, 16, 1>(0, 0) = o0.template bit_cast_view<uint8_t, 8, 16>(); vl.template select<8, 1, 16, 1>(0, 16) = o1.template bit_cast_view<uint8_t, 8, 16>();
#endif
              pa[g] = pbh.template bit_cast_view<int32_t>(); pl[g] = pbl.template bit_cast_view<int32_t>();
#else
              simd<uint8_t, 128> u0 = convert<uint8_t>(p0 * 255.f + dd), u1 = convert<uint8_t>(p1 * 255.f + dd);
              simd<uint8_t, 256> pb;
              auto v2 = pb.template bit_cast_view<uint8_t, 8, 32>();
              v2.template select<8, 1, 16, 1>(0, 0) = u0.template bit_cast_view<uint8_t, 8, 16>();
              v2.template select<8, 1, 16, 1>(0, 16) = u1.template bit_cast_view<uint8_t, 8, 16>();
              pa[g] = pb.template bit_cast_view<int32_t>();
#endif
            }
          }
          const int dn = i - 8;
#if defined(HL2)   // two persistent accumulators: no merge ALU (needs G=1 for GRF)
          {
#pragma unroll
            for (int g = 0; g < G; g++) {
              Ohi[g][dn] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(Ohi[g][dn], ring[i % NB], pa[g]);
              Oacc[g][dn] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(Oacc[g][dn], ring[i % NB], pl[g]);
            }
          }
#elif defined(HL) && defined(HLQ)   // ablation: quant cost only, single DPAS on hi (wrong output)
          {
#pragma unroll
            for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(Oacc[g][dn], ring[i % NB], pa[g]);
          }
#elif defined(HLS)   // selective: lo always, hi only when needed
          {
#pragma unroll
            for (int g = 0; g < G; g++) {
              Oacc[g][dn] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(Oacc[g][dn], ring[i % NB], pl[g]);
              if (hot[g]) { simd<int32_t, 128> t = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(zero, ring[i % NB], pa[g]); Oacc[g][dn] = Oacc[g][dn] + (t << LB); }
            }
          }
#elif defined(HL)   // pipelined: lo DPAS accumulates directly; hi DPAS -> transient t, merged (<<LB, +=) one step later so the DPAS->ALU latency is hidden
          {
#pragma unroll
            for (int g = 0; g < G; g++) tb[i & 1][g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(zero, ring[i % NB], pa[g]);
#pragma unroll
            for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(Oacc[g][dn], ring[i % NB], pl[g]);
            if (dn > 0) {
#pragma unroll
              for (int g = 0; g < G; g++) Oacc[g][dn > 0 ? dn - 1 : 0] = Oacc[g][dn > 0 ? dn - 1 : 0] + (tb[(i + 1) & 1][g] << LB);
            }
          }
#else
#pragma unroll
          for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(Oacc[g][dn], ring[i % NB], pa[g]);
#endif
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      #ifdef HL
#ifndef HLS
      Oacc[g][7] = Oacc[g][7] + (tb[1][g] << LB);
#endif
      simd<float, 128> ib = (1.0f / (rowsum8(l[g]) * float(PMAXF))).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#else
      simd<float, 128> ib = (1.0f / (rowsum8(l[g]) * 255.f)).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#endif
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) {
        simd<float, 16> svv = block_load<float, 16>(sv + h * D + dn * 16);
#ifdef HL2
        simd<float, 128> o = (convert<float>(Oacc[g][dn]) + convert<float>(Ohi[g][dn]) * 256.f) * ib * svv.template replicate<8>();
#else
        simd<float, 128> o = convert<float>(Oacc[g][dn]) * ib * svv.template replicate<8>();
#endif
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16))));
      }
    }
  }
};
template <int G, int NB>
struct FAS {
  const int32_t *Q8p, *K8p, *V8p; const float *sq, *sk, *sv, *bias; bf16 *Ob; const int *lst, *off, *nbq, *orow; int Lq, Lk, ldo, qz;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,16): 8 K tiles (t*4+s), 8 V tiles (dn)
    return i < 8 ? block_load<int32_t, 128>(kp + size_t(kb * 8 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + (i - 8)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = Lq / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT; const int tl = h * (Lq / 64) + (qt * G * 8) / 64; const int nkb = nbq[tl], *lp = lst + off[tl]; const float *bp = bias + size_t(off[tl]) * 32;
    const int32_t *qp = Q8p + (size_t(h) * (Lq / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (Lk / 32) * 8 * 128;
    const int32_t *vp = V8p + size_t(h) * (Lk / 32) * 8 * 128;
    const float *skp = sk + size_t(h) * Lk;
    simd<float, 8> sqr[G]; simd<float, 8> m[G]; simd<float, 128> l[G]; simd<int32_t, 128> Oacc[G][8];
#ifdef QRES
    simd<int32_t, 64> qres[G][4];
#pragma unroll
    for (int g = 0; g < G; g++)
#pragma unroll
      for (int s = 0; s < 4; s++) qres[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
#endif
    simd<float, 128> dith; { simd<float, 128> idx; for (int i = 0; i < 128; i++) idx[i] = float(i); dith = idx * 0.6180339887f; dith = dith - convert<float>(convert<int32_t>(dith)); }
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * Lq + size_t(qt * G + g) * 8); m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0;
    }
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, lp[0], i);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[G][2]; simd<int32_t, 64> pa[G];
#pragma unroll
      for (int g = 0; g < G; g++) { S[g][0] = 0; S[g][1] = 0; }
      simd<float, 16> sk0 = block_load<float, 16>(skp + lp[kb] * 32), sk1 = block_load<float, 16>(skp + lp[kb] * 32 + 16); simd<float, 16> bk0 = block_load<float, 16>(bp + kb * 32), bk1 = block_load<float, 16>(bp + kb * 32 + 16);
      const float dk = float(kb) * 0.381966011f;
#pragma unroll
      for (int i = 0; i < 16; i++) {
        { const int j = i + NB - 1; const int kbj = lp[(j >= 16) ? (kb + 1 < nkb ? kb + 1 : kb) : kb]; ring[j % NB] = ld(kp, vp, kbj, j & 15); }
        if (i < 8) {
          const int t = i >> 2, s = i & 3;
#pragma unroll
          for (int g = 0; g < G; g++) {
#ifdef QRES
            S[g][t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g][t], ring[i % NB], qres[g][s]);
#else
            simd<int32_t, 64> a = block_load<int32_t, 64>(qp + (g * 4 + s) * 64 + kb * qz);
            S[g][t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g][t], ring[i % NB], a);
#endif
          }
        } else {
          if (i == 8) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> srow = sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> f0 = convert<float>(S[g][0]) * srow * sk0.template replicate<8>() + bk0.template replicate<8>();
              simd<float, 128> f1 = convert<float>(S[g][1]) * srow * sk1.template replicate<8>() + bk1.template replicate<8>();
              simd<float, 8> mn = max(m[g], max(rowmax8(f0), rowmax8(f1)));
              if ((mn > m[g]).any()) {                       // rare: a row max grew -> rescale l and the s32 accumulators
                simd<float, 128> ab = exp2(m[g] - mn).template replicate_vs_w_hs<8, 1, 16, 0>(0);
                l[g] = l[g] * ab;
#pragma unroll
                for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = convert<int32_t>(convert<float>(Oacc[g][dn]) * ab);
                m[g] = mn;
              }
              simd<float, 128> mb = m[g].template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> p0 = exp2(f0 - mb), p1 = exp2(f1 - mb);
              l[g] += p0 + p1;
              simd<float, 128> dd = dith + dk; dd = dd - convert<float>(convert<int32_t>(dd));
              simd<uint8_t, 128> u0 = convert<uint8_t>(p0 * 255.f + dd), u1 = convert<uint8_t>(p1 * 255.f + dd);
              simd<uint8_t, 256> pb;
              auto v2 = pb.template bit_cast_view<uint8_t, 8, 32>();
              v2.template select<8, 1, 16, 1>(0, 0) = u0.template bit_cast_view<uint8_t, 8, 16>();
              v2.template select<8, 1, 16, 1>(0, 16) = u1.template bit_cast_view<uint8_t, 8, 16>();
              pa[g] = pb.template bit_cast_view<int32_t>();
            }
          }
          const int dn = i - 8;
#pragma unroll
          for (int g = 0; g < G; g++) Oacc[g][dn] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::u8>(Oacc[g][dn], ring[i % NB], pa[g]);
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ib = (1.0f / (rowsum8(l[g]) * 255.f)).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) {
        simd<float, 16> svv = block_load<float, 16>(sv + h * D + dn * 16);
        simd<float, 128> o = convert<float>(Oacc[g][dn]) * ib * svv.template replicate<8>();
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + size_t(orow[size_t(h) * Lq + row0 + r]) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16))));
      }
    }
  }
};

template <int G, int NB> static void run_fas(queue &q, const int32_t *Q8p, const int32_t *K8p, const int32_t *V8p, const float *sq, const float *sk, const float *sv, const float *bias, bf16 *Ob, const int *lst, const int *off, const int *nbq, const int *orow, int H, int Lq, int Lk) {
  size_t threads = size_t(H) * (Lq / (8 * G)); if (threads % LWG) { fprintf(stderr, "xfa: thread count %zu not a multiple of LWG=%d (use H multiple of 8)\n", threads, LWG); return; }
  q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAS<G, NB>{Q8p, K8p, V8p, sq, sk, sv, bias, Ob, lst, off, nbq, orow, Lq, Lk, H * D, 0});
}


static void vamax(queue &q, const bf16 *x, long srow, int H, int Lv, float *amax_u) {
  const int RB = 256; const int nrb = (Lv + RB - 1) / RB;
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * nrb + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) {
    size_t gi = it.get_global_id(0); if (gi >= size_t(H) * nrb) return;
    int h = int(gi / nrb), rb = int(gi % nrb); float mx[D];
    for (int d = 0; d < D; d++) mx[d] = 0.f;
    for (int r = rb * RB; r < sycl::min(Lv, (rb + 1) * RB); r++) { const bf16 *p = x + size_t(r) * srow + h * D; for (int d = 0; d < D; d++) mx[d] = sycl::fmax(mx[d], sycl::fabs(float(p[d]))); }
    for (int d = 0; d < D; d++) { sycl::atomic_ref<uint32_t, sycl::memory_order::relaxed, sycl::memory_scope::device, sycl::access::address_space::global_space> a(((uint32_t *)amax_u)[h * D + d]);
      a.fetch_max(sycl::bit_cast<uint32_t>(mx[d])); }
  });
}
static void pack_v8(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, const float *amax, float *sv, int32_t *V8p) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * (Lp / 4) * 8 + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) {
    size_t gi = it.get_global_id(0); if (gi >= size_t(H) * (Lp / 4) * 8) return;
    int dn = int(gi % 8); size_t t = gi / 8; int j = int(t % (Lp / 4)); int h = int(t / (Lp / 4));
    const int kb = j / 8, kq = j % 8;
    for (int n = 0; n < 16; n++) { int d = dn * 16 + n; float a = amax[h * D + d]; float s = a / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s;
      if (j == 0) sv[h * D + d] = s;
      uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int r = 4 * j + e; float v = r < Lv ? float(x[size_t(r) * srow + h * D + d]) : 0.f; int8_t b = int8_t(sycl::rint(sycl::fmin(127.f, sycl::fmax(-127.f, v * inv)))); w |= uint32_t(uint8_t(b)) << (8 * e); }
      V8p[((size_t(h) * (Lp / 32) + kb) * 8 + dn) * 128 + kq * 16 + n] = int32_t(w); }
  });
}

template <int G, int NB> static void run_faj(queue &q, const int32_t *Q8p, const int32_t *K8p, const int32_t *V8p, const float *sq, const float *sk, const float *sv, const float *bk, bf16 *Ob, int H, int Lp) {
  size_t threads = size_t(H) * (Lp / (8 * G)); if (threads % LWG) { fprintf(stderr, "xfa: thread count %zu not a multiple of LWG=%d (use H multiple of 8)\n", threads, LWG); return; }
  q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAJ2<G, NB>{Q8p, K8p, V8p, sq, sk, sv, bk, Ob, Lp, 0, H * D});
}


// ---- segment packers: pack rows [0,nrows) of src (row stride srow, [row][H][D]) into virtual rows [dr, dr+nrows) (dr multiple of 4) ----
static void seg_q(queue &q, const bf16 *x, long srow, int H, int nrows, int dr, int Lq, int32_t *Q8p, float *sq, float mul) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * nrows + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) {
    size_t gi = it.get_global_id(0); if (gi >= size_t(H) * nrows) return;
    int h = int(gi / nrows), i = int(gi % nrows); int row = dr + i; const int qg = row / 8, r = row % 8; const size_t base = size_t(h) * (Lq / 8) + qg;
    float v[D]; float mx = 0.f; const bf16 *p = x + size_t(i) * srow + h * D;
    for (int d = 0; d < D; d++) { v[d] = float(p[d]); mx = sycl::fmax(mx, sycl::fabs(v[d])); }
    float s = mx / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s; sq[size_t(h) * Lq + row] = s * mul;
    for (int s4 = 0; s4 < 4; s4++) for (int dw = 0; dw < 8; dw++) { uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int8_t b = int8_t(sycl::rint(v[32 * s4 + 4 * dw + e] * inv)); w |= uint32_t(uint8_t(b)) << (8 * e); }
      Q8p[(base * 4 + s4) * 64 + r * 8 + dw] = int32_t(w); }
  });
}
static void seg_k(queue &q, const bf16 *x, long srow, int H, int nrows, int dr, int Lk, int32_t *K8p, float *sk) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * nrows + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) {
    size_t gi = it.get_global_id(0); if (gi >= size_t(H) * nrows) return;
    int h = int(gi / nrows), i = int(gi % nrows); int row = dr + i; const int kb = row / 16, n = row % 16;
    float v[D]; float mx = 0.f; const bf16 *p = x + size_t(i) * srow + h * D;
    for (int d = 0; d < D; d++) { v[d] = float(p[d]); mx = sycl::fmax(mx, sycl::fabs(v[d])); }
    float s = mx / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s; sk[size_t(h) * Lk + row] = s;
    for (int s4 = 0; s4 < 4; s4++) for (int dw = 0; dw < 8; dw++) { uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int8_t b = int8_t(sycl::rint(v[32 * s4 + 4 * dw + e] * inv)); w |= uint32_t(uint8_t(b)) << (8 * e); }
      K8p[((size_t(h) * (Lk / 16) + kb) * 4 + s4) * 128 + dw * 16 + n] = int32_t(w); }
  });
}
static void seg_vamax(queue &q, const bf16 *x, long srow, int H, int nrows, float *amax_u) {
  const int RB = 256; const int nrb = (nrows + RB - 1) / RB;
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * nrb + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) {
    size_t gi = it.get_global_id(0); if (gi >= size_t(H) * nrb) return;
    int h = int(gi / nrb), rb = int(gi % nrb); float mx[D];
    for (int d = 0; d < D; d++) mx[d] = 0.f;
    for (int r = rb * RB; r < sycl::min(nrows, (rb + 1) * RB); r++) { const bf16 *p = x + size_t(r) * srow + h * D; for (int d = 0; d < D; d++) mx[d] = sycl::fmax(mx[d], sycl::fabs(float(p[d]))); }
    for (int d = 0; d < D; d++) { sycl::atomic_ref<uint32_t, sycl::memory_order::relaxed, sycl::memory_scope::device, sycl::access::address_space::global_space> a(((uint32_t *)amax_u)[h * D + d]);
      a.fetch_max(sycl::bit_cast<uint32_t>(mx[d])); }
  });
}
static void seg_v(queue &q, const bf16 *x, long srow, int H, int nrows, int dr, int Lk, const float *amax, float *sv, int32_t *V8p) {
  const int nq = (nrows + 3) / 4;
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * nq * 8 + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) {
    size_t gi = it.get_global_id(0); if (gi >= size_t(H) * nq * 8) return;
    int dn = int(gi % 8); size_t t = gi / 8; int jj = int(t % nq); int h = int(t / nq); int j = dr / 4 + jj;
    const int kb = j / 8, kq = j % 8;
    for (int n = 0; n < 16; n++) { int d = dn * 16 + n; float a = amax[h * D + d]; float s = a / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s;
      if (jj == 0) sv[h * D + d] = s;
      uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int r = 4 * jj + e; float v = r < nrows ? float(x[size_t(r) * srow + h * D + d]) : 0.f; int8_t b = int8_t(sycl::rint(sycl::fmin(127.f, sycl::fmax(-127.f, v * inv)))); w |= uint32_t(uint8_t(b)) << (8 * e); }
      V8p[((size_t(h) * (Lk / 32) + kb) * 8 + dn) * 128 + kq * 16 + n] = int32_t(w); }
  });
}


// ---- FAV: K int8 (QK s8) + V int8 per-token scale, loaded as int8 (half the V bytes), converted to fp16 in GRF; P*sv -> fp16; PV on fp16 DPAS ----
// V8 layout: [h][kb16][j=4][256 int16]: tile(dn=2j+e) = 128 int16 at e*128 = [p=8][n=16], int16 = (key 2p, key 2p+1) as 2 int8
constexpr float VSC = 256.f;
template <int G, int NB>
struct FAV {
  const int32_t *Q8p, *K8p, *V8p; const float *sq, *sk, *svs, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {
    return i < 4 ? block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 4 + (i - 4)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = V8p + size_t(h) * (L / 16) * 4 * 128;
    const float *skp = sk + size_t(h) * L; const float *svp = svs + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G];
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    const int nkb = L / 16;
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, 0, i);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[G]; simd<int32_t, 64> pa[G];
#pragma unroll
      for (int g = 0; g < G; g++) S[g] = 0;
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16); simd<float, 16> svv = block_load<float, 16>(svp + kb * 16);
#pragma unroll
      for (int i = 0; i < 8; i++) {
        { const int j = i + NB - 1; const int kbj = (j >= 8) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB] = ld(kp, vp, kbj, j % 8); }
        if (i < 4) {
#pragma unroll
          for (int g = 0; g < G; g++) S[g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g], ring[i % NB], qa[g][i]);
        } else {
          if (i == 4) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> Sf = convert<float>(S[g]);
              Sf = Sf * sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
              simd<float, 8> rm = rowmax8(Sf);
              simd<float, 8> mn = max(m[g], rm); simd<float, 8> alpha = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> ab = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
              l[g] = l[g] * ab + p0;
#pragma unroll
              for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
              simd<sycl::half, 128> b0 = convert<sycl::half>(p0 * svv.template replicate<8>());
              pa[g] = b0.template bit_cast_view<int32_t>();
            }
          }
#pragma unroll
          for (int e = 0; e < 2; e++) {
            simd<int8_t, 256> src = ring[i % NB].template bit_cast_view<int8_t>().template select<256, 1>(e * 256);
#if defined(VABL)   // timing-only: no int8->fp16 conversion (wrong output)
            simd<int32_t, 128> bt = ring[i % NB]; (void)src;
#elif defined(VBIT)  // bit trick: biased unsigned bytes -> fp16 (1024+u) via integer ops
            simd<uint32_t, 128> x = ring[i % NB].template bit_cast_view<uint32_t>(); (void)src;
            simd<int32_t, 128> bt = (e == 0 ? (x & 0x00FF00FFu) : ((x >> 8) & 0x00FF00FFu)) | 0x64006400u;
#else
            simd<sycl::half, 256> hv = convert<sycl::half>(src);
            simd<int32_t, 128> bt = hv.template bit_cast_view<int32_t>();
#endif
#pragma unroll
            for (int g = 0; g < G; g++) Oacc[g][(i - 4) * 2 + e] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::fp16, PT::fp16>(Oacc[g][(i - 4) * 2 + e], bt, pa[g]);
          }
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ib = (1.0f / (rowsum8(l[g]) * VSC)).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = Oacc[g][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};
static void pack_v8t(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, float *svs) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * Lp + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * Lp) return;
    int h = int(gi / Lp), row = int(gi % Lp); float mx = 0.f;
    if (row < Lv) { const bf16 *p = x + size_t(row) * srow + h * D; for (int d = 0; d < D; d++) mx = sycl::fmax(mx, sycl::fabs(float(p[d]))); }
    svs[gi] = mx / 127.f * VSC; });
}
static void pack_v8t2(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *V8p, const float *svs) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * (Lp / 2) * 8 + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * (Lp / 2) * 8) return;
    size_t t = gi; int dn = int(t % 8); t /= 8; int j = int(t % (Lp / 2)); int h = int(t / (Lp / 2));
    const int kb = j / 8, p = j % 8; const int r0 = 2 * j, r1 = 2 * j + 1;
    float s0 = svs[size_t(h) * Lp + r0] / VSC, s1 = svs[size_t(h) * Lp + r1] / VSC; float i0 = s0 > 0.f ? 1.f / s0 : 0.f, i1 = s1 > 0.f ? 1.f / s1 : 0.f;
    int16_t *o16 = reinterpret_cast<int16_t *>(V8p);
    for (int n = 0; n < 16; n++) { int d = dn * 16 + n;
      float a = r0 < Lv ? float(x[size_t(r0) * srow + h * D + d]) : 0.f, b = r1 < Lv ? float(x[size_t(r1) * srow + h * D + d]) : 0.f;
      int8_t qa = int8_t(sycl::rint(sycl::fmin(127.f, sycl::fmax(-127.f, a * i0)))), qb = int8_t(sycl::rint(sycl::fmin(127.f, sycl::fmax(-127.f, b * i1))));
      o16[(((size_t(h) * (Lp / 16) + kb) * 4 + dn / 2) * 256) + (dn % 2) * 128 + p * 16 + n] = int16_t(uint16_t(uint8_t(qa)) | (uint16_t(uint8_t(qb)) << 8)); }
  });
}

// ---- FAV2: 32-key blocks. V int8 (biased u=q+128, per-token scale folded into P), dword = (A_2w, B_2w, A_2w+1, B_2w+1) for key groups A (0..15), B (16..31) of the block.
// B operand fp16 = bits(0x6400|u) = 1024+u via AND/OR (one BFN) ; O = (Oacc - 1152*z)/(l*VSC), z = sum_k p*sv_k.
template <int G, int NB>
struct FAV2 {
  const int32_t *Q8p, *K8p, *V8p; const float *sq, *sk, *svs, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,16): 8 K tiles (t*4+s), 8 V tiles (dn)
    return i < 8 ? block_load<int32_t, 128>(kp + size_t(kb * 8 + i) * 128) : block_load<int32_t, 128>(vp + size_t(kb * 8 + (i - 8)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 32) * 8 * 128;
    const int32_t *vp = V8p + size_t(h) * (L / 32) * 8 * 128;
    const float *skp = sk + size_t(h) * L; const float *svp = svs + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
#ifdef VCH
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G];
#else
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G], z[G];
#endif
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#ifndef VCH
      z[g] = 0.f;
#endif
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    const int nkb = L / 32;
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, 0, i);
    simd<uint32_t, 128> cA = 0x64006400u, cB = 0x64006400u;
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[G][2]; simd<int32_t, 64> pa[G][2];
#pragma unroll
      for (int g = 0; g < G; g++) { S[g][0] = 0; S[g][1] = 0; }
      simd<float, 16> sk0 = block_load<float, 16>(skp + kb * 32), sk1 = block_load<float, 16>(skp + kb * 32 + 16); simd<float, 16> bk0 = block_load<float, 16>(bk + kb * 32), bk1 = block_load<float, 16>(bk + kb * 32 + 16);
#ifndef VCH
      simd<float, 16> sv0 = block_load<float, 16>(svp + kb * 32), sv1 = block_load<float, 16>(svp + kb * 32 + 16);
#endif
#pragma unroll
      for (int i = 0; i < 16; i++) {
        { const int j = i + NB - 1; const int kbj = (j >= 16) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB] = ld(kp, vp, kbj, j & 15); }
        if (i < 8) {
          const int t = i >> 2, s = i & 3;
#pragma unroll
          for (int g = 0; g < G; g++) S[g][t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g][t], ring[i % NB], qa[g][s]);
        } else {
          if (i == 8) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> srow = sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> f0 = convert<float>(S[g][0]) * srow * sk0.template replicate<8>() + bk0.template replicate<8>();
              simd<float, 128> f1 = convert<float>(S[g][1]) * srow * sk1.template replicate<8>() + bk1.template replicate<8>();
              simd<float, 8> mn = max(m[g], max(rowmax8(f0), rowmax8(f1))); simd<float, 8> alpha = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> ab = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> mb = mn.template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> p0 = exp2(f0 - mb), p1 = exp2(f1 - mb);
#ifdef VCH
              simd<float, 128> w0 = p0, w1 = p1;
              l[g] = l[g] * ab + p0 + p1;
#else
              simd<float, 128> w0 = p0 * sv0.template replicate<8>(), w1 = p1 * sv1.template replicate<8>();
              l[g] = l[g] * ab + p0 + p1; z[g] = z[g] * ab + w0 + w1;
#endif
#pragma unroll
              for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
              simd<sycl::half, 128> h0 = convert<sycl::half>(w0), h1 = convert<sycl::half>(w1);
              pa[g][0] = h0.template bit_cast_view<int32_t>(); pa[g][1] = h1.template bit_cast_view<int32_t>();
            }
          }
          const int dn = i - 8;
          simd<uint32_t, 128> x = ring[i % NB].template bit_cast_view<uint32_t>();
#ifdef V2ABL
          simd<uint32_t, 128> uA = x, uB = x;
#elif defined(V2DEN)   // fp16 denormal = u * 2^-24 (AND only; B plane needs one shift)
          simd<uint32_t, 128> uA = x & 0x00FF00FFu, uB = (x >> 8) & 0x00FF00FFu;
#elif defined(V2MOV)
          simd<uint32_t, 128> uA, uB;
          { auto xb = x.template bit_cast_view<uint8_t>(); auto ab = cA.template bit_cast_view<uint8_t>(); auto bb = cB.template bit_cast_view<uint8_t>();
            ab.template select<256, 2>(0) = xb.template select<256, 2>(0); bb.template select<256, 2>(0) = xb.template select<256, 2>(1); uA = cA; uB = cB; }
#else
          simd<uint32_t, 128> uA = (x & 0x00FF00FFu) | 0x64006400u, uB = ((x >> 8) & 0x00FF00FFu) | 0x64006400u;
#endif
          simd<int32_t, 128> bA = uA.template bit_cast_view<int32_t>(), bB = uB.template bit_cast_view<int32_t>();
#pragma unroll
          for (int g = 0; g < G; g++) {
            Oacc[g][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::fp16, PT::fp16>(Oacc[g][dn], bA, pa[g][0]);
            Oacc[g][dn] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::fp16, PT::fp16>(Oacc[g][dn], bB, pa[g][1]);
          }
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
#ifdef VCH
      simd<float, 8> rl = rowsum8(l[g]);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      #ifdef V2DEN
      simd<float, 128> zc = (rl * 128.f).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#else
      simd<float, 128> zc = (rl * 1152.f).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#endif
#else
      simd<float, 128> ib = (1.0f / (rowsum8(l[g]) * VSC)).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      simd<float, 128> zc = (rowsum8(z[g]) * 1152.f).template replicate_vs_w_hs<8, 1, 16, 0>(0);
#endif
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) {
#ifdef VCH
        simd<float, 16> svc = block_load<float, 16>(svs + h * D + dn * 16);
#ifdef V2DEN
        simd<float, 128> o = (Oacc[g][dn] * 16777216.f - zc) * ib * svc.template replicate<8>();
#else
        simd<float, 128> o = (Oacc[g][dn] - zc) * ib * svc.template replicate<8>();
#endif
#else
        simd<float, 128> o = (Oacc[g][dn] - zc) * ib;
#endif
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};
static void pack_v8c(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *V8p, const float *amax, float *svc) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * (Lp / 4) * 8 + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * (Lp / 4) * 8) return;
    size_t t = gi; int dn = int(t % 8); t /= 8; int jq = int(t % (Lp / 4)); int h = int(t / (Lp / 4));
    const int kb = jq / 8, w = jq % 8; const int ka0 = kb * 32 + 2 * w, kb0 = kb * 32 + 16 + 2 * w; const int rows[4] = {ka0, kb0, ka0 + 1, kb0 + 1};
    for (int n = 0; n < 16; n++) { int d = dn * 16 + n; float sc = amax[h * D + d] / 127.f; if (sc == 0.f) sc = 1.f; float iv = 1.f / sc; if (jq == 0) svc[h * D + d] = sc; uint32_t wd = 0;
      for (int e = 0; e < 4; e++) { float a = rows[e] < Lv ? float(x[size_t(rows[e]) * srow + h * D + d]) : 0.f;
        int qv = int(sycl::rint(sycl::fmin(127.f, sycl::fmax(-127.f, a * iv)))) + 128; wd |= uint32_t(qv) << (8 * e); }
      V8p[((size_t(h) * (Lp / 32) + kb) * 8 + dn) * 128 + w * 16 + n] = int32_t(wd); }
  });
}
static void pack_v8b(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *V8p, const float *svs) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * (Lp / 4) * 8 + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * (Lp / 4) * 8) return;
    // item = (h, key-quad index jq over groups of 2 pairs, dn): dword (kb32, dn, w, n) = bytes (A_2w, B_2w, A_2w+1, B_2w+1), A = keys 32kb + [0,16), B = 32kb + 16 + [0,16)
    size_t t = gi; int dn = int(t % 8); t /= 8; int jq = int(t % (Lp / 4)); int h = int(t / (Lp / 4));
    const int kb = jq / 8, w = jq % 8; const int ka0 = kb * 32 + 2 * w, kb0 = kb * 32 + 16 + 2 * w; const int rows[4] = {ka0, kb0, ka0 + 1, kb0 + 1};
    float iv[4];
    for (int e = 0; e < 4; e++) { float s = svs[size_t(h) * Lp + rows[e]] / VSC; iv[e] = s > 0.f ? 1.f / s : 0.f; }
    for (int n = 0; n < 16; n++) { int d = dn * 16 + n; uint32_t wd = 0;
      for (int e = 0; e < 4; e++) { float a = rows[e] < Lv ? float(x[size_t(rows[e]) * srow + h * D + d]) : 0.f;
        int qv = int(sycl::rint(sycl::fmin(127.f, sycl::fmax(-127.f, a * iv[e])))) + 128; wd |= uint32_t(qv) << (8 * e); }
      V8p[((size_t(h) * (Lp / 32) + kb) * 8 + dn) * 128 + w * 16 + n] = int32_t(wd); }
  });
}

// ---- FAL: FAI2 with 2D block loads. K tiles (4x512B) and V tiles (8x512B) are fetched as 1 KB chunks (16 dwords wide x 16 rows) by lsc_load_block2d: 6 SENDs per 16 keys instead of 12 (and 1 KB granularity).
// physical layout is unchanged (tile = 128 dwords = 8 rows x 16 dwords), the surface is the packed array viewed as [rows][16 dwords].
template <int G, int NC>
struct FAL {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  static inline simd<int32_t, 256> ld2(const int32_t *base, size_t dwoff) {
    return load_2d<int32_t, 16, 16, 1, false, false>(base, 63u, (1u << 22) - 1, 63u, 0, int(dwoff / 16));
  }
  inline simd<int32_t, 256> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,6): 2 K chunks, 4 V chunks
    return i < 2 ? ld2(kp, size_t(kb * 4 + 2 * i) * 128) : ld2(vp, size_t(kb * 8 + 2 * (i - 2)) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
    simd<float, 128> Oacc[G][8]; simd<float, 8> m[G]; simd<float, 128> l[G];
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    const int nkb = L / 16;
    simd<int32_t, 256> ring[NC];
#pragma unroll
    for (int i = 0; i < NC - 1; i++) ring[i] = ld(kp, vp, 0, i);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> S[G]; simd<int32_t, 64> pa[G];
#pragma unroll
      for (int g = 0; g < G; g++) S[g] = 0;
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 6; i++) {
        { const int j = i + NC - 1; const int kbj = (j >= 6) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NC] = ld(kp, vp, kbj, j % 6); }
        if (i < 2) {
#pragma unroll
          for (int e = 0; e < 2; e++) {
#pragma unroll
            for (int g = 0; g < G; g++) S[g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[g], simd<int32_t, 128>(ring[i % NC].template select<128, 1>(128 * e)), qa[g][2 * i + e]);
          }
        } else {
          if (i == 2) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> Sf = convert<float>(S[g]);
              Sf = Sf * sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
              simd<float, 8> rm = rowmax8(Sf);
              simd<float, 8> mn = max(m[g], rm); simd<float, 8> alpha = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> ab = alpha.template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
              l[g] = l[g] * ab + p0;
#pragma unroll
              for (int dn = 0; dn < 8; dn++) Oacc[g][dn] *= ab;
              simd<bf16, 128> b0 = convert<bf16>(p0);
              pa[g] = b0.template bit_cast_view<int32_t>();
            }
          }
#pragma unroll
          for (int e = 0; e < 2; e++) {
#pragma unroll
            for (int g = 0; g < G; g++) Oacc[g][2 * (i - 2) + e] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[g][2 * (i - 2) + e], simd<int32_t, 128>(ring[i % NC].template select<128, 1>(128 * e)), pa[g]);
          }
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ib = (1.0f / rowsum8(l[g])).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = Oacc[g][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};

// FAI8<G,NB,M>: compressed-Oacc attention. Resident accumulator Oc is fp16 (128 half = 4 GRF per tile-dn instead of 8). Per chunk of M key-blocks (16 keys each):
// QK for all M blocks, ONE chunk row-max / alpha (lazy rescale granularity = chunk), P kept as bf16 tiles, then PV in dn-major order so the fp32 DPAS accumulator
// is TRANSIENT (8 GRF per tile, lives only across the M V tiles of one dn): acc = float(Oc)*alpha; acc = dpas(acc, V[kb][dn], P[kb]) (M times); Oc = half(acc).
// Tile stream per chunk (12*M tiles): 4*M int8 K tiles (block-major) then 8*M bf16 V tiles (dn-major, kb inner). Needs (12*M) % NB == 0 and Lp/16 % M == 0.
#ifndef OSC
#define OSC 0
#endif
template <int G, int NB, int M>
struct FAI8 {
  static_assert((12 * M) % NB == 0, "FAI8: ring slot must continue across chunk boundary");
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
  inline simd<int32_t, 128> ld(const int32_t *kp, const int32_t *vp, int kb0, int i) const {
    if (i < 4 * M) return block_load<int32_t, 128>(kp + size_t((kb0 + i / 4) * 4 + (i % 4)) * 128);
    const int j = i - 4 * M; return block_load<int32_t, 128>(vp + size_t((kb0 + j % M) * 8 + j / M) * 128);
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    constexpr int T = 12 * M;
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * G) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[G][4]; simd<float, 8> sqr[G];
    simd<half, 128> Oc[G][8]; simd<float, 8> m[G], l[G];
#pragma unroll
    for (int g = 0; g < G; g++) {
      sqr[g] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * G + g) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[g][s] = block_load<int32_t, 64>(qp + (g * 4 + s) * 64);
      m[g] = -INFINITY; l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oc[g][dn] = half(0.f);
    }
    const int nkb = L / 16;
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, 0, i);
    for (int kc = 0; kc < nkb; kc += M) {
      simd<int32_t, 128> S[M][G]; simd<int32_t, 64> pa[M][G]; simd<float, 8> alp[G]; simd<float, 128> acc[G];
      simd<float, 16> skv[M], bkv[M];
#pragma unroll
      for (int b = 0; b < M; b++) { skv[b] = block_load<float, 16>(skp + (kc + b) * 16); bkv[b] = block_load<float, 16>(bk + (kc + b) * 16); }
#pragma unroll
      for (int i = 0; i < T; i++) {
        { const int j = i + NB - 1; const int kcj = (j >= T) ? (kc + M < nkb ? kc + M : kc) : kc; ring[j % NB] = ld(kp, vp, kcj, j % T); }
        if (i < 4 * M) {
          const int b = i / 4, s = i % 4;
#pragma unroll
          for (int g = 0; g < G; g++) { if (s == 0) S[b][g] = 0; S[b][g] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[b][g], ring[i % NB], qa[g][s]); }
        } else {
          if (i == 4 * M) {
#pragma unroll
            for (int g = 0; g < G; g++) {
              simd<float, 128> Sf[M]; simd<float, 8> rm = -INFINITY;
#pragma unroll
              for (int b = 0; b < M; b++) {
                Sf[b] = convert<float>(S[b][g]);
                Sf[b] = Sf[b] * sqr[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv[b].template replicate<8>() + bkv[b].template replicate<8>();
                simd<float, 64> f1 = max(simd<float, 64>(Sf[b].template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf[b].template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
                simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
                simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
                simd<float, 8> r1 = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
                rm = max(rm, r1);
              }
              simd<float, 8> mn = max(m[g], rm); alp[g] = exp2(m[g] - mn); m[g] = mn;
              simd<float, 128> mnr = mn.template replicate_vs_w_hs<8, 1, 16, 0>(0);
              simd<float, 128> ps = 0.f;
#pragma unroll
              for (int b = 0; b < M; b++) {
                simd<float, 128> p0 = exp2(Sf[b] - mnr); ps += p0;
                simd<bf16, 128> b0 = convert<bf16>(OSC ? p0 * (1.0f / float(1 << OSC)) : p0); pa[b][g] = b0.template bit_cast_view<int32_t>();
              }
              {
                simd<float, 64> f1 = ps.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + ps.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
                simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
                simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
                l[g] = l[g] * alp[g] + (f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1));
              }
            }
          }
          const int j2 = i - 4 * M; const int dn = j2 / M, kbv = j2 % M;
#pragma unroll
          for (int g = 0; g < G; g++) {
            if (kbv == 0) acc[g] = convert<float>(Oc[g][dn]) * alp[g].template replicate_vs_w_hs<8, 1, 16, 0>(0);
            acc[g] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(acc[g], ring[i % NB], pa[kbv][g]);
            if (kbv == M - 1) Oc[g][dn] = convert<half>(acc[g]);
          }
        }
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 8> rl = l[g];
      simd<float, 128> ib = (float(1 << OSC) / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = convert<float>(Oc[g][dn]) * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};

// ===== GEMM-style attention (structure A): K1 = QK INT8 GEMM with fused epilogue (scale, block row max, fp16 block-local scores), K2 = exp + bf16 PV GEMM =====
// No INT32 matrix leaves the GRF. Scores are stored as s' = s - rowmax(block) (fp16, <=0) plus the per-(row, 16-key block) max, so no cross-block rescale exists:
//   P = exp2(s' + (mblk - mfinal)), O = sum_kb P V, l = sum P, mfinal = max_kb mblk (pre-scan in K2).
// Layout: S' tile (8 rows x 16 keys, 128 half) at ((h*(L/8)+tile)*nkb + kb)*128; M at ((h*(L/8)+tile)*nkb + kb)*8.
template <int RT, int NB>
struct GK1 {
  static_assert(4 % NB == 0, "GK1 ring must divide 4");
  const int32_t *Q8p, *K8p; const float *sq, *sk, *bk; half *Sb; float *Mb; int L; int KS;
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * RT); const int ks = int(id[0]) % KS; const int r = int(id[0]) / KS; const int h = r / NQT; const int qt = r % NQT;
    const int nkb = L / 16; const int per = nkb / KS; const int kb0 = ks * per, kb1 = kb0 + per;
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qt) * RT) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 64> qa[RT][4]; simd<float, 8> sqr[RT];
#pragma unroll
    for (int t = 0; t < RT; t++) {
      sqr[t] = block_load<float, 8>(sq + size_t(h) * L + size_t(qt * RT + t) * 8);
#pragma unroll
      for (int s = 0; s < 4; s++) qa[t][s] = block_load<int32_t, 64>(qp + (t * 4 + s) * 64);
    }
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = block_load<int32_t, 128>(kp + size_t(kb0 * 4 + i) * 128);
    for (int kb = kb0; kb < kb1; kb++) {
      simd<int32_t, 128> S[RT];
#pragma unroll
      for (int t = 0; t < RT; t++) S[t] = 0;
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 4; i++) {
        { const int j = i + NB - 1; const int kbj = (j >= 4) ? (kb + 1 < kb1 ? kb + 1 : kb) : kb; ring[j % NB] = block_load<int32_t, 128>(kp + size_t(kbj * 4 + (j % 4)) * 128); }
#pragma unroll
        for (int t = 0; t < RT; t++) S[t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[t], ring[i % NB], qa[t][i]);
      }
#pragma unroll
      for (int t = 0; t < RT; t++) {
        simd<float, 128> Sf = convert<float>(S[t]);
        Sf = Sf * sqr[t].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
        simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
        simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
        simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
        simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
        const size_t o = (size_t(h) * (L / 8) + size_t(qt * RT + t)) * size_t(nkb) + kb;
        block_store<half, 128>(Sb + o * 128, convert<half>(Sf - rm.template replicate_vs_w_hs<8, 1, 16, 0>(0)));
        block_store<float, 8>(Mb + o * 8, rm);
      }
    }
  }
};
template <int G, int NB>
struct GK2 {
  static_assert(8 % NB == 0, "GK2 ring must divide 8");
  const half *Sb; const float *Mb; const int32_t *Vp; bf16 *Ob; int L; int ldo;
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    const int NQT = L / (8 * G); const int h = int(id[0]) / NQT; const int qt = int(id[0]) % NQT; const int nkb = L / 16;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    simd<float, 8> mf[G]; simd<float, 128> l[G], Oacc[G][8]; simd<float, 128> dummy;
#pragma unroll
    for (int g = 0; g < G; g++) {
      const float *mp = Mb + (size_t(h) * (L / 8) + size_t(qt * G + g)) * size_t(nkb) * 8;
      simd<float, 32> mx = -INFINITY;
      for (int kb = 0; kb < nkb; kb += 4) mx = max(mx, block_load<float, 32>(mp + kb * 8));
      mf[g] = max(max(simd<float, 8>(mx.template select<8, 1>(0)), simd<float, 8>(mx.template select<8, 1>(8))), max(simd<float, 8>(mx.template select<8, 1>(16)), simd<float, 8>(mx.template select<8, 1>(24))));
      l[g] = 0.f;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) Oacc[g][dn] = 0.f;
    }
    simd<int32_t, 128> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = block_load<int32_t, 128>(vp + size_t(i) * 128);
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 64> pa[G];
#pragma unroll
      for (int g = 0; g < G; g++) {
        const size_t o = (size_t(h) * (L / 8) + size_t(qt * G + g)) * size_t(nkb) + kb;
        simd<float, 128> sf = convert<float>(block_load<half, 128>(Sb + o * 128));
        simd<float, 8> d = block_load<float, 8>(Mb + o * 8) - mf[g];
        simd<float, 128> p0 = exp2(sf + d.template replicate_vs_w_hs<8, 1, 16, 0>(0));
        l[g] += p0;
        simd<bf16, 128> b0 = convert<bf16>(p0); pa[g] = b0.template bit_cast_view<int32_t>();
      }
#pragma unroll
      for (int i = 0; i < 8; i++) {
        { const int j = i + NB - 1; const int kbj = (j >= 8) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB] = block_load<int32_t, 128>(vp + size_t(kbj * 8 + (j % 8)) * 128); }
#pragma unroll
        for (int g = 0; g < G; g++) Oacc[g][i] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[g][i], ring[i % NB], pa[g]);
      }
    }
#pragma unroll
    for (int g = 0; g < G; g++) {
      simd<float, 128> ls = l[g];
      simd<float, 64> f1 = ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qt * G + g) * 8;
#pragma unroll
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> o = Oacc[g][dn] * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(o.template select<16, 1>(r * 16)))); }
    }
  }
};

// ===== KVC<G,NQ,GS>: K/V-centric attention. One 16-key block of K (4 tiles) and V (8 tiles) is loaded into GRF ONCE (96 GRF) and DPAS is issued for NQ consecutive Q groups of G tiles (8 rows each).
// The online-softmax state of every Q tile (O fp32 [8 dn x 512 B], m [8], l [128 lanes]) is NOT GRF-resident: it lives in SLM (GS=false, private slice per thread) or in global scratch (GS=true) and is streamed per dn:
//   O_dn = load(state)*alpha ; O_dn = dpas(O_dn, V_dn, P) ; store(state).   State bytes per tile: 4640.
template <int G, int NQ, bool GS>
struct KVC {
  const int32_t *Q8p, *K8p, *Vp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo; float *scr;
  template <int N> inline simd<float, N> ldf(uint32_t off) const SYCL_ESIMD_FUNCTION { if constexpr (GS) return block_load<float, N>(scr + off / 4); else return slm_block_load<float, N>(off); }
  template <int N> inline void stf(uint32_t off, simd<float, N> v) const SYCL_ESIMD_FUNCTION { if constexpr (GS) block_store<float, N>(scr + off / 4, v); else slm_block_store<float, N>(off, v); }
  inline simd<float, 128> ld128(uint32_t off) const SYCL_ESIMD_FUNCTION { simd<float, 128> r; r.template select<64, 1>(0) = ldf<64>(off); r.template select<64, 1>(64) = ldf<64>(off + 256); return r; }
  inline void st128(uint32_t off, simd<float, 128> v) const SYCL_ESIMD_FUNCTION { stf<64>(off, simd<float, 64>(v.template select<64, 1>(0))); stf<64>(off + 256, simd<float, 64>(v.template select<64, 1>(64))); }
  static inline uint32_t soffs(size_t gid, int lid, int t) SYCL_ESIMD_FUNCTION { return GS ? uint32_t((gid * (G * NQ) + t) * 4640) : uint32_t((lid * (G * NQ) + t) * 4640); }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
    constexpr int T = G * NQ; constexpr int SB = 4640;
    if constexpr (!GS) slm_init<8 * T * SB>();
    const int NT = L / (8 * T); const int h = int(id[0]) / NT; const int qs = int(id[0]) % NT; const int lid = int(nit.get_local_id(0));
    const int32_t *qp = Q8p + (size_t(h) * (L / 8) + size_t(qs) * T) * 4 * 64;
    const int32_t *kp = K8p + size_t(h) * (L / 16) * 4 * 128;
    const int32_t *vp = Vp + size_t(h) * (L / 16) * 8 * 128;
    const float *skp = sk + size_t(h) * L;
    simd<float, 128> z = 0.f; simd<float, 8> ninf = -INFINITY;
    for (int t = 0; t < T; t++) { const uint32_t o = soffs(id[0], lid, t);
#pragma unroll
      for (int dn = 0; dn < 8; dn++) st128(o + dn * 512, z);
      stf<8>(o + 4096, ninf); st128(o + 4128, z); }
    simd<float, 8> sqr[T];
#pragma unroll
    for (int t = 0; t < T; t++) sqr[t] = block_load<float, 8>(sq + size_t(h) * L + size_t(qs * T + t) * 8);
    const int nkb = L / 16;
    for (int kb = 0; kb < nkb; kb++) {
      simd<int32_t, 128> kv[12];
#pragma unroll
      for (int i = 0; i < 4; i++) kv[i] = block_load<int32_t, 128>(kp + size_t(kb * 4 + i) * 128);
#pragma unroll
      for (int i = 0; i < 8; i++) kv[4 + i] = block_load<int32_t, 128>(vp + size_t(kb * 8 + i) * 128);
      simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int qg = 0; qg < NQ; qg++) {
        simd<int32_t, 64> pa[G]; simd<float, 8> alpha[G];
#pragma unroll
        for (int g = 0; g < G; g++) {
          const int t = qg * G + g; const uint32_t o = soffs(id[0], lid, t);
          simd<int32_t, 128> S = 0;
#pragma unroll
          for (int s = 0; s < 4; s++) S = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S, kv[s], block_load<int32_t, 64>(qp + (t * 4 + s) * 64));
          simd<float, 128> Sf = convert<float>(S);
          Sf = Sf * sqr[t].template replicate_vs_w_hs<8, 1, 16, 0>(0) * skv.template replicate<8>() + bkv.template replicate<8>();
          simd<float, 64> f1 = max(simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0)), simd<float, 64>(Sf.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8)));
          simd<float, 32> f2 = max(simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0)), simd<float, 32>(f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4)));
          simd<float, 16> f3 = max(simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0)), simd<float, 16>(f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2)));
          simd<float, 8> rm = max(simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0)), simd<float, 8>(f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1)));
          simd<float, 8> mo = ldf<8>(o + 4096); simd<float, 8> mn = max(mo, rm); alpha[g] = exp2(mo - mn); stf<8>(o + 4096, mn);
          simd<float, 128> p0 = exp2(Sf - mn.template replicate_vs_w_hs<8, 1, 16, 0>(0));
          st128(o + 4128, ld128(o + 4128) * alpha[g].template replicate_vs_w_hs<8, 1, 16, 0>(0) + p0);
          simd<bf16, 128> b0 = convert<bf16>(p0); pa[g] = b0.template bit_cast_view<int32_t>();
        }
#pragma unroll
        for (int dn = 0; dn < 8; dn++) {
#pragma unroll
          for (int g = 0; g < G; g++) { const uint32_t o = soffs(id[0], lid, qg * G + g) + dn * 512;
            simd<float, 128> Oa = ld128(o) * alpha[g].template replicate_vs_w_hs<8, 1, 16, 0>(0);
            st128(o, xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oa, kv[4 + dn], pa[g])); }
        }
      }
    }
    for (int t = 0; t < T; t++) { const uint32_t o = soffs(id[0], lid, t);
      simd<float, 128> ls = ld128(o + 4128);
      simd<float, 64> f1 = ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 0) + ls.template bit_cast_view<float, 8, 16>().template select<8, 1, 8, 1>(0, 8);
      simd<float, 32> f2 = f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 0) + f1.template bit_cast_view<float, 8, 8>().template select<8, 1, 4, 1>(0, 4);
      simd<float, 16> f3 = f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 0) + f2.template bit_cast_view<float, 8, 4>().template select<8, 1, 2, 1>(0, 2);
      simd<float, 8> rl = f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 0) + f3.template bit_cast_view<float, 8, 2>().template select<8, 1, 1, 1>(0, 1);
      simd<float, 128> ib = (1.0f / rl).template replicate_vs_w_hs<8, 1, 16, 0>(0);
      const size_t row0 = size_t(qs * T + t) * 8;
      for (int dn = 0; dn < 8; dn++) { simd<float, 128> oo = ld128(o + dn * 512) * ib;
#pragma unroll
        for (int r = 0; r < 8; r++) block_store<bf16, 16>(Ob + (row0 + r) * size_t(ldo) + h * D + dn * 16, convert<bf16>(simd<float, 16>(oo.template select<16, 1>(r * 16)))); }
    }
  }
};
template <int G, int NB> static void run_fai(queue &q, const int32_t *Q8p, const int32_t *K8p, const int32_t *Vp, const float *sq, const float *sk, const float *bk, bf16 *Ob, int H, int Lp) {
  size_t threads = size_t(H) * (Lp / (8 * G)); if (threads % LWG) { fprintf(stderr, "xfa: thread count %zu not a multiple of LWG=%d (use H multiple of 8)\n", threads, LWG); return; }
  #if defined(FAI8M)
  { if ((Lp / 16) % FAI8M) { fprintf(stderr, "xfa: FAI8 needs Lp/16 %% M == 0 (Lp=%d H=%d M=%d)\n", Lp, H, int(FAI8M)); return; }
    q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAI8<G, NB, FAI8M>{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D}); }
#elif defined(SB64)
  { if (Lp % 64) { fprintf(stderr, "xfa: SB64 needs Lp %% 64 == 0\n"); return; }
    q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAI6<G, NB>{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D}); }
#elif defined(DSPLIT)
  { constexpr int GQ = DSPLIT; if (Lp % (8 * GQ)) { fprintf(stderr, "xfa: DSPLIT needs Lp %% %d == 0\n", 8 * GQ); return; }
    size_t thr = size_t(H) * (Lp / (8 * GQ)) * 2; if (thr % LWG) { fprintf(stderr, "xfa: dsplit thread count\n"); return; }
    q.parallel_for(nd_range<1>(range<1>(thr), range<1>(LWG)), FAI7<GQ>{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D}); }
#elif defined(RECOMP)
  { size_t th4 = size_t(H) * (Lp / 8); if (th4 % LWG) return;
    q.parallel_for(nd_range<1>(range<1>(th4), range<1>(LWG)), FAI5{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D}); }
#elif defined(SPLIT)
  { size_t th4 = size_t(H) * (Lp / 8); if (th4 % LWG) { fprintf(stderr, "xfa: split thread count %zu not a multiple of LWG\n", th4); return; }
    q.parallel_for(nd_range<1>(range<1>(th4), range<1>(LWG)), FAI4{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D}); }
#elif defined(SWP)
  q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAI3<G, NB>{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D});
#elif defined(L2D)
  q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAL<G, NB>{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D});
#else
  q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAI2<G, NB>{Q8p, K8p, Vp, sq, sk, bk, Ob, Lp, H * D});
#endif
}

extern "C" {
void xfa_seg_begin(void *qptr, void *amax, int H) { reinterpret_cast<queue *>(qptr)->memset(amax, 0, size_t(H) * D * 4); }
void xfa_seg_qk(void *qptr, const void *qs, const void *ks, long srow_q, long srow_k, int H, int nq, int nk, int drq, int drk, int Lq, int Lk, void *Q8p, void *K8p, void *sq, void *sk, float c) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  if (qs && nq) seg_q(q, (const bf16 *)qs, srow_q, H, nq, drq, Lq, (int32_t *)Q8p, (float *)sq, c);
  if (ks && nk) seg_k(q, (const bf16 *)ks, srow_k, H, nk, drk, Lk, (int32_t *)K8p, (float *)sk);
}
void xfa_seg_vamax(void *qptr, const void *vs, long srow, int H, int nrows, void *amax) { seg_vamax(*reinterpret_cast<queue *>(qptr), (const bf16 *)vs, srow, H, nrows, (float *)amax); }
void xfa_seg_v(void *qptr, const void *vs, long srow, int H, int nrows, int dr, int Lk, const void *amax, void *sv, void *V8p) { seg_v(*reinterpret_cast<queue *>(qptr), (const bf16 *)vs, srow, H, nrows, dr, Lk, (const float *)amax, (float *)sv, (int32_t *)V8p); }
// sparse: Q rows [Lq] / K,V rows [Lk] already gathered into their virtual order; lists give kb32 block ids per 64-query tile
void xfa_sparse_pack(void *qptr, const void *q_, const void *k_, const void *v_, long srow_q, long srow_k, int H, int Lqv, int Lq, int Lkv, int Lk,
                     void *Q8p, void *K8p, void *V8p, void *sq, void *sk, void *sv, void *bk, void *amax, float c) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  q.memset(amax, 0, size_t(H) * D * 4);
  pack_q(q, (const bf16 *)q_, srow_q, H, Lqv, Lq, (int32_t *)Q8p, (float *)sq, c);
  pack_k(q, (const bf16 *)k_, srow_k, H, Lkv, Lk, (int32_t *)K8p, (float *)sk, (float *)bk);
  vamax(q, (const bf16 *)v_, srow_k, H, Lkv, (float *)amax);
  pack_v8(q, (const bf16 *)v_, srow_k, H, Lkv, Lk, (const float *)amax, (float *)sv, (int32_t *)V8p);
}
void xfa_sparse_attn(void *qptr, const void *Q8p, const void *K8p, const void *V8p, const void *sq, const void *sk, const void *sv, const void *bias, void *Ob,
                     const void *lst, const void *off, const void *nbq, const void *orow, int H, int Lq, int Lk, int G, int NB) {
  queue &q = *reinterpret_cast<queue *>(qptr);
#define RS(GG, NN) if (G == GG && NB == NN) { run_fas<GG, NN>(q, (const int32_t *)Q8p, (const int32_t *)K8p, (const int32_t *)V8p, (const float *)sq, (const float *)sk, (const float *)sv, (const float *)bias, (bf16 *)Ob, (const int *)lst, (const int *)off, (const int *)nbq, (const int *)orow, H, Lq, Lk); return; }
  RS(2, 4) RS(2, 2) RS(1, 4)
  fprintf(stderr, "xfa_sparse_attn: unsupported G/NB\n");
}
void xfa_pack8(void *qptr, const void *q_, const void *k_, const void *v_, long srow, int H, int Lv, int Lp,
               void *Q8p, void *K8p, void *V8p, void *sq, void *sk, void *sv, void *bk, void *amax, float softmax_scale_log2e) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  q.memset(amax, 0, size_t(H) * D * 4);
  pack_q(q, (const bf16 *)q_, srow, H, Lv, Lp, (int32_t *)Q8p, (float *)sq, softmax_scale_log2e);
  pack_k(q, (const bf16 *)k_, srow, H, Lv, Lp, (int32_t *)K8p, (float *)sk, (float *)bk);
  vamax(q, (const bf16 *)v_, srow, H, Lv, (float *)amax);
  pack_v8(q, (const bf16 *)v_, srow, H, Lv, Lp, (const float *)amax, (float *)sv, (int32_t *)V8p);
}
void xfa_attn8(void *qptr, const void *Q8p, const void *K8p, const void *V8p, const void *sq, const void *sk, const void *sv, const void *bk, void *Ob, int H, int Lp, int G, int NB) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  auto a = (const int32_t *)Q8p; auto b = (const int32_t *)K8p; auto c = (const int32_t *)V8p;
#define R8(GG, NN) if (G == GG && NB == NN) { run_faj<GG, NN>(q, a, b, c, (const float *)sq, (const float *)sk, (const float *)sv, (const float *)bk, (bf16 *)Ob, H, Lp); return; }
  R8(2, 4) R8(2, 2) R8(1, 4) R8(1, 2) R8(2, 8)
  fprintf(stderr, "xfa_attn8: unsupported G/NB\n");
}
// all pointers are USM device pointers; qptr is the address of a sycl::queue (torch XPU current stream)
void xfa_pack(void *qptr, const void *q_, const void *k_, const void *v_, long srow, int H, int Lv, int Lp,
              void *Q8p, void *K8p, void *Vp, void *sq, void *sk, void *bk, float softmax_scale_log2e) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  pack_q(q, (const bf16 *)q_, srow, H, Lv, Lp, (int32_t *)Q8p, (float *)sq, softmax_scale_log2e);
  pack_k(q, (const bf16 *)k_, srow, H, Lv, Lp, (int32_t *)K8p, (float *)sk, (float *)bk);
  pack_v(q, (const bf16 *)v_, srow, H, Lv, Lp, (int32_t *)Vp);
}
void xfa_attn(void *qptr, const void *Q8p, const void *K8p, const void *Vp, const void *sq, const void *sk, const void *bk, void *Ob, int H, int Lp, int G, int NB) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  auto a = (const int32_t *)Q8p; auto b = (const int32_t *)K8p; auto c = (const int32_t *)Vp;
#define R(GG, NN) if (G == GG && NB == NN) { run_fai<GG, NN>(q, a, b, c, (const float *)sq, (const float *)sk, (const float *)bk, (bf16 *)Ob, H, Lp); return; }
  R(2, 4) R(2, 2) R(1, 4) R(1, 2) R(2, 3) R(1, 3) R(3, 2) R(3, 3) R(3, 4) R(3, 6) R(2, 6)
  fprintf(stderr, "xfa_attn: unsupported G/NB\n");
}

void xfa_gk1(void *qptr, const void *Q8p, const void *K8p, const void *sq, const void *sk, const void *bk, void *Sb, void *Mb, int H, int Lp, int RT, int KS, int NB) {
  queue &q = *reinterpret_cast<queue *>(qptr); auto a = (const int32_t *)Q8p; auto b = (const int32_t *)K8p;
  if ((Lp / 16) % KS) { fprintf(stderr, "xfa_gk1: nkb %% KS != 0 (Lp=%d KS=%d)\n", Lp, KS); return; }
#define K1(RR, NN) if (RT == RR && NB == NN) { size_t th = size_t(H) * (Lp / (8 * RR)) * KS; if (th % LWG) { fprintf(stderr, "xfa_gk1: threads %% LWG\n"); return; } \
    q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), GK1<RR, NN>{a, b, (const float *)sq, (const float *)sk, (const float *)bk, (half *)Sb, (float *)Mb, Lp, KS}); return; }
  K1(2, 2) K1(2, 4) K1(4, 2) K1(4, 4) K1(1, 2) K1(1, 4)
  fprintf(stderr, "xfa_gk1: unsupported RT/NB\n");
}
void xfa_gk2(void *qptr, const void *Sb, const void *Mb, const void *Vp, void *Ob, int H, int Lp, int G, int NB, int ldo) {
  queue &q = *reinterpret_cast<queue *>(qptr); auto c = (const int32_t *)Vp;
#define K2(GG, NN) if (G == GG && NB == NN) { size_t th = size_t(H) * (Lp / (8 * GG)); if (th % LWG) { fprintf(stderr, "xfa_gk2: threads %% LWG\n"); return; } \
    q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), GK2<GG, NN>{(const half *)Sb, (const float *)Mb, c, (bf16 *)Ob, Lp, ldo}); return; }
  K2(2, 2) K2(2, 4) K2(2, 8) K2(3, 2) K2(3, 4) K2(3, 8) K2(1, 4)
  fprintf(stderr, "xfa_gk2: unsupported G/NB\n");
}

void xfa_kvc(void *qptr, const void *Q8p, const void *K8p, const void *Vp, const void *sq, const void *sk, const void *bk, void *Ob, void *scr, int H, int Lp, int G, int NQ, int gs) {
  queue &q = *reinterpret_cast<queue *>(qptr); auto a = (const int32_t *)Q8p; auto b = (const int32_t *)K8p; auto c = (const int32_t *)Vp;
#define KV(GG, NN, GSV) if (G == GG && NQ == NN && gs == GSV) { if (Lp % (8 * GG * NN)) { fprintf(stderr, "xfa_kvc: Lp %% %d\n", 8 * GG * NN); return; } size_t th = size_t(H) * (Lp / (8 * GG * NN)); if (th % LWG) { fprintf(stderr, "xfa_kvc: threads\n"); return; } \
    q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), KVC<GG, NN, bool(GSV)>{a, b, c, (const float *)sq, (const float *)sk, (const float *)bk, (bf16 *)Ob, Lp, H * D, (float *)scr}); return; }
  KV(1, 2, 0) KV(1, 3, 0) KV(2, 1, 0) KV(1, 2, 1) KV(1, 3, 1) KV(2, 1, 1) KV(1, 1, 0)
  fprintf(stderr, "xfa_kvc: unsupported G/NQ/gs\n");
}

void xfa_fsk(void *qptr, const void *Q8p, const void *K8p, const void *Vp, const void *sq, const void *sk, const void *bk, void *Ob, void *Part, int H, int Lp, int G, int NB, int KS) {
  queue &q = *reinterpret_cast<queue *>(qptr); auto a = (const int32_t *)Q8p; auto b = (const int32_t *)K8p; auto c = (const int32_t *)Vp;
  if ((Lp / 16) % KS || KS > 16) { fprintf(stderr, "xfa_fsk: nkb %% KS != 0 or KS>16 (Lp=%d KS=%d)\n", Lp, KS); return; }
#define SK(GG, NN) if (G == GG && NB == NN) { size_t th = size_t(H) * (Lp / (8 * GG)) * KS; if (th % LWG) { fprintf(stderr, "xfa_fsk: threads\n"); return; } \
    q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), FSK<GG, NN>{a, b, c, (const float *)sq, (const float *)sk, (const float *)bk, (bf16 *)Ob, Lp, H * D, KS, (float *)Part}); \
    size_t tm = size_t(H) * (Lp / 8); q.parallel_for(nd_range<1>(range<1>(tm), range<1>(LWG)), MRG{(const float *)Part, (bf16 *)Ob, Lp, H * D, KS}); return; }
  SK(2, 4) SK(2, 3) SK(2, 2) SK(3, 3) SK(3, 2) SK(1, 4)
  fprintf(stderr, "xfa_fsk: unsupported G/NB\n");
}
void xfa_packv(void *qptr, const void *q_, const void *k_, const void *v_, long srow, int H, int Lv, int Lp,
               void *Q8p, void *K8p, void *V8p, void *sq, void *sk, void *svs, void *bk, float c) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  pack_q(q, (const bf16 *)q_, srow, H, Lv, Lp, (int32_t *)Q8p, (float *)sq, c);
  pack_k(q, (const bf16 *)k_, srow, H, Lv, Lp, (int32_t *)K8p, (float *)sk, (float *)bk);
  pack_v8t(q, (const bf16 *)v_, srow, H, Lv, Lp, (float *)svs);
  pack_v8t2(q, (const bf16 *)v_, srow, H, Lv, Lp, (int32_t *)V8p, (const float *)svs);
}
void xfa_attnv(void *qptr, const void *Q8p, const void *K8p, const void *V8p, const void *sq, const void *sk, const void *svs, const void *bk, void *Ob, int H, int Lp, int G, int NB) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  size_t threads = size_t(H) * (Lp / (8 * G)); if (threads % LWG) { fprintf(stderr, "xfa_attnv: bad thread count\n"); return; }
#define RV(GG, NN) if (G == GG && NB == NN) { q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAV<GG, NN>{(const int32_t *)Q8p, (const int32_t *)K8p, (const int32_t *)V8p, (const float *)sq, (const float *)sk, (const float *)svs, (const float *)bk, (bf16 *)Ob, Lp, H * D}); return; }
  RV(2, 4) RV(2, 2) RV(1, 4) RV(2, 8)
  fprintf(stderr, "xfa_attnv: unsupported G/NB\n");
}
void xfa_packv2(void *qptr, const void *q_, const void *k_, const void *v_, long srow, int H, int Lv, int Lp,
               void *Q8p, void *K8p, void *V8p, void *sq, void *sk, void *svs, void *bk, float c) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  pack_q(q, (const bf16 *)q_, srow, H, Lv, Lp, (int32_t *)Q8p, (float *)sq, c);
  pack_k(q, (const bf16 *)k_, srow, H, Lv, Lp, (int32_t *)K8p, (float *)sk, (float *)bk);
  pack_v8t(q, (const bf16 *)v_, srow, H, Lv, Lp, (float *)svs);
  pack_v8b(q, (const bf16 *)v_, srow, H, Lv, Lp, (int32_t *)V8p, (const float *)svs);
}
void xfa_packv3(void *qptr, const void *q_, const void *k_, const void *v_, long srow, int H, int Lv, int Lp,
               void *Q8p, void *K8p, void *V8p, void *sq, void *sk, void *svc, void *bk, void *amax, float c) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  q.memset(amax, 0, size_t(H) * D * 4);
  pack_q(q, (const bf16 *)q_, srow, H, Lv, Lp, (int32_t *)Q8p, (float *)sq, c);
  pack_k(q, (const bf16 *)k_, srow, H, Lv, Lp, (int32_t *)K8p, (float *)sk, (float *)bk);
  vamax(q, (const bf16 *)v_, srow, H, Lv, (float *)amax);
  pack_v8c(q, (const bf16 *)v_, srow, H, Lv, Lp, (int32_t *)V8p, (const float *)amax, (float *)svc);
}
void xfa_attnv2(void *qptr, const void *Q8p, const void *K8p, const void *V8p, const void *sq, const void *sk, const void *svs, const void *bk, void *Ob, int H, int Lp, int G, int NB) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  size_t threads = size_t(H) * (Lp / (8 * G)); if (threads % LWG) { fprintf(stderr, "xfa_attnv2: bad thread count\n"); return; }
#define RV2(GG, NN) if (G == GG && NB == NN) { q.parallel_for(nd_range<1>(range<1>(threads), range<1>(LWG)), FAV2<GG, NN>{(const int32_t *)Q8p, (const int32_t *)K8p, (const int32_t *)V8p, (const float *)sq, (const float *)sk, (const float *)svs, (const float *)bk, (bf16 *)Ob, Lp, H * D}); return; }
  RV2(2, 4) RV2(2, 2) RV2(1, 4) RV2(2, 8) RV2(2, 3)
  fprintf(stderr, "xfa_attnv2: unsupported G/NB\n");
}
}
