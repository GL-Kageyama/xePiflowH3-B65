// FAT: TRANSPOSED-score flash attention (QK int8, PV bf16), D=128, prototype. Each thread owns 16 QUERIES (= old G=2) of one head.
//   S^T = K Q^T : DPAS A = K tile (8 keys x 32 dims int8), B = Q^T slice (32 dims x 16 queries). C: 8 rows (keys) x 16 lanes (queries); 16 keys = 2 C tiles.
//   => max / sum over keys are VERTICAL (register-to-register) ops; m, l, alpha are per-lane (per-query) vectors; no lane->row broadcasts.
//   P^T (bf16, key pairs in a dword) is the DPAS B operand of  O^T += V^T P^T : A = V^T tile (8 dims x 16 keys bf16), C = 8 dims x 16 queries.
// Layouts (dwords):
//   QBp [h][qb=Lp/16][s=4][dw=8][n=16]        B operand of S^T (pack_k-like): dword = 4 dims (32s+4dw..+3) of query 16qb+n
//   KAp [h][kb=Lp/16][s*2+t (8)][r=8][dw=8]   A operand: key 16kb+8t+r, dims 32s+4dw..+3
//   VTp [h][kb][j=16][r=8][dw=8]              A operand of PV: dim 8j+r, dword = (V[key 16kb+2dw][d], V[key 16kb+2dw+1][d])
//   sq [h][Lp] (query scale * softmax_scale*log2e), sk [h][Lp] (key scale), bk [Lp] (0 / -1e30 for padded keys): S = ((acc*sq)*sk)+bk  (same fp32 op order as FAI2)
#include <sycl/ext/intel/esimd.hpp>
#include <sycl/sycl.hpp>
#include <cstdio>
#include <cmath>
using namespace sycl;
using namespace sycl::ext::intel::esimd;
namespace xmx = sycl::ext::intel::esimd::xmx;
using PT = xmx::dpas_argument_type;
using bf16 = sycl::ext::oneapi::bfloat16;
constexpr int D = 128;
#ifndef QGS
#define QGS 8   // query blocks (16 queries each) sharing one KV-block list
#endif
#ifndef LWG
#define LWG 8
#endif
template <int NB>
struct FAT {
  const int32_t *QBp, *KAp, *VTp; const float *sq, *sk, *bk; bf16 *Ob; int L; int ldo;
#ifdef SPARSE
  const int32_t *LST, *CNT; int maxl;   // per (head, group of QGS query blocks): compact list of kept 16-key blocks + count
#endif
  static_assert(24 % NB == 0, "ring depth must divide the 24 tiles per block");
  inline simd<int32_t, 64> ld(const int32_t *kp, const int32_t *vp, int kb, int i) const {   // i in [0,24): 8 K tiles (s*2+t) then 16 V^T tiles
#ifdef ADDR3   // 32-bit element offsets (per-head offsets < 2^31): kb*512 / kb*1024 plus a compile-time constant, one 64-bit add with the base
    return i < 8 ? block_load<int32_t, 64>(kp + (kb * 512 + i * 64)) : block_load<int32_t, 64>(vp + (kb * 1024 + (i - 8) * 64));
#else
    return i < 8 ? block_load<int32_t, 64>(kp + size_t(kb * 8 + i) * 64) : block_load<int32_t, 64>(vp + size_t(kb * 16 + (i - 8)) * 64);
#endif
  }
  void operator()(nd_item<1> nit) const SYCL_ESIMD_KERNEL { const id<1> id(nit.get_global_id(0));
#ifdef SLMST
    slm_init<LWG * 4096>();
#endif
#ifdef SLMINIT   // occupancy probe: allocate SLM of SLMINIT bytes per work-group, never used (normal global epilogue)
    slm_init<SLMINIT>();
#endif
    const int NQT = L / 16; const int h = int(id[0]) / NQT; const int qb = int(id[0]) % NQT;
    const int32_t *qp = QBp + (size_t(h) * NQT + qb) * 4 * 128;
    const int32_t *kp = KAp + size_t(h) * (L / 16) * 8 * 64;
    const int32_t *vp = VTp + size_t(h) * (L / 16) * 16 * 64;
    const float *skp = sk + size_t(h) * L;
    simd<int32_t, 128> qB[4];
#pragma unroll
    for (int s = 0; s < 4; s++) qB[s] = block_load<int32_t, 128>(qp + s * 128);
    const simd<float, 16> sqv = block_load<float, 16>(sq + size_t(h) * L + size_t(qb) * 16);
    simd<float, 16> m = -INFINITY, l = 0.f;
    simd<float, 128> Oacc[16];
#pragma unroll
    for (int j = 0; j < 16; j++) Oacc[j] = 0.f;
#ifdef PIPE   // software-pipelined: QK(block kb+1) is issued before softmax(kb) so the softmax chain overlaps the in-flight DPAS; S double-buffered by 2x unrolling (nkb even)
    const int nkb = L / 16;
    simd<int32_t, 64> ring[NB];
    simd<int32_t, 128> Sa[2], Sb[2]; Sa[0] = 0; Sa[1] = 0;
#pragma unroll
    for (int i = 0; i < 8; i++) Sa[i & 1] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(Sa[i & 1], qB[i >> 1], block_load<int32_t, 64>(kp + size_t(i) * 64));
    auto tl = [&](int it, int idx) SYCL_ESIMD_FUNCTION -> simd<int32_t, 64> { return idx < 8 ? block_load<int32_t, 64>(kp + size_t((it + 1 < nkb ? it + 1 : nkb - 1) * 8 + idx) * 64) : block_load<int32_t, 64>(vp + size_t((it < nkb ? it : nkb - 1) * 16 + (idx - 8)) * 64); };
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = tl(0, i);
    auto step = [&](int kb, simd<int32_t, 128> (&Sc)[2], simd<int32_t, 128> (&Sn)[2]) SYCL_ESIMD_FUNCTION {
      Sn[0] = 0; Sn[1] = 0; simd<int32_t, 128> pB;
      const simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); const simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 24; i++) {
        { const int j = i + NB - 1; ring[j % NB] = tl(j >= 24 ? kb + 1 : kb, j % 24); }
        if (i < 8) { Sn[i & 1] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(Sn[i & 1], qB[i >> 1], ring[i % NB]); }
        else {
          if (i == 8) {
            simd<float, 128> A[2];
#pragma unroll
            for (int t = 0; t < 2; t++) {
              simd<float, 128> Sf = convert<float>(Sc[t]);
#pragma unroll
              for (int r = 0; r < 8; r++) { const float sk_r = skv[t * 8 + r], bk_r = bkv[t * 8 + r]; A[t].template select<16, 1>(r * 16) = (Sf.template select<16, 1>(r * 16) * sqv) * sk_r + bk_r; }
            }
            simd<float, 128> mx = max(A[0], A[1]);
            simd<float, 64> a64 = max(simd<float, 64>(mx.template select<64, 1>(0)), simd<float, 64>(mx.template select<64, 1>(64)));
            simd<float, 32> a32 = max(simd<float, 32>(a64.template select<32, 1>(0)), simd<float, 32>(a64.template select<32, 1>(32)));
            simd<float, 16> rm = max(simd<float, 16>(a32.template select<16, 1>(0)), simd<float, 16>(a32.template select<16, 1>(16)));
            const simd<float, 16> mn = max(m, rm); const simd<float, 16> alpha = exp2(m - mn); m = mn;
            const simd<float, 128> mnb = mn.template replicate<8>();
            simd<float, 128> p0 = exp2(A[0] - mnb), p1 = exp2(A[1] - mnb);
            simd<float, 128> u = p0 + p1;
            simd<float, 64> u64 = simd<float, 64>(u.template select<64, 1>(0)) + simd<float, 64>(u.template select<64, 1>(64));
            simd<float, 32> u32 = simd<float, 32>(u64.template select<32, 1>(0)) + simd<float, 32>(u64.template select<32, 1>(32));
            simd<float, 16> u16 = simd<float, 16>(u32.template select<16, 1>(0)) + simd<float, 16>(u32.template select<16, 1>(16));
            l = l * alpha + u16;
            const simd<float, 128> ab = alpha.template replicate<8>();
#pragma unroll
            for (int j = 0; j < 16; j++) Oacc[j] *= ab;
            simd<bf16, 256> pbf;
#pragma unroll
            for (int dw = 0; dw < 8; dw++) {
              const int rr = 2 * (dw & 3);
              simd<float, 128> &pt = (dw < 4) ? p0 : p1;
              pbf.template select<16, 2>(dw * 32) = convert<bf16>(simd<float, 16>(pt.template select<16, 1>(rr * 16)));
              pbf.template select<16, 2>(dw * 32 + 1) = convert<bf16>(simd<float, 16>(pt.template select<16, 1>((rr + 1) * 16)));
            }
            pB = pbf.template bit_cast_view<int32_t>();
          }
          const int jd = i - 8;
          Oacc[jd] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[jd], pB, ring[i % NB]);
        }
      }
    };
    for (int kb = 0; kb < nkb; kb += 2) { step(kb, Sa, Sb); step(kb + 1, Sb, Sa); }
