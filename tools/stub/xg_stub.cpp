// CPU-only stub with the SAME exported signatures as xfa/gemm_lib.cpp (xg_gemm, xg_quant, xg_quant4). No SYCL, no GPU, never dereferences a pointer:
// it only records every received argument (pointers as uint64, ints as int32) so Python can compare sent vs received.
#include <cstdint>
#include <cstring>
struct Rec { uint64_t p[7]; int32_t i[3]; int32_t n; };
static Rec last[3];
extern "C" int xg_gemm(void *qp, const void *Ap, const void *Wp, const void *sa, const void *sw, const void *bias, void *out, int M, int N, int K) {
  Rec &r = last[0]; r.p[0] = (uint64_t)qp; r.p[1] = (uint64_t)Ap; r.p[2] = (uint64_t)Wp; r.p[3] = (uint64_t)sa; r.p[4] = (uint64_t)sw; r.p[5] = (uint64_t)bias; r.p[6] = (uint64_t)out; r.i[0] = M; r.i[1] = N; r.i[2] = K; r.n++; return 0; }
extern "C" int xg_quant(void *qp, const void *x, void *Ap, void *sa, int M, int Mpad, int K) {
  Rec &r = last[1]; r.p[0] = (uint64_t)qp; r.p[1] = (uint64_t)x; r.p[2] = (uint64_t)Ap; r.p[3] = (uint64_t)sa; r.i[0] = M; r.i[1] = Mpad; r.i[2] = K; r.n++; return 0; }
extern "C" int xg_quant4(void *qp, const void *x, void *Ap, void *sa, int M, int Mpad, int K) {
  Rec &r = last[2]; r.p[0] = (uint64_t)qp; r.p[1] = (uint64_t)x; r.p[2] = (uint64_t)Ap; r.p[3] = (uint64_t)sa; r.i[0] = M; r.i[1] = Mpad; r.i[2] = K; r.n++; return 0; }
extern "C" void stub_get(int fn, uint64_t *p7, int32_t *i3, int32_t *n) { memcpy(p7, last[fn].p, 56); memcpy(i3, last[fn].i, 12); *n = last[fn].n; }
extern "C" void stub_reset() { memset(last, 0, sizeof last); }