#elif defined(SPARSE)
    const int nkb = L / 16; const int NQG = (nkb + QGS - 1) / QGS; const int32_t *lst = LST + (size_t(h) * NQG + qb / QGS) * maxl; const int cnt = CNT[h * NQG + qb / QGS];
    int kcur = lst[0], knext = lst[cnt > 1 ? 1 : 0], knn = lst[cnt > 2 ? 2 : cnt - 1];
    simd<int32_t, 64> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, kcur, i);
    for (int jb = 0; jb < cnt; jb++) {
      const int kb = kcur; const int kn_ = knext;
#ifdef ADDR2   // A: tile addresses = per-block base pointer (current block, clamped next block) + compile-time offsets; no per-load 64-bit index arithmetic
      const int32_t *kc = kp + size_t(kb) * 512, *vc = vp + size_t(kb) * 1024; const int32_t *kn = (kb + 1 < nkb) ? kc + 512 : kc, *vn = (kb + 1 < nkb) ? vc + 1024 : vc;
#endif
      simd<int32_t, 128> S[2]; S[0] = 0; S[1] = 0; simd<int32_t, 128> pB;
      const simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); const simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 24; i++) {
#ifdef ADDR2
        { const int j = i + NB - 1; const int32_t *kb_ = (j >= 24) ? kn : kc, *vb_ = (j >= 24) ? vn : vc; const int jj = j % 24; ring[j % NB] = jj < 8 ? block_load<int32_t, 64>(kb_ + jj * 64) : block_load<int32_t, 64>(vb_ + (jj - 8) * 64); }
#else
        { const int j = i + NB - 1; const int kbj = (j >= 24) ? kn_ : kb; ring[j % NB] = ld(kp, vp, kbj, j % 24); }
#endif
        if (i < 8) {
          const int t = i & 1, s = i >> 1;
          S[t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[t], qB[s], ring[i % NB]);
        } else {
          if (i == 8) {
            simd<float, 128> A[2];
#pragma unroll
            for (int t = 0; t < 2; t++) {
              simd<float, 128> Sf = convert<float>(S[t]);
#pragma unroll
              for (int r = 0; r < 8; r++) { const float sk_r = skv[t * 8 + r], bk_r = bkv[t * 8 + r]; A[t].template select<16, 1>(r * 16) = (Sf.template select<16, 1>(r * 16) * sqv) * sk_r + bk_r; }
            }
            simd<float, 128> mx = max(A[0], A[1]);
            simd<float, 64> a64 = max(simd<float, 64>(mx.template select<64, 1>(0)), simd<float, 64>(mx.template select<64, 1>(64)));
            simd<float, 32> a32 = max(simd<float, 32>(a64.template select<32, 1>(0)), simd<float, 32>(a64.template select<32, 1>(32)));
            simd<float, 16> rm = max(simd<float, 16>(a32.template select<16, 1>(0)), simd<float, 16>(a32.template select<16, 1>(16)));
            const simd<float, 16> mn = max(m, rm); const simd<float, 16> alpha = exp2(m - mn); m = mn;
            const simd<float, 128> mnb = mn.template replicate<8>();
            simd<float, 128> p0 = exp2(A[0] - mnb), p1 = exp2(A[1] - mnb);
            simd<float, 128> u = p0 + p1;
            simd<float, 64> u64 = simd<float, 64>(u.template select<64, 1>(0)) + simd<float, 64>(u.template select<64, 1>(64));
            simd<float, 32> u32 = simd<float, 32>(u64.template select<32, 1>(0)) + simd<float, 32>(u64.template select<32, 1>(32));
            simd<float, 16> u16 = simd<float, 16>(u32.template select<16, 1>(0)) + simd<float, 16>(u32.template select<16, 1>(16));
            l = l * alpha + u16;
            const simd<float, 128> ab = alpha.template replicate<8>();
#pragma unroll
            for (int j = 0; j < 16; j++) Oacc[j] *= ab;
            simd<bf16, 256> pbf;
#pragma unroll
            for (int dw = 0; dw < 8; dw++) {
              const int rr = 2 * (dw & 3);
              simd<float, 128> &pt = (dw < 4) ? p0 : p1;
              pbf.template select<16, 2>(dw * 32) = convert<bf16>(simd<float, 16>(pt.template select<16, 1>(rr * 16)));
              pbf.template select<16, 2>(dw * 32 + 1) = convert<bf16>(simd<float, 16>(pt.template select<16, 1>((rr + 1) * 16)));
            }
            pB = pbf.template bit_cast_view<int32_t>();
          }
          const int jd = i - 8;
          Oacc[jd] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[jd], pB, ring[i % NB]);
        }
      }
      kcur = knext; knext = knn; knn = lst[(jb + 3 < cnt) ? jb + 3 : cnt - 1];
    }
#else
    const int nkb = L / 16;
    simd<int32_t, 64> ring[NB];
#pragma unroll
    for (int i = 0; i < NB - 1; i++) ring[i] = ld(kp, vp, 0, i);
    for (int kb = 0; kb < nkb; kb++) {
#ifdef ADDR2   // A: tile addresses = per-block base pointer (current block, clamped next block) + compile-time offsets; no per-load 64-bit index arithmetic
      const int32_t *kc = kp + size_t(kb) * 512, *vc = vp + size_t(kb) * 1024; const int32_t *kn = (kb + 1 < nkb) ? kc + 512 : kc, *vn = (kb + 1 < nkb) ? vc + 1024 : vc;
#endif
      simd<int32_t, 128> S[2]; S[0] = 0; S[1] = 0; simd<int32_t, 128> pB;
      const simd<float, 16> skv = block_load<float, 16>(skp + kb * 16); const simd<float, 16> bkv = block_load<float, 16>(bk + kb * 16);
#pragma unroll
      for (int i = 0; i < 24; i++) {
#ifdef ADDR2
        { const int j = i + NB - 1; const int32_t *kb_ = (j >= 24) ? kn : kc, *vb_ = (j >= 24) ? vn : vc; const int jj = j % 24; ring[j % NB] = jj < 8 ? block_load<int32_t, 64>(kb_ + jj * 64) : block_load<int32_t, 64>(vb_ + (jj - 8) * 64); }
#else
        { const int j = i + NB - 1; const int kbj = (j >= 24) ? (kb + 1 < nkb ? kb + 1 : kb) : kb; ring[j % NB] = ld(kp, vp, kbj, j % 24); }
#endif
        if (i < 8) {
          const int t = i & 1, s = i >> 1;
          S[t] = xmx::dpas<8, 8, int32_t, int32_t, int32_t, int32_t, PT::s8, PT::s8>(S[t], qB[s], ring[i % NB]);
        } else {
          if (i == 8) {
            simd<float, 128> A[2];
#pragma unroll
            for (int t = 0; t < 2; t++) {
              simd<float, 128> Sf = convert<float>(S[t]);
#pragma unroll
              for (int r = 0; r < 8; r++) { const float sk_r = skv[t * 8 + r], bk_r = bkv[t * 8 + r]; A[t].template select<16, 1>(r * 16) = (Sf.template select<16, 1>(r * 16) * sqv) * sk_r + bk_r; }
            }
            simd<float, 128> mx = max(A[0], A[1]);
            simd<float, 64> a64 = max(simd<float, 64>(mx.template select<64, 1>(0)), simd<float, 64>(mx.template select<64, 1>(64)));
            simd<float, 32> a32 = max(simd<float, 32>(a64.template select<32, 1>(0)), simd<float, 32>(a64.template select<32, 1>(32)));
            simd<float, 16> rm = max(simd<float, 16>(a32.template select<16, 1>(0)), simd<float, 16>(a32.template select<16, 1>(16)));
            const simd<float, 16> mn = max(m, rm); const simd<float, 16> alpha = exp2(m - mn); m = mn;
            const simd<float, 128> mnb = mn.template replicate<8>();
            simd<float, 128> p0 = exp2(A[0] - mnb), p1 = exp2(A[1] - mnb);
            simd<float, 128> u = p0 + p1;
            simd<float, 64> u64 = simd<float, 64>(u.template select<64, 1>(0)) + simd<float, 64>(u.template select<64, 1>(64));
            simd<float, 32> u32 = simd<float, 32>(u64.template select<32, 1>(0)) + simd<float, 32>(u64.template select<32, 1>(32));
            simd<float, 16> u16 = simd<float, 16>(u32.template select<16, 1>(0)) + simd<float, 16>(u32.template select<16, 1>(16));
            l = l * alpha + u16;
            const simd<float, 128> ab = alpha.template replicate<8>();
#pragma unroll
            for (int j = 0; j < 16; j++) Oacc[j] *= ab;
            simd<bf16, 256> pbf;
#pragma unroll
            for (int dw = 0; dw < 8; dw++) {
              const int rr = 2 * (dw & 3);
              simd<float, 128> &pt = (dw < 4) ? p0 : p1;
              pbf.template select<16, 2>(dw * 32) = convert<bf16>(simd<float, 16>(pt.template select<16, 1>(rr * 16)));
              pbf.template select<16, 2>(dw * 32 + 1) = convert<bf16>(simd<float, 16>(pt.template select<16, 1>((rr + 1) * 16)));
            }
            pB = pbf.template bit_cast_view<int32_t>();
          }
          const int jd = i - 8;
          Oacc[jd] = xmx::dpas<8, 8, float, float, int32_t, int32_t, PT::bf16, PT::bf16>(Oacc[jd], pB, ring[i % NB]);
        }
      }
    }
#endif
    const simd<float, 16> ib = 1.0f / l; const simd<float, 128> ibb = ib.template replicate<8>();
    const size_t row0 = size_t(qb) * 16; const simd<uint32_t, 16> qoff = simd<uint32_t, 16>(0, 1) * 0u + simd<uint32_t, 16>(0u);
    simd<uint32_t, 16> offs = (simd<uint32_t, 16>(row0) + simd<uint32_t, 16>(0, 1)) * uint32_t(ldo) * 2u + uint32_t(h * D) * 2u;
#ifdef NOSTORE   // timing-only ablation: no output write-back except a reduction of Oacc into one scatter (wrong output)
    { simd<float, 128> acc = Oacc[0] * ibb;
#pragma unroll
      for (int j = 1; j < 16; j++) acc += Oacc[j] * ibb;
      simd<bf16, 32> pk; pk.template select<16, 2>(0) = convert<bf16>(simd<float, 16>(acc.template select<16, 1>(0))); pk.template select<16, 2>(1) = convert<bf16>(simd<float, 16>(acc.template select<16, 1>(16)));
      scatter<int32_t, 16>(reinterpret_cast<int32_t *>(Ob), offs, pk.template bit_cast_view<int32_t>()); }
    return;
#endif
#ifdef SLMST   // B: transpose O^T -> O through SLM (per-thread 16 queries x 256 B), then 16 contiguous 256 B global block stores
    { const uint32_t tbase = uint32_t(nit.get_local_id(0)) * 4096u; const simd<uint32_t, 16> n256 = simd<uint32_t, 16>(0, 1) * 256u + tbase;
#pragma unroll
      for (int j = 0; j < 16; j++) {
        simd<float, 128> o = Oacc[j] * ibb;
#pragma unroll
        for (int rp = 0; rp < 4; rp++) {
          simd<bf16, 32> pk; pk.template select<16, 2>(0) = convert<bf16>(simd<float, 16>(o.template select<16, 1>(2 * rp * 16))); pk.template select<16, 2>(1) = convert<bf16>(simd<float, 16>(o.template select<16, 1>((2 * rp + 1) * 16)));
          slm_scatter<int32_t, 16>(n256 + uint32_t((8 * j + 2 * rp) * 2), pk.template bit_cast_view<int32_t>());
        }
      }
      barrier();
#pragma unroll
      for (int n = 0; n < 16; n++) block_store<int32_t, 64>(reinterpret_cast<int32_t *>(Ob) + (row0 + n) * size_t(ldo) / 2 + size_t(h) * 64, slm_block_load<int32_t, 64>(tbase + uint32_t(n) * 256u));
    }
    return;
#endif
#pragma unroll
    for (int j = 0; j < 16; j++) {
      simd<float, 128> o = Oacc[j] * ibb;
#pragma unroll
      for (int rp = 0; rp < 4; rp++) {
        simd<bf16, 32> pk; pk.template select<16, 2>(0) = convert<bf16>(simd<float, 16>(o.template select<16, 1>(2 * rp * 16))); pk.template select<16, 2>(1) = convert<bf16>(simd<float, 16>(o.template select<16, 1>((2 * rp + 1) * 16)));
        scatter<int32_t, 16>(reinterpret_cast<int32_t *>(Ob), offs + uint32_t((8 * j + 2 * rp) * 2), pk.template bit_cast_view<int32_t>());
      }
    }
  }
};
// ---------------- packing (plain SYCL) ----------------
#ifdef PQK2   // thread per row (ESIMD): one 256 B row load, vector abs-max / quantise (rndne), 32 packed dwords
static inline simd<int32_t, 32> quant_row(const bf16 *p, bool valid, float &sc) {
  simd<float, 128> v; if (valid) v = convert<float>(block_load<bf16, 128>(p)); else v = 0.f;
  simd<float, 64> a64 = max(simd<float, 64>(abs(v).template select<64, 1>(0)), simd<float, 64>(abs(v).template select<64, 1>(64)));
  simd<float, 32> a32 = max(simd<float, 32>(a64.template select<32, 1>(0)), simd<float, 32>(a64.template select<32, 1>(32)));
  simd<float, 16> a16 = max(simd<float, 16>(a32.template select<16, 1>(0)), simd<float, 16>(a32.template select<16, 1>(16)));
  float mx = 0.f;
#pragma unroll
  for (int i = 0; i < 16; i++) { const float t_ = float(a16[i]); mx = mx > t_ ? mx : t_; }
  float s = mx / 127.f; if (s == 0.f) s = 1.f; const float inv = 1.f / s; sc = s;
  simd<int32_t, 128> qi = convert<int32_t>(simd<float, 128>(simd<float, 128>(v * inv + 12582912.f) - 12582912.f)); simd<int8_t, 128> q8 = convert<int8_t>(qi);
  return q8.template bit_cast_view<int32_t>();
}
static void pack_qb(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *QB, float *sq, float mul) {
  const size_t n = size_t(H) * Lp;
  q.parallel_for(nd_range<1>(range<1>((n + 7) / 8 * 8), range<1>(8)), [=](nd_item<1> it) SYCL_ESIMD_KERNEL { size_t gi = it.get_global_id(0); if (gi >= n) return;
    const int h = int(gi / Lp), row = int(gi % Lp); const int kb = row / 16, nn = row % 16; float s;
    simd<int32_t, 32> w = quant_row(x + size_t(row) * srow + h * D, row < Lv, s); sq[gi] = s * mul;
    simd<uint32_t, 32> off; for (int s4 = 0; s4 < 4; s4++) for (int dw = 0; dw < 8; dw++) off[s4 * 8 + dw] = uint32_t(s4 * 128 + dw * 16 + nn);
    scatter<int32_t, 32>(QB + (size_t(h) * (Lp / 16) + kb) * 512, off * 4u, w);
  });
}
static void pack_ka(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *KA, float *sk, float *bk) {
  const size_t n = size_t(H) * Lp;
  q.parallel_for(nd_range<1>(range<1>((n + 7) / 8 * 8), range<1>(8)), [=](nd_item<1> it) SYCL_ESIMD_KERNEL { size_t gi = it.get_global_id(0); if (gi >= n) return;
    const int h = int(gi / Lp), row = int(gi % Lp); const int kb = row / 16, t = (row / 8) & 1, r = row % 8; float s;
    simd<int32_t, 32> w = quant_row(x + size_t(row) * srow + h * D, row < Lv, s); sk[gi] = s; if (h == 0) bk[row] = row < Lv ? 0.f : -1e30f;
    int32_t *o = KA + (size_t(h) * (Lp / 16) + kb) * 512;
#pragma unroll
    for (int s4 = 0; s4 < 4; s4++) block_store<int32_t, 8>(o + (s4 * 2 + t) * 64 + r * 8, w.template select<8, 1>(s4 * 8));
  });
}
#else
static void pack_qb(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *QB, float *sq, float mul) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * Lp + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * Lp) return;
    int h = int(gi / Lp), row = int(gi % Lp); const int kb = row / 16, n = row % 16;
    float v[D]; float mx = 0.f;
    if (row < Lv) { const bf16 *p = x + size_t(row) * srow + h * D; for (int d = 0; d < D; d++) { v[d] = float(p[d]); mx = sycl::fmax(mx, sycl::fabs(v[d])); } } else for (int d = 0; d < D; d++) v[d] = 0.f;
    float s = mx / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s; sq[size_t(h) * Lp + row] = s * mul;
    for (int s4 = 0; s4 < 4; s4++) for (int dw = 0; dw < 8; dw++) { uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int8_t b = int8_t(sycl::rint(v[32 * s4 + 4 * dw + e] * inv)); w |= uint32_t(uint8_t(b)) << (8 * e); }
      QB[((size_t(h) * (Lp / 16) + kb) * 4 + s4) * 128 + dw * 16 + n] = int32_t(w); }
  });
}
static void pack_ka(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *KA, float *sk, float *bk) {
  q.parallel_for(nd_range<1>(range<1>((size_t(H) * Lp + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= size_t(H) * Lp) return;
    int h = int(gi / Lp), row = int(gi % Lp); const int kb = row / 16, t = (row / 8) & 1, r = row % 8;
    float v[D]; float mx = 0.f;
    if (row < Lv) { const bf16 *p = x + size_t(row) * srow + h * D; for (int d = 0; d < D; d++) { v[d] = float(p[d]); mx = sycl::fmax(mx, sycl::fabs(v[d])); } } else for (int d = 0; d < D; d++) v[d] = 0.f;
    float s = mx / 127.f; if (s == 0.f) s = 1.f; float inv = 1.f / s; sk[size_t(h) * Lp + row] = s; if (h == 0) bk[row] = row < Lv ? 0.f : -1e30f;
    for (int s4 = 0; s4 < 4; s4++) for (int dw = 0; dw < 8; dw++) { uint32_t w = 0;
      for (int e = 0; e < 4; e++) { int8_t b = int8_t(sycl::rint(v[32 * s4 + 4 * dw + e] * inv)); w |= uint32_t(uint8_t(b)) << (8 * e); }
      KA[((size_t(h) * (Lp / 16) + kb) * 8 + (s4 * 2 + t)) * 64 + r * 8 + dw] = int32_t(w); }
  });
}
#endif
#ifdef PVT2   // thread per (h, 16-key block): 16 contiguous 256 B row loads, register transpose, one contiguous 4 KB tile store
static void pack_vt(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *VT) {
  const size_t n = size_t(H) * (Lp / 16);
  q.parallel_for(nd_range<1>(range<1>((n + 7) / 8 * 8), range<1>(8)), [=](nd_item<1> it) SYCL_ESIMD_KERNEL { size_t gi = it.get_global_id(0); if (gi >= n) return;
    const int kb = int(gi % (Lp / 16)); const int h = int(gi / (Lp / 16));
    simd<bf16, 128> R[16];
#pragma unroll
    for (int r = 0; r < 16; r++) { const int key = kb * 16 + r; if (key < Lv) R[r] = block_load<bf16, 128>(x + size_t(key) * srow + h * D); else R[r] = bf16(0.f); }
    simd<int32_t, 1024> O;
#pragma unroll
    for (int dw = 0; dw < 8; dw++) {
      simd<bf16, 256> t; t.template select<128, 2>(0) = R[2 * dw]; t.template select<128, 2>(1) = R[2 * dw + 1];
      O.template select<128, 8>(dw) = t.template bit_cast_view<int32_t>();
    }
    int32_t *o = VT + gi * 1024;
#pragma unroll
    for (int c = 0; c < 8; c++) block_store<int32_t, 128>(o + c * 128, O.template select<128, 1>(c * 128));
  });
}
#else
static void pack_vt(queue &q, const bf16 *x, long srow, int H, int Lv, int Lp, int32_t *VT) {
  const size_t n = size_t(H) * (Lp / 16) * 16;
  q.parallel_for(nd_range<1>(range<1>((n + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { size_t gi = it.get_global_id(0); if (gi >= n) return;   // item = (h, kb, j)
    int j = int(gi % 16); size_t t = gi / 16; int kb = int(t % (Lp / 16)); int h = int(t / (Lp / 16));
    for (int r = 0; r < 8; r++) for (int dw = 0; dw < 8; dw++) { const int k0 = kb * 16 + 2 * dw, k1 = k0 + 1, d = j * 8 + r;
      bf16 a = k0 < Lv ? x[size_t(k0) * srow + h * D + d] : bf16(0.f), b = k1 < Lv ? x[size_t(k1) * srow + h * D + d] : bf16(0.f);
      VT[((size_t(h) * (Lp / 16) + kb) * 16 + j) * 64 + r * 8 + dw] = int32_t(uint32_t(sycl::bit_cast<uint16_t>(a)) | (uint32_t(sycl::bit_cast<uint16_t>(b)) << 16)); }
  });
}
#endif
#ifdef PIPE
#define PIPE_ON 1
#else
#define PIPE_ON 0
#endif
#ifdef SPARSE
static inline uint32_t hsh(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
#endif
extern "C" {
void xfat_pack(void *qptr, const void *q_, const void *k_, const void *v_, long srow, int H, int Lv, int Lp, void *QB, void *KA, void *VT, void *sq, void *sk, void *bk, float mul) {
  queue &q = *reinterpret_cast<queue *>(qptr);
  pack_qb(q, (const bf16 *)q_, srow, H, Lv, Lp, (int32_t *)QB, (float *)sq, mul); pack_ka(q, (const bf16 *)k_, srow, H, Lv, Lp, (int32_t *)KA, (float *)sk, (float *)bk); pack_vt(q, (const bf16 *)v_, srow, H, Lv, Lp, (int32_t *)VT);
}
#ifdef PACKPARTS   // bench only: the three pack kernels separately
void xfat_pack_qb(void *qptr, const void *q_, long srow, int H, int Lv, int Lp, void *QB, void *sq, float mul) { pack_qb(*reinterpret_cast<queue *>(qptr), (const bf16 *)q_, srow, H, Lv, Lp, (int32_t *)QB, (float *)sq, mul); }
void xfat_pack_ka(void *qptr, const void *k_, long srow, int H, int Lv, int Lp, void *KA, void *sk, void *bk) { pack_ka(*reinterpret_cast<queue *>(qptr), (const bf16 *)k_, srow, H, Lv, Lp, (int32_t *)KA, (float *)sk, (float *)bk); }
void xfat_pack_vt(void *qptr, const void *v_, long srow, int H, int Lv, int Lp, void *VT) { pack_vt(*reinterpret_cast<queue *>(qptr), (const bf16 *)v_, srow, H, Lv, Lp, (int32_t *)VT); }
#endif
void xfat_attn(void *qptr, const void *QB, const void *KA, const void *VT, const void *sq, const void *sk, const void *bk, void *Ob, int H, int Lp, int NB) {
  queue &q = *reinterpret_cast<queue *>(qptr); size_t th = size_t(H) * (Lp / 16); if (th % LWG || Lp % 16 || (PIPE_ON && Lp % 32)) { fprintf(stderr, "xfat: threads %% LWG or Lp %% 16\n"); return; }
#define RT(N) if (NB == N) { q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), FAT<N>{(const int32_t *)QB, (const int32_t *)KA, (const int32_t *)VT, (const float *)sq, (const float *)sk, (const float *)bk, (bf16 *)Ob, Lp, H * D}); return; }
  RT(24) RT(12) RT(8) RT(6) RT(4) RT(3) RT(2)
  fprintf(stderr, "xfat_attn: unsupported NB\n");
}
#ifdef SPARSE
// fixed pseudo-random mask generator (micro-benchmark only, NOT a quality-passing mask): per (head, query group) keep pct % of the 16-key blocks in runs of `run` blocks; last block always kept (cnt >= 1)
void xfat_mklist(void *qptr, void *LST, void *CNT, int H, int Lp, int pct, int run, int maxl) {
  queue &q = *reinterpret_cast<queue *>(qptr); const int nkb = Lp / 16, NQG = (nkb + QGS - 1) / QGS; int32_t *lst = (int32_t *)LST, *cnt = (int32_t *)CNT;
  const size_t nhg = size_t(H) * NQG; q.parallel_for(nd_range<1>(range<1>((nhg + 63) / 64 * 64), range<1>(64)), [=](nd_item<1> it) { const size_t g0 = it.get_global_id(0); if (g0 >= nhg) return; const int hg = int(g0); int c = 0; int32_t *l = lst + size_t(hg) * maxl;
    for (int kb = 0; kb < nkb; kb++) { const bool keep = (hsh(uint32_t(hg) * 7919u + uint32_t(kb / run)) % 100u) < uint32_t(pct) || kb == nkb - 1; if (keep) l[c++] = kb; }
    cnt[hg] = c; });
}
void xfat_attn_sp(void *qptr, const void *QB, const void *KA, const void *VT, const void *sq, const void *sk, const void *bk, void *Ob, int H, int Lp, int NB, const void *LST, const void *CNT, int maxl) {
  queue &q = *reinterpret_cast<queue *>(qptr); size_t th = size_t(H) * (Lp / 16); if (th % LWG || Lp % 16) { fprintf(stderr, "xfat: threads %% LWG or Lp %% 16\n"); return; }
#define RTS(N) if (NB == N) { q.parallel_for(nd_range<1>(range<1>(th), range<1>(LWG)), FAT<N>{(const int32_t *)QB, (const int32_t *)KA, (const int32_t *)VT, (const float *)sq, (const float *)sk, (const float *)bk, (bf16 *)Ob, Lp, H * D, (const int32_t *)LST, (const int32_t *)CNT, maxl}); return; }
  RTS(12) RTS(8) RTS(6) RTS(4)
  fprintf(stderr, "xfat_attn_sp: unsupported NB\n");
}
#endif
}
