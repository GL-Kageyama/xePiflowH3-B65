# FAI2 (QK-int8 + bf16-PV FlashAttention, G=2 NB=4) — ISA-level measurements, 2026-12-10, GPU1 (level_zero:1), S=15491 H=56 D=128, 6.88 TFLOP/call
All numbers = attention kernel only (pack excluded), bench/test_xfa_bridge.py; builds in xfa/ via the macros in xfa_lib.cpp (ABL1-4, LAZY_TH, PFD, SWP).

| variant | kernel ms | TOPS-eq | reading |
|---|---|---|---|
| base | 113.3 | 60.7 | production FAI2 |
| LAZY_TH=8 (skip O rescale unless max grows >8) | 199 (G=2) / 155 (G=1) | – | **slower**: data-dependent branch breaks the software pipeline / adds spill; numerics identical (relL2 0.0099) |
| ABL1 (no O rescale, incorrect output) | 118.5 | 58 | rescale ALU is NOT the bottleneck |
| ABL2 (no exp2) | 121.8 | 56 | exp2 throughput is NOT the bottleneck |
| ABL3 (no softmax at all) | 84.7 | 81 | all softmax ALU together = 29 ms |
| ABL4 (no K/V loads in the loop) | 66.4 | 104 | K/V loads = 47 ms |
| ABL3+ABL4 (DPAS + loop only) | **39.5** | 174 | DPAS floor of this tile structure |
| PFD=2/4/8 (L1/L2 prefetch) | 106.8 / 110.2 / 110.3 | – | −6 % at best: load LATENCY from L2 is not the issue |
| SWP (QK(kb+1) overlapped with softmax(kb)) | 208 (G=2, spill 7.2 KB) / 152 (G=1) | – | numerics correct; **GRF capacity** (Oacc 8 KB of 16 KB) forbids double-buffered S |

Probes: L1->GRF load bandwidth 7.0 TB/s (512 B loads, 146 B/clk/core; 7.6 with DPAS interleaved) — bw_l1.cpp; K/V streaming with the real reuse pattern (968 threads walk one head's 6 MB K/V in lockstep) 6.7-9.9 TB/s — bw_l2.cpp. The kernel uses ≈2.8 TB/s ⇒ **raw load bandwidth is not the limit.**

Findings: (1) Floor 39.5 ms (DPAS+loop) + loads 45 ms + softmax 27 ms ≈ 112 ms: the three costs are ADDITIVE, i.e. DPAS, load and vector ALU do not overlap inside a thread; with large-GRF mode only 4 threads/EU are resident so cross-thread overlap is limited. (2) Making them overlap needs registers: S double buffering (+16 regs), deeper K/V ring, while Oacc (G=2: 128 regs) already takes half of the 256-reg file. (3) The monitor's hypothesis "exp2/rescale is the bottleneck" is refuted; the real bottleneck is the register-limited serialisation of load -> DPAS -> ALU -> DPAS.
Next hypotheses (not yet tried): (a) split Oacc over two threads of a work-group by output dims (64 each → Oacc 4 KB), share P/alpha through SLM, which frees ≈64 regs for S double buffering + a deeper ring; (b) PV in INT8 (FAJ2: 89 ms measured, relL2 0.032) halves V traffic — needs the quality gate; (c) 128-reg/8-thread mode with G=1 and the Oacc split (a) so 8 threads/EU hide latency; (d) fuse several heads' softmax... not applicable.

## Oacc split over a thread pair (FAI4/FAI5), measured 2026-12-10 GPU1, same shape (kernel ms; base FAI2 113.3)
| variant | kernel ms | relL2 | reading |
|---|---|---|---|
| FAI4 SLM-share (thread p: QK+softmax of q-tile p, P+alpha via SLM, PV on dims [64p,64p+64) of both tiles; Oacc 64 regs), ring NB4=2/4/8 | 153 / 149 / **138** | 0.0099 | correct; slower than base |
| FAI4 without the barrier (timing only, wrong output) | 115 | – | barrier + SLM round trip per 16-key block costs **~23 ms**; even a free barrier does not beat base (113) |
| FAI5 recompute (both threads do QK+softmax for both tiles, no SLM) NB4=4/8 | 158 / 155 | 0.0099 | duplicated QK+softmax costs +42 ms > communication (23 ms) |
Communication (23 ms) < recomputation (42 ms), but both lose to the single-thread G=2 kernel: halving Oacc did not translate into speed because the extra loads (K tile loaded by both threads: 12 -> 8 tiles per thread but 16 per pair vs 12) and the synchronisation cancel the register relief. Small-GRF (128 regs, 8 threads/EU) builds of FAI2 spill 1-12 KB and run 3-9x slower (1.0 s at G=2): the compiler cannot use the 8-thread mode for this kernel.
Conclusion, limited to what was tested (corrected 2026-12-10 on review): only the barrier-synchronised pair split (SLM share) and the full-recompute pair split lost. This does NOT show that GRF capacity is irrelevant: untested are barrier-free producer/consumer schemes (fine-grained named barriers / SLM flags), QK and PV on different threads, software pipelining across tiles with the freed registers, and 64-key softmax. Old wording was: "GRF capacity per thread is NOT what limits FAI2." Next hypotheses: (1) the cost is per-DPAS-issue dependency stalls (accumulator chains Oacc[g][dn] used back-to-back with short distance) -> interleave 4 independent chains per kb (already 16 per kb at G=2); (2) K/V loads issued as 512 B block loads: use 2D block loads (lsc 2D, cache-line aligned 64x? ) which reduce SEND count 4x; needs raw LSC intrinsics (lsc_load_2d) and tile layout changes; (3) INT8 P·V (FAJ2 91 ms) shows the fixed non-DPAS overhead is ~50 ms even for all-INT8 -> structure-limited, so a different structure (QK for 64 keys at once, one softmax per 64 keys instead of 16: 4x fewer max/rescale/barrier-like dependency points) is the next experiment.

## 64-key softmax (FAI6) and the load-traffic model, GPU1, 2026-12-10
* FAI6 (one row-max reduction / alpha / O-rescale per 64 keys instead of per 16): correct (relL2 0.0099); G=1: 157 ms (FAI2 G=1: 150), G=2: NB=2 208 ms, NB=3/4 2.8 s (register overflow). => **softmax reductions/rescales are not the cost** (consistent with ABL1/ABL2).
* Traffic model: per thread and 16-key block FAI2 (G=2) moves K 4 tiles x 512 B (int8) + V 8 tiles x 512 B (bf16) = 6 KB L1->GRF; whole call = 54,208 threads x 968 blocks x 6 KB = 313 GB; at the measured 7.0 TB/s L1->GRF probe = **45 ms = the ABL4 delta (47 ms)**.
* Direct test (bytes removed, output wrong, timing only): skip 4 of 8 V tiles (-2 KB): 113.3 -> 100.1 ms (-13); skip all 4 K tiles (-2 KB): 113.3 -> 104.4 ms (-9). ~6 ms per KB/block, linear, so the load term is bandwidth/issue-bound on L1->GRF, and DPAS (39.5 ms) + loads (45) add up because both are charged to the same thread issue/GRF-write path.
* Therefore bytes per FLOP is the lever: bytes ~ 1/(q rows per B-tile load). Ways to cut it (each needs a measurement): INT8 V (4->2 KB, FAJ2 measured 91 ms, relL2 0.032 -> per-layer/head mixed precision under the quality gate); rows-per-load x2/x4 by splitting Oacc over 2/4 threads with P exchange (needs a cheaper sync than the 23 ms barrier: named barriers per 4-block batch, SLM flags); bf16->fp8 V (not DPAS-native on Xe2).

## V-only INT8 load + GRF restore (FAV / FAV2), 2026-12-10 — card1 (GPU1, 0000:08:00.0, 120 W), kernel-only, real q/k/v

仮説: INT8 PV が不合格だった主因は P の u8 量子化で、V の圧縮自体ではない。V だけ INT8 でロードし GRF 内で fp16 に戻して fp16 DPAS(P も fp16) を実行すれば、
V ロード 4 KB→2 KB/16 キー(−33 % の L1→GRF バイト)で最大 ~13 ms (SKIPV 実測) 短縮できる。

誤差 (相対 L2, 実 q/k/v, s0_b10 など 4 点; 参照=torch SDPA):
| 構成 | err |
|---|---|
| QK-int8 + bf16 PV (現行 FAI2) | 0.0064–0.0080 |
| + V per-token int8 (P fp16, スケールを P に畳み込み) | 0.0072–0.0082 (四乗和で +0.0028 相当) |
| + V per-channel int8 (出力側でスケール) | 0.0079–0.0093 |
| 参考: INT8 PV (P u8 + V per-channel, FAJ2) | 0.0107–0.0165 |
V 単独量子化誤差(P/QK 厳密): per-token 0.0028–0.0047, per-channel 0.0044–0.0069, per-channel+1 % 外れ値 bf16 保持 0.0028–0.0046。
→ INT8 PV の誤差増の大部分は P(u8) 側で、V int8 自体は QK-int8 の既存誤差(~0.0075)に比べ小さい。

時間 (S=15491 H=56, attention 本体のみ, ms):
| 版 | G=2 | G=1 |
|---|---|---|
| 現行 FAI2 (bf16 V) | 112.5 | 150 |
| FAV: `convert<half>(int8)` | 154 (NB4) | 192 |
| FAV2 (32 キー, 1 dword=4 キー, AND/OR で 1024+u を作る, z 補正) per-token | 221 (NB2; z 蓄積でレジスタ超過気味) | 129 |
| FAV2 per-channel (補正=1152·l, z 不要) | **111.3** (NB2) | 125.8 |
| 〃 変換を除去(誤出力, 床) | **100.0** (NB2) | 102.3 |
| 〃 fp16 denormal(u·2^-24) AND のみ | **108.6** (NB2), err 0.0079–0.0091 | 127.6 |
| 〃 バイト stride-2 mov | 162 | 123 |
→ ロード削減の床は 100 ms (トラフィックモデルと一致)。しかし int8→fp16 変換の ALU が +9〜11 ms 食い、実測の利得は 1〜4 ms (≤4 %、E2E で ≤0.4 s 見積もり)。
fp16 denormal を DPAS が正しく扱うこと(誤差が一致)は確認。誤差は +0.001 程度増えるので採用には gate v2 n=8 が必要。現時点では採用しない。
結論の範囲: 「V だけ INT8 + ALU 変換」方式は変換 ALU に律速される。変換を要さない形(例: DPAS が int8 B を fp16 A と直接受ける命令は無い)や、
変換を複数 Q 行に償却する G≥4(レジスタ不足)が必要。ロード削減自体の効果(−12 ms)は SKIPV/床で実証済み。

## P 量子化の切り分け(実データ, torch エミュレーション, 最大値正規化, V は per-channel int8) 2026-12-10, card1
bench/p_quant_emul.py。3 head × 1500 query 行。相対 L2 誤差 (b10 / b40 / s1_b2 / s1_b48):
| 方式 | 誤差 |
|---|---|
| V int8 のみ(P 厳密) | 0.0042 / 0.0048 / 0.0022 / 0.0076 |
| P u8 nearest | 0.043 / 0.072 / 0.024 / 0.059 |
| P u8 floor | 0.089 / 0.134 / 0.059 / 0.123 |
| P u8 dither(現行 FAJ2 相当) | 0.012 / 0.020 / 0.0056 / 0.022 |
| **P hi/lo (2×u8, 16 bit 相当)** | **0.0043 / 0.0050 / 0.0022 / 0.0080** (=V 量子化誤差のみ) |
→ 単一 u8 の P は拡散した注意(多数の小さな p の質量)を切り捨てるため劣化の主因。dither は偏りを消すが雑音 0.006–0.022 が残る。
hi/lo 分解は P 起因の誤差をほぼ完全に除去する(実データで検証済み)。
実装上の制約(設計検討, 実装は未): hi/lo は Oacc を 2 本持つ(int32 128 GRF ×2)。G=2 では 256 GRF を超えるため G=1 でしか成立しない。
現行 FAJ2 実測: G=2 81.3 ms / G=1 101.8 ms。G=1 hi/lo は int8 DPAS が倍になっても ~105–110 ms と見積もり(bf16 G=2 の 112.5 ms 比 ≤7 %, E2E ≤0.7 s, 見積もり)。
同一アキュムレータへ重み付き加算する方法は DPAS に無い(A 要素は u8 で重み 1 固定)。→ G=2 のまま hi/lo にするには D 方向分割(2 スレッドで D=64 ずつ)等のタイル再設計が必要。

## P 12-bit hi/lo INT8 PV with transient accumulator (HL / HLB / HLS / HL2), 2026-12-10 — card1 (0000:08:00.0, 120 W), real q/k/v

Bench: `bench/p_bits_emul.py` (誤差 vs bit 数, 実データ), `bench/time_faj.py <qkv.pt>` (実データで時間; 乱数 q/k/v では一様 attention になり hot が常に成立するため不可)。
P の固定小数点 bit 数 (最大値正規化 p, V per-channel int8, 実データ 3head×1500行, 相対 L2):
| bit | nearest | dither | (参考) V のみ 0.0022–0.0076 |
|---|---|---|---|
| 8 | 0.024–0.12 | 0.0054–0.0246 (現行) | |
| 10 | 0.009–0.048 | 0.0027–0.0109 | |
| 12 | 0.0036–0.0173 | **0.0023–0.0081** | |
l=Σ p(max 正規化) の最大は 316 (サンプル内) → 12 bit×127×l=1.6e8 < 2^31、int32 蓄積は溢れない(安全側の保証には l ガードが必要)。

実装 (FAJ2 + -DHL -DHLB): P=q12 を byte 分割(lo=byte0, hi=byte1, ALU 不要の strided copy)。 `t=dpas(0,V,hi); Oacc+=t<<8; Oacc=dpas(Oacc,V,lo)`。G=2 維持, 常駐 Oacc は int32 1 本。
- カーネル単体誤差(実 q/k/v 4点): int8PV 0.0079–0.0093 (bf16PV 0.0064–0.0080, 旧 u8 0.0107–0.0165) → P 起因の劣化はほぼ解消。
- 時間(G=2 NB=4, ms, 実データ): 旧 u8 80 / **HL 133–135** / bf16 112.5。**遅い**。
切り分け(ablation):
| 変形 | ms |
|---|---|
| 量子化のみ(2 本目 DPAS なし, hi は単一 DPAS) | 81.0 (量子化 ALU は無視できる) |
| hi 経路 (t=DPAS(0), shl, add) あり, lo DPAS なし | 125 |
| shl を除く (add のみ) | 130 |
| lo→hi の順序/g インタリーブ | 124–135 |
| hi 合成を 1 ステップ遅延するソフトウェアパイプライン | 132 (G2/NB4), 117.6 (NB2) |
| hot 選択(hi ブロック内に p≥255/4095·max がある行がある時のみ hi を実行) | 118–123 |
| hot 常に false(誤出力, 床) | 80.8 |
ISA(IGC dump, bench 外 /tmp/igc*): FAJ2<2,4> 静的命令 3939→4416 行(+12 %), スピルなし。静的命令数では説明できない +65 % → 実効の ALU 競合(合成 ALU = 16 tile×(shl+add)/32 キー)。
hot 率: 常時 hot=135, 実 hot=122, 床=81 から実データで約 76 % のブロックが hot (video DiT は p≥1/16 の鍵が多い)。→ 選択実行の利得は小さい。
HL2 (Ohi/Olo 2 本常駐, 合成 ALU なし, PBITS=16): G=2 は GRF 超過でスピル 620–700 ms, G=1 は 115.5 ms (旧 u8 G=1 102, bf16 G=2 112.5)。→ 利得なし。(HL2 の PBITS=16 で誤差が 0.014–0.023 と増えた原因は未調査: rescale 時の int→float→int 丸め等の疑い)

結論(試験範囲): 「12 bit P の INT8 PV」は精度面では実データで成立(誤差 bf16 比 +0.0015〜+0.0013)。しかし G=2 で int32 Oacc 1 本に合成する構造は ALU が律速で 118–135 ms、G=1 2 本常駐は 115 ms で、いずれも bf16 PV (112.5 ms) を下回れない。
旧 u8 の 81 ms は「P 精度の低さ」で得た速度であり、精度を戻すと ALU 合成のコストが同程度の時間を消費する。
未検証の方向: (a) hi の合成頻度を下げる(hi を 2 ブロック分まとめて累積する=V 2 ブロックを GRF に保持), (b) merge を ALU でなく DPAS で行う(Oacc を A 側に回す等価変形), (c) D 方向分割で G=2 かつ 2 本常駐。いずれも実装未。

## Phase 1: 2D block load (lsc_load_block2d) 実装と実測 2026-12-10 — card1 (0000:08:00.0, 120 W)
`load_2d<int32_t,16,H,1,false,false>(ptr, W-1, Hs-1, P-1, x, y)` は BMG で動作(`xfa/t2d.cpp` で 1KB を block_load とビット一致確認; surface 幅/ピッチは「−1」規約)。
実装: `-DL2D` FAL (K 4 tile=2KB→2×1KB チャンク, V 8 tile=4KB→4×1KB チャンク; 1 ブロックあたり SEND 12→6, 粒度 1KB), `-DT2D` (FAI2 構造のまま 512B タイルを 2D ロード)。物理レイアウトは不変(tile=128dw=16dw幅×8行)。
| 構成 (S=15491,H=56, 実 q/k/v, G=2) | ms | err |
|---|---|---|
| 現行 FAI2 (1D block_load 512B) | 111.4 | 0.007505 |
| T2D 512B 2D ロード | 112.8 | 同一 |
| FAL 1KB チャンク, NC=2 | 117.8–119.3 | 同一 |
| FAL NC=3 (48 GRF リング) | 197 (スピル) | 同一 |
| FAL G=1 NC=2 / NC=3 | 150.6 / 138.2 | 同一 (現行 G=1: 145) |
→ 2D ロードは正しく動くが速くならない。
マイクロベンチ (`xfa/bw_2d.cpp`, 4 thr/EU, L1 常駐 16KB): 帯域は「1 スレッド飛行中バイト数」で決まる(Little の法則):
| 飛行中バイト/スレッド | 1D 512B | 2D 512B | 2D 1KB | 2D 2KB |
|---|---|---|---|---|
| 512 B (U=1) | 2.41 TB/s | 2.61 | 3.12 | 3.69 |
| 1 KB (U=2)  | 3.97 | 5.19 | 4.22 | 5.05 |
| 2 KB (U=4)  | 4.70 | 4.37 | 4.78 | 5.25 |
| 4–16 KB (U=8) | 4.59 (1d512) | 4.74 | 7.15 | 7.90 |
(UNR=8 はループ展開 8 本=飛行中 4–16KB。)実カーネルの飛行中は ~1.5KB (NB=4 リング) → ~4–5 TB/s 相当で頭打ち。
SEND 数や転送種別(1D/2D)ではなく、**飛行中バイト数(=リングのレジスタ量)** が L1→GRF の実効帯域を決める。
VNNI transform(u8/u16)/transpose(u32/u64) は使用可能だが、本パックは既に DPAS オペランド配置済みなので適用余地は「パックカーネルの代替」のみ(未実装)。
→ 次の仮説: リングを大きくするレジスタ余裕を作る(qa の 32 GRF, Oacc 128 GRF を減らす構造)、または L1 に頼らず飛行中を増やす機構。

## Phase 2 (一部): D 方向分割 (FAI7<GQ>, -DDSPLIT=GQ) 実測
スレッド対が D=64 ずつ(V 半分) 担当し QK/softmax を二重計算。Oacc 64→GQ 倍で G を GQ=2,3 に拡大(q タイル 16/24 行/スレッド)。同期なし。
| GQ | 行あたりロードバイト | ms | err |
|---|---|---|---|
| 2 (旧 FAI5 と同じ形, rescale 即時化) | 4KB/16 行 | 158.6 | 0.007505 |
| 3 | 4KB/24 行 | 158.7 | 0.007505 |
→ 行あたりロードが 33 %→55 % 減っても時間不変。この構造は二重計算(QK int8 DPAS + softmax ALU + 変換)に律速される(行あたりの重複 ALU が支配)。ロードが律速でなくなる点を越えている。
HL(INT8 PV 12bit) の ALU 合成コストと整合: **FAI2 は ALU 追加にも感度がある(ロードだけの問題ではない)**。

## 自動探索 初回 (bench/autosearch.py; card1 0000:08:00.0, 120 W。200 W の値とは別管理) 2026-12-11
探索: ビルド(icpx, ISA dump) → カーネル単位スピル検査(`spilled -> Scratch`) → GPU1 で正しさゲート(relL2 有限かつ <0.02, 実 q/k/v s0_b10) + 時間(5 回平均) → 順位表(bench/autosearch_out/*_ranked.md)。GPU エラー時は探索中断し構成を CULPRIT.txt に記録。
空間: L2D{off,on} × T2D{off,on} × DSPLIT{off,2} × (G,NB){(2,4),(2,3),(2,2),(1,4),(1,3),(1,2)}。
結果(120 W, 同一入力, 誤差は全て 0.00752 = 基準 FAI2 と同一):
| 構成 | ms |
|---|---|
| FAI2 (2,3) | 114.09 (T2D 付き 114.56) |
| FAI2 (2,2) | 115.21 |
| FAI2 (2,4) = 現行本番 | 115.69 / 115.47 |
| FAL (L2D) (2,2) | 121.5 |
| FAI2 G=1 各種 | 139-200 |
- 差は FAI2 (2,3) 対 (2,4) で 1.4 %。1 回 5 反復の測定なので誤差内の可能性があり、採用には反復測定が要る(未実施)。
- FAL(2,4): ISA で spill 30 → 時間測定せず除外(スピル検査が効いた例)。FAL G=1,NB=4 は NaN(リング深さが 6 チャンクを割り切れない既知問題)で正しさゲートが除外。
- T2D は効果なし(Phase 1 と一致)。
- **DSPLIT=2 は正しさゲートで全点 NG (relL2 0.83)**。現行ソースを素直に `-DDSPLIT=2` でビルドした lib は time_fai.py でも誤差 0.83。一方、以前の実測に使った libxfa_ds2.so(07:46 ビルド)は誤差 0.0075・158.6 ms。ソースは同一(xfa_lib.cpp 07:46:18 → ds2 07:46:32)なのにバイナリは全域で異なる(561k バイト差)。以前のビルドフラグが記録されておらず再現できていない。→ D-split の過去の 158.6 ms / err 0.0075 は「再現不能な実測」として扱う(結論『二重計算律速』は性能面で変わらないが、再現性は未解決)。IGC のミスコンパイルの可能性も含め未調査。

## コンパイラ再現性調査 (D-split で別バイナリが出た件) — 2026-12-11 解決
- コンパイラ: Intel oneAPI DPC++/C++ 2026.2.0 (2026.2.0.20261001)。旧 libxfa_ds2.so と現行ビルドは同一バージョン。
- **ビルドは決定的**: 同一ソース・同一フラグで 2 回ビルドした .so は md5 一致 (fd673c1e…)。
- フラグ総当たり (O0/O1/O3/JIT/std17/-device bmg-g21/GRF 無し) はいずれも旧バイナリと不一致。かつ -O0 でも relL2 0.83242 と同じ誤差 → **最適化や IGC ミスコンパイルではなくソース内容の問題**。
- 原因: FAI7 は ring スロットを `j % NB4` で決めるが、kb 境界をまたぐ先読みで連続するには `8 % NB4 == 0` が必要。ソース既定値は `NB4 3` (他カーネル向け) で、旧ビルドは `-DNB4=4` を付けていた (フラグ未記録)。
- 検証: `-DDSPLIT=2 -DNB4=4` でビルドした .so は旧 libxfa_ds2.so と **0 バイト差 (バイト完全一致)**。GPU1 (120 W) で relL2 0.00752・162.1 ms (旧記録 158.6 ms は別日・別条件)。NB4=2 は 0.00752・179.1 ms、NB4=3 (既定) は 0.832 (誤)。
- 対策: FAI7 に `static_assert(8 % NB4 == 0)` を追加。自動探索の D-split 点は `NB4=4` を必須にする。「過去実測が再現不能」の扱いは撤回し、D-split = 162 ms (120 W, G 相当 GQ=2) は FAI2(2,4) の 115.5 ms より遅い、という結論は再現確認済みで維持。

## Attention 構造比較 A/B/C (2026-12-11, card1 = 0000:08:00.0, 120 W。200 W 再測定は card0 復旧後)
実形状 S=15491→Lp=15504, H=56, D=128 (s0_b10)。測定は bench/attn_c_gemm.py, bench/attn_traffic_model.py(生出力 bench/autosearch_out/attn_structures_card1_120W.txt)。モデル値は「見積もり」。
**測定したもの**: FAI2(2,3) 114.1 ms / 現行(2,4) 115.5–115.7 ms / D-split(GQ=2,NB4=4) 162 ms / VRAM copy 867 GB/s(r+w 合計)。
**C (GEMM 主体) 実測**: torch._int_mm による QK(S 全体を int32 実体化)は R(行タイル)=512 で 8 ヘッド 22 ms → 全 56 ヘッド **約 155 ms (22 TOPS)**。S が int32 で VRAM に出るため書込帯域律速(7.7 GB/22 ms ≈ 350 GB/s)。Lp が 64 の倍数でないと 10 TOPS 以下に悪化(15491 のままだと 359 ms)。PV: bf16 matmul 全ヘッド換算 82–101 ms(34–42 TFLOPS)、int8 _int_mm 44–118 ms。softmax を torch eager で書くと 1.6 s。→ **既存 GEMM の 150〜169 TOPS は QK では出ない**(出力が int32 で巨大。エピローグで int8/bf16 に落とす専用カーネルが必須)。
**C モデル**: P を int8 で実体化して write+read = 26.9 GB → VRAM 時間下限 31 ms、bf16 なら 62 ms、int32 なら 248 ms。これに QK 演算(INT8 150 TOPS で 23 ms)と PV 演算(bf16 100 TFLOPS 仮定 35 ms, 実測 torch は 42)が加わる。完全に重ねられない限り合計 ≳ 100〜130 ms(見積もり) → FAI2 114 ms を明確に下回る根拠は無い。専用エピローグ融合 GEMM×2 + softmax カーネルの 3 本が必要で、未実装。
**FAI2 の律速(モデル)**: 114.1 ms で L1→GRF 323 GB = 2.83 TB/s = Xe コア当たり約 59 B/clk(20 Xe コア・2.4 GHz 仮定, 見積もり)。ロード系の理論 64 B/clk の約 92 %。→ FAI2 は既に L1→GRF 帯域のほぼ上限。高速化できるのは**バイト/行を減らす場合のみ**: G=3 で 215 GB(下限 約 76 ms, 見積もり)、G=4 で 161 GB。
**A (Split-KV)**: L1→GRF は FAI2 と同じ(行ブロック当たりの K/V 読出しは分割しても不変)。partial O の往復が NS=2 で 1.8 GB, NS=4 で 3.6 GB(VRAM 2〜4 ms 分)増えるだけ。スレッド数は 54264 でHW スロット約 1280 を大きく超えるので占有率律速でもない → **単独では利得なし(モデル)**。有用になるのは GRF 制約で G を増やせない場合に「同一 Q を複数スレッドで分担」して G 相当を稼ぐ時だが、K/V 再利用は各スレッドの GRF 内でしか効かないため分担しても L1→GRF は減らない。数学的統合は bench/splitkv_equiv.py(CPU)で等価確認済み。実カーネルは未実装(予測が「同等〜わずかに悪化」であり、実装コストに見合う仮説を持てていない。見積もり)。
**B (K/V 中心)**: K/V ブロックを GRF に置き Q タイルを回すと、(Q, KV) ステップごとに O 状態(8 行×128×4 B)の読み書きが必要。16 キー保持で 73 B/行/キー vs FAI2 24 B/行/キー(約 3 倍)。32 キー保持でも 36 B。→ **L1→GRF を減らす目的に逆行(モデル)**。O を GRF に残したまま K/V を回す現行(Q 中心)が最小バイト。未実装。
**2D block load 実装状況**: 実装済み(FAL=-DL2D 1 KB チャンク, T2D=FAI2::ld の 512 B タイル)。実測: FAL(2,2) 121.5 ms(FAI2 より遅い), T2D 114.56 ms(差なし)。SEND 数削減は帯域律速のため時間に効かない。
**hi/lo 複数ブロック累積**: 実測済みの HL(毎ブロック合成)133–135 ms, HL2(Ohi/Olo 常駐, 合成なし)G=2 は GRF 超過でスピル 620–700 ms, G=1 115.5 ms(bf16 G=2 112.5 ms 比で利得なし)。DPAS での合成(重み付き)は A 要素が u8 で重み固定 1・V を 256 倍すると int8 に収まらないため、**等価な DPAS 合成は成立しない**(数学的に確認)。
**結論(測定+モデルの範囲)**: Attention は L1→GRF 帯域のほぼ上限(約 92 %, 見積もり)。FAI2 のパラメータや Split-KV/K/V 中心への構造変更では下げられず、下げる道は (1) バイト/行の削減= G↑(GRF 容量が壁。Oacc 192 GRF) または V の 1 B 化(精度は hi/lo の ALU/GRF に阻まれた), (2) 方式 C の融合 3 カーネル化(下限 ≳100 ms で FAI2 と同程度)。いずれも現時点で FAI2 の 114 ms を明確に切る実測は無い。

## Oacc 圧縮保持 FAI8 (2026-12-11, card1 = 0000:08:00.0, 120 W)
仮説: Oacc を常時 fp32 で持つ必要は無い。fp16 で常駐させ、M 個の 16 キーブロック(チャンク)ごとに fp32 の短命アキュムレータへ復元→DPAS 累積→fp16 へ戻す。チャンク内は P を保持し PV を dn 優先順にして、fp32 アキュムレータ(8 GRF/タイル)の寿命を 1 つの dn の M 個の V タイルの間に限定。ソフトマックスの max/alpha もチャンク単位(遅延リスケール粒度)にして Oacc の復元・スケール・再圧縮を同時に 1 回で行う。l は M ブロックごとに行 8 要素へ縮約して保持(GRF −21/G=3)。実装: xfa_lib.cpp `FAI8<G,NB,M>` (-DFAI8M=M, OSC マクロで P のスケール)。
- エミュレーション(bench/oacc_compress_emu.py, 実 q/k/v, 64 行, 参照 fp32): fp32 0.0003、**fp16 常駐 M=1 0.0064–0.0090 / M=4 0.0025–0.0031 / M=16 0.0011–0.0013**、bf16 常駐 M=1 0.037–0.070(不可) / M=64 0.0043。圧縮の相対誤差は M が大きいほど小さい(丸め回数が減る)。fp16 が必須(bf16 は仮数不足)。
- 実カーネル(as_worker, 実 q/k/v s0_b10, XFA_LP_ALIGN=192, 120 W, relL2 は fp32 参照でなく SDPA bf16 比。基準 FAI2 は 0.00752):
 | 構成 | ms | relL2 | spill(ISA) |
 |---|---|---|---|
 | 現行本番 libxfa10 FAI2(2,4) | 115.3 | 0.00752 | 0 |
 | FAI8 G=2 M=1 NB=4 | 127.6 | 0.01198 | 0 |
 | **FAI8 G=2 M=2 NB=4** | **105.0** (縮約 l 版; 縮約前 100.6) | 0.00936 | 0 |
 | FAI8 G=2 M=3 NB=4 | 105.1 | 0.00853 | 0 |
 | FAI8 G=2 M=4 NB=4 | 196.6 | 0.00818 | (ring 長が大) |
 | FAI8 G=3 M=2 NB=3 (spill 0) | 136.6 | 0.00936 | 0 |
 | FAI8 G=3 M=2 NB=2 | 173.5 | 0.00936 | 0 |
 | FAI8 G=3 縮約前 l (spill 45–103) | 263–430 | — | 45–103 |
- 所見: (1) **G=2 のまま圧縮 Oacc + チャンク遅延リスケールで FAI2 比 −9 %(−10 ms)**。G を増やさなくても、rescale の ALU(1 ブロック当たり Oacc 全体 × )をチャンク化で半減できた効果が大きい。(2) G=3 は l 縮約で spill 0 を達成(Oc 96 + qa 48 GRF)、しかし 136.6 ms で G=2 より遅い → ロード削減(−33 %バイト/行)の利得より、ALU と GRF 競合/ring 長の不足が勝つ。G=4 は Oc 128 + qa 64 でほぼ確実に不成立(未実装)。(3) l 縮約は G=2 で +4 ms(100.6→105.0)。G=2 では縮約不要、G=3 では必須(マクロ化は未)。
- 誤差: relL2 0.00752 → 0.00936(M=2)。ゲート前は未合格扱い。動画品質ゲートは bench/gate_f8.sh。

## 計算量削減の実データ調査 (2026-12-11, CPU 計算; 実 q/k/v s0/s1 × block 2,10,25,40,48; acts = fc2 入力 3 ブロック×2048 token; **サンプルが限られるため一般化は未検証**)
- **ステップ間再利用(bench/corr_probe.py)**: PiFlow 2 ステップでは step0 と step1 の Attention 出力が全く異なる。O(step1) vs O(step0) の relL2 = 0.96–1.43(ヘッド最小 0.38–0.85)、attention 行の総変動距離 TV = 0.62–0.87、q/k/v のステップ間相対差 0.55–1.39。→ **ステップ間の部分 Attention 再利用・O 再利用は不成立**(50 ステップ級の隣接ステップとは別物。2 ステップでは測定済みの範囲で不可)。ただしヘッド別の最小 relL2 0.38(b2)は一部ヘッドに限っては相関があることを示す(未利用、閾値設計が必要)。
- **隣接トークン類似度(Q/K/V, video token)**: x 方向 cos Q/K 0.64–0.80, V 0.18–0.64; y 方向 Q/K 0.56–0.74, V 0.16–0.49; フレーム方向 Q/K 0.55–0.76, V 0.17–0.48。中程度の相関で、トークン統合(K/V クラスタリング)で誤差 <1 % に抑えられる水準ではない(V の cos が低い)。K/V クラスタリングそのものの誤差評価は未実施。
- **SwiGLU(fc2 入力, 14336 ch)**: 要素単位では疎(絶対値が rms の 0.1 倍未満が 44–67 %、下位 50 % 要素のエネルギーは全体の 0.02–0.16 %)。しかし DPAS が使える構造では疎でない: **チャネル列ごと一律に落とす**と 25 % で relL2 0.055–0.170、50 % で 0.107–0.364; **8–16 token × 32–64 ch のタイル単位**で入力 relL2 ≤0.02 を許してもスキップできるのは 0.1–0.6 %。→ 現状の GEMM(K 方向を DPAS で埋める)では SwiGLU 疎性は利用できない(要素疎は構造化できない)。tok×ch の別形状・token ソート(類似 token を同一タイルへ)での再評価は未実施。

## FAI8 (G=2, M=2) 端到端と品質ゲート v2 (2026-12-11, card1 = 0000:08:00.0, 120 W。200 W 未測定)
- **無効だった最初のゲート 4 本(破棄)**: サーバーにデプロイされた xfa_attn.py(12/8 版)が `XFA_LP_ALIGN` を読まず Lp=15504(Lp/16 が奇数)→ FAI8 が「needs Lp/16 % M == 0」を 392 回出して**カーネル未実行**(15.5 s, LPIPS +0.757)。manifest から削除。**手順の教訓: ゲート前に comfy.log の `xfa:` エラー 0 件と dbg 1 本の確認を必須化**(以後 gate 前チェックとする)。リポジトリ版 xfa_attn.py をデプロイして解消。
- 持続負荷カーネル(bench/sustained_attn.py, 150 回連続): libxfa10 FAI2(2,4) 121.1 ms(末尾 20 回), FAI8 113.3 ms(−6.4 %)。単体 5 回測定の 115.3→105 ms(−9 %)より縮む(クロック/電力)。
- **端到端 `[denoise]` (seed 6, 同一サーバー構成, NB=4, E6+F1+HQ2+F1DPAS)**: FAI2 libxfa10 26.68 / 26.62 s(ハッシュ 5b341e45); FAI8 26.04 / 26.24 s(5f13dd35; 別セッション)、ゲート中 26.21 / 26.18 / 26.27 s。**短縮は約 0.4–0.5 s(≈2 %)**で、カーネル単体の −9 % から期待した ~1 s より小さい。
- **ゲート v2 (seeds 6–9, 規則不変)**: E6_F8M2on 平均 (LPIPS−floor) = **+0.0298 (SE 0.013), per-seed [−0.002, 0.059, 0.038, 0.023], ΔPSNR −0.6 dB → FAIL**(基準 ≤0.02)。対照 F1HQ2 は −0.0123 PASS。→ **FAI8 M=2 は不採用**(fp16 常駐 Oacc の誤差 relL2 0.0094 が品質ゲートを通らない)。M=3(relL2 0.0085, 105 ms)は未ゲート、M↑で誤差は下がるが ring 長が増え M=4 は 190 ms 超に悪化。
- 結論: Oacc の fp16 圧縮 + チャンク化は**カーネル単体では −9 % だが、品質ゲートで不合格かつ E2E 利得 ≈0.5 s**。採用せず。G=3 は spill 0 でも 136 ms で成立しなかった。

## 方式 A: QK GEMM + 融合 epilogue + bf16 PV (GK1/GK2, 2026-12-11, card1 0000:08:00.0, 120 W, 実 q/k/v s0_b10)
実装 (xfa_lib.cpp `GK1<RT,NB>`, `GK2<G,NB>`, bench/gemm_attn.py): K1 = INT8 DPAS の QK、epilogue で 量子化スケール適用 → 16 キーブロックごとの行最大値 → s'=s−max(ブロック内, fp16, ≤0)と max を書き出し。**INT32 行列は GRF から出ない**。K2 = 全ブロック max の事前走査 → P=exp2(s'+(m_blk−m_final)) → bf16 PV。クロスブロックの rescale が不要(統合は数学的に厳密)。S' タイルは 8 行×16 キー(128 half)が PV の DPAS オペランド配置そのままで、transpose/shuffle/copy 無し。
| 構成 | K1 | K2 | 合計 | relL2 | スコアバッファ |
|---|---|---|---|---|---|
| RT=2(16 行/thread) NB1=4 KS=12 / G=2 NB2=4, 8 ヘッド毎 | 104.1 ms (33 TOPS) | 138.4 ms (25 TFLOPS) | **242.5 ms** | 0.00752(FAI2 と同一) | 3.87 GB/8 ヘッド(全ヘッドで 27 GB) |
| RT=2 / G=2 NB2=2 | 103.9 | 180.5(誤り版 ldo=0 の時間) | — | — | — |
| RT=4(32 行/thread) / G=2 | 116.7 | 167.3(同上) | — | — | — |
| RT=2 / G=3 NB2=2 | 103.6 | 225.7(同上; spill 3 ) | — | — | — |
(ldo=0 のバグ版の K2 時間は参考値。正しい版は RT2/G2/NB4 のみ測定。)
- 数学の検証: 部分 max/sum/O の統合は誤差 0.00752 で FAI2 に完全一致 → **統合式は正しい**。
- 性能: **FAI2 114 ms に対し 242.5 ms(2.1 倍遅い)**。K1 は QK だけで 104 ms=33 TOPS(INT8 GEMM 150 TOPS 超の 1/4.5)。書き出し 27.2 GB/104 ms = 約 260 GB/s、K2 の読み 27.2 GB+V/138 ms 約 200 GB/s で、どちらも **VRAM 帯域律速**(コピー実測 r+w 867 GB/s の約 1/3〜1/2 しか出ない = 散在小ブロックの 256 B ストア/ロード)。
- **L2 常駐化は不成立**(論証, 見積もり): スコア S' を L2(18 MB 想定)に収めるには同時に動く全スレッドの S' が 18 MB 以下 → 1280 スレッド×1 スレッド当たり 14 KB 以下 = キー方向 約 30 キー分だけ → 実質 FlashAttention のブロック処理に戻る。ヘッド/行チャンク起動で L2 に収める案は 並列度(スレッド数)が足りず(Q 16 行/thread で 16 行×全ヘッドでも S'=56×16×15.5k×2 B=28 MB)不成立。
- 結論: **INT32 を書かなくても、中間スコアを VRAM に置く構造は FAI2 の 2 倍以上遅い**。方式 C の「大型 GEMM + 実体化」は、実体化量(fp16 で 27 GB 書き+27 GB 読み)が下限 ≳ 60 ms を作り、さらに散在アクセスで実効帯域が 1/2〜1/3 になるため FAI2 を超えられない(測定済み範囲)。epilogue をさらに融合して書き出しを 1 B/要素にしても下限 31 ms+演算 で ≳100 ms(見積もり)。
- G=3 の K2 は spill 3 (l を 128 要素で保持)。K2 は softmax の rescale が無く ALU は軽いが、**ロード律速のまま**。

## 低ランク K / K・V クラスタリング / ヘッド別感度 (実 q/k/v, CPU, bench/kv_compress_probe.py; サンプル: s0b10, s0b40, s1b25, 64 クエリ行)
- **K の低ランク近似(ヘッドごとに SVD, スコア q·K を rank-r 射影で計算)**: 8 ヘッド平均の相対誤差 r16 0.30–1.00, r32 0.18–0.91, r64 0.07–0.81(ブロックで大差: b10 が最良, b40 が最悪)。全 56 ヘッドの r=64/96: s0b40 は **0/56 ヘッドも誤差 <0.05 に届かない**(中央値 0.30/0.26)、s1b25 は r96 で 16/56 ヘッドが <0.05(中央値 0.061)。FAI2 の誤差予算(≈0.0075)に比べ桁違いに大きい。→ 低ランクはヘッド一律でも**ヘッド別適応でも現状は不成立**(FLOP 削減は r/128 ≥ 0.5 しかなく利得も小さい)。
- **K/V クラスタリング(k-means 6 反復, クラスタ平均 V, log 個数バイアス)**: C=1024(15 倍少ないキー)誤差 0.25–0.68, C=4096(4 倍)誤差 0.19–0.27。k-means 自体のコストも未計上。→ **不成立**(誤差が許容の 25 倍以上)。
- 位置づけ: これは「全ヘッドの全キー」を一様に近似した場合の結果。ヘッド別の適応選択は低ランクで一部(s1b25 r96: 16/56)に <0.05 のヘッドがあるものの、<0.02 は 0 で、品質ゲートを通る水準の構成は見つかっていない。
- 訂正・補足(全 56 ヘッド): s0b10 は r96 で **8/56 ヘッドが <0.02、48/56 が <0.05**(中央値 0.033), r64 は <0.05 が 5/56。s0b40 は r64/r96 とも 0/56。s1b25 は r64 で 0/56、r96 で <0.05 が 16/56。→ **ブロック(層)とヘッドで感度が大きく異なる**ことは確認(適応選択の余地は s0b10 型の層にだけある)。ただし r=96 は FLOP 削減 25 % 未満で、射影コストも加わり正味の得は小さい(見積もり)。品質ゲートを通る構成は未発見。

## FAI8 M=3 ゲート v2 (2026-12-11, card1 120 W, gate_kernel.sh 前検査付き)
前検査: server XFA_LIB=libxfa_f8m3.so (md5 32d5a4a3fb76, align 192), lib が実際にサーバーへマップ済み(/proc/pid/maps), xfa エラー 0 件(全 5 run), 出力ハッシュ 241ad8f0 ≠ FAI2 基準 5b341e45(=候補カーネルが経路で実行)。`[denoise]` 26.26–26.32 s(FAI2 26.62–26.68 s)。
結果: E6_F8M3 平均 (LPIPS−floor) **+0.0397 (SE 0.013)**, per-seed [0.010, 0.073, 0.032, 0.044], ΔPSNR −1.0 dB → **FAIL**(基準 ≤0.02)。M=2 は +0.0298。relL2 は M=3 の方が小さい(0.00853 vs 0.00936)のに動画 LPIPS は悪化 → カーネル誤差(relL2)と動画品質ゲートは単調対応しない(n=4, SE 0.013 の範囲では M=2 と M=3 の差は有意でない)。いずれも不合格 → **FAI8 は不採用、本番経路(libxfa10 / FAI2)に残さない**。gate_kernel.sh の前検査(ハッシュ・マップ・エラー・出力差)は今後のカーネル候補で必須。

## K/V 中心型 KVC と Split-KV FSK の実カーネル (2026-12-11, card1 = 0000:08:00.0, 120 W, 実 q/k/v s0_b10, bench/structure_search.py → autosearch_out/structures_card1_120W.{json,md})
全点 relL2 0.00752(FAI2 と同一 = 部分統計量の統合・状態更新は数学的に厳密)、GPU エラー無し。
| 構造 | 構成 | ms | 備考 |
|---|---|---|---|
| FAI2 (基準, libxfa10) | G2 NB4 / NB3 | 115.2 / 113.9 | |
| FAI8 (fp16 Oacc, 品質ゲート不合格) | G2 NB4 | 105.1 | 採用不可 |
| **Split-KV (FSK + MRG)** | G2 NB4 KS=1 / 2 / 4 / 12 | 116.0 / 115.5 / **114.7** / 161.8 | KS≤4 は統合コスト≈0、**速度利得も 0**(占有率律速でないため) |
| **K/V 中心 (KVC)** | G1 NQ1 SLM | 300.3 | rows/thread 8 |
| | G1 NQ2 SLM | 466.2 | 16 |
| | G1 NQ3 SLM | 436.8 | 24 |
| | G2 NQ1 SLM | 518.1 | 16 |
| | G1 NQ2 / NQ3 グローバル(L1/L2/VRAM)状態 | 557.1 / 588.1 | |
| GEMM 型 A | RT2 G2 | 242.7 | |
- KVC の設計: K(4 タイル)と V(8 タイル)の 16 キーブロックを GRF に 1 回だけロード(96 GRF)し、NQ 個の Q グループに連続して DPAS。**Oacc/m/l は GRF 非常駐**(SLM の thread 専用領域またはグローバル scratch に fp32 で置き、dn ごとに ロード→alpha 倍→DPAS→ストア)。spill 0(全構成)。
- 退避コスト実測: 状態の読み書き 976 GB(8.6 KB/タイル/ブロック)を SLM 経由で 300 ms 消費 = **約 3.25 TB/s**、K/V ロードは NQ=3 で 323→215 GB に減るのに、状態 r+w が 976 GB 乗るため**総時間は FAI2 の 2.6〜5.1 倍**。状態を L1/L2/VRAM(グローバル)に置くと 557〜588 ms(SLM より 20〜30 % 悪い)。K/V 再利用率(1 ロード当たり行数)を上げても、状態の往復バイト(行・ブロック当たり約 1 KB)が K/V の節約(行・ブロック当たり約 380→250 B)を桁違いに上回る。
- **「退避を 16 キーでなくより大きな K 区間の境界で」**: 状態を GRF に置けるのは Oacc が GRF に収まる行数までで、K/V がブロックごとに L1 から再ロードされるため、区間境界での退避は FAI2 と同じ L1→GRF 量(行数/スレッドが同じなら)のまま状態往復だけが付く。実測の裏付け: Split-KV で退避を KS=4(≈3888 キー区間)にしたコストは 0.7 ms 以下(114.7 vs 115.2)で、**退避自体はほぼ無料だが、K/V 再利用率は上がらず利得も無い**。K/V 再利用を上げるには GRF に載る行数を増やす必要があり(G=3 は fp32 Oacc 192 GRF で spill, fp16 圧縮 Oacc は FAI8 で品質ゲート不合格)、両立する構成は見つかっていない。
- Split-KV の大きな分割(KS=12)は部分バッファ 5.4 GB + 往復 10.9 GB で 162 ms に悪化。

## K の低ランク近似: 時間見積もりと QKV 融合の可否 (測定=誤差, 見積もり=時間)
- 誤差(実測, 前節): r=64 は s0b10 のヘッド中央値 0.082、s0b40 0.30、s1b25 0.14; r=96 は 0.033/0.26/0.061; r=128 は厳密。ヘッド別適応(誤差 <0.02 のヘッドのみ圧縮)は s0b10 の r=96 で 8/56 ヘッド、他の層は 0。
- 時間(見積もり): K ロード 2 KB/ブロックの削減分を SKIPV の実測(V −2 KB ≈ −13 ms)に比例させると、r=96 で −0.5 KB → **≈ −3 ms(2.7 %)**、r=64 で −1 KB → **≈ −6.5 ms(5.6 %)**。QK の DPAS 本数も 4→3/2 に減るが小さい。誤差は FAI2 の 0.0075 に対し 10〜100 倍で、採用に値する利得ではない。**実カーネルは未実装(誤差が先に不合格のため)**。
- 固定射影の求め方: 層・ヘッドごとに SVD をオフラインで行い K 射影行列 P(128×r)を焼き込めば動的 SVD は不要。ただしキャリブレーションデータ依存(別プロンプトでの汎化は未検証)。
- **QKV 射影との融合は不成立**: q/k は射影後に RMSNorm + RoPE(位置依存の回転)が掛かるため、固定射影 P は RoPE と可換でなく W_k に畳み込めない。P は RoPE 後に K へ掛ける別 GEMM(2·15.5k·128·r·56 ≈ 21 GFLOP, 無視できる)になる。

## 2026-12-12 — current time breakdown and prefetch (PFD) re-examination, card1 (0000:08:00.0, 120 W only; nothing mixed with the 200 W numbers)
**Breakdown, quality-passing config (E6+F1+HQ2+F1-DPAS, sparse.cfg dense_blocks[0]/xfa/sparse_steps[0,1], prepack on), torch-profiler XPU trace (profiled run is slower: 55 s; use only the shares), window = after the last weight-upload copy: span 27.1 s, device busy 25.8 s** (docs/prof_1212_card1_120W.txt is the key_averages table of the whole sample incl. upload):
| part | s | share of busy |
|---|---|---|
| FAI2 attention (98 calls, mean 119.8 ms, min 107.8, max 121.4) | 11.74 | 45.5 % |
| attn pack_q/k/v | 0.64 | 2.5 % |
| XG GEMM (qkv, fc1; 372 calls) | 6.19 | 24.0 % |
| gemm_kernel (_int_mm, bf16 mm; 2812) | 2.87 | 11.1 % |
| elementwise/other (28k launches) | 2.15 | 8.3 % |
| HQ2 0.47, triton _k2 0.41, _epilogue 0.38, micro_sdpa 0.38, memcpy 0.31, F1 0.27 | 2.2 | 8.6 % |
=> attention incl. pack 12.4 s (48 %); non-attention 13.4 s. Unprofiled denoise at 120 W is ~26.2 s (bake_ab table). (The older prof_trace_f1on_1210 trace predates HQ2/F1-DPAS/prepack/engine and is not used.)

**Prefetch (already existed as -DPFD; never in production; the earlier 2/4/8 scan only)**: kernel-only, FAI2<2,4>, card1 120 W, ms (same worker, `as_worker.py`): base 115.86/115.51 (two identical builds → ±0.35); PFD=1 top-of-block 111.70; PFD=2 112.36; PFD=3 112.58; with -DPFSPREAD (prefetch of tile i issued inside iteration i, interleaved with DPAS) PFD=1 **109.33**, PFD=2 111.64, PFD=3 111.65. 4 alternating repeats: base 115.56-115.69, PFD1+spread 109.26-109.37 (−6.3 ms, −5.5 %), relL2 unchanged 0.00752. Partial masks (PFMASK, PFD=1 spread): K tiles only 116.2, V tiles only 114.7, V tiles 4-7 only **124.4 (worse)**, V tiles 8-11 only 111.3 → not additive; all 12 tiles needed.
ISA (loop body of FAI2<2,4>, base): 336 instr per 16-key block per thread: 24 dpas, 26 loads (2 per 512 B tile), 10 math.exp, 72 mul, 87 mov (54 int-typed repacks, 8 f→bf16 converts, 8 s32→f), 17 sync.allwr (scoreboard waits), 16 mad, 23 sel. Prefetch build: +24 prefetch instr/block, no change in loads/DPAS/mov counts (the compiler also peels a second copy of the loop for the `kb+PFD<nkb` guard). So what is removed is not instructions but L2→L1 first-touch wait time at the load-use syncs.
**Sustained load (250 back-to-back calls incl. pack, same card, alternating ×2): libxfa10 first5 118.1/118.5, last20 120.6/120.7 ms; libxfa11 (PFD1+SPREAD) 113.2/113.4, last20 117.5/117.8 ms → the −6 ms single-shot gain shrinks to −3.1 ms (−2.6 %) at the 120 W cap.**
**E2E (pf_e2e.sh, server restarted per lib, seed 6, NB=4, same config as gate_kernel; warm run discarded): libxfa11 25.99 / 26.33 / 26.44 s; libxfa10 25.99 / 26.42 / 26.42 s; hash 5b341e45 in all 8 runs (bit-identical), 0 xfa errors.** Expected from the sustained number: 98 x 3.1 ms = 0.3 s — below the run-to-run spread of n=3 (≈0.2 s), so NO E2E gain was demonstrated. Not claimed.

## 2026-12-12 — the "54 integer movs = P repack" hypothesis tested against the ISA: FALSIFIED (card1 120 W; base FAI2<2,4>, per 16-key block per thread; loop = BB_3, file docs/fai2_loop_isa_base_1212.txt)
The earlier statement "54 of the 87 movs are P repacks, upper bound ~6 ms" was an inference from operand TYPE (ud) and an instruction-count ratio; it was not traced. Tracing every mov to its source line ($ ids of the vISA) gives:
| 87 movs in the loop | n | what |
|---|---|---|
| f32->bf16 convert of P | 16 | `mov (16\|M0/M16) r225..r228:bf <- r221..:f` (g=0) and r249..r252 (g=1): written DIRECTLY into the registers that the PV dpas reads as Src2 (`dpas.8x8 ... r225.0:bf`, `r249.0:bf`), 2 movs per GRF (2 rows) |
| P-related repack/copy between convert and Src2 | **0** | none exists |
| row-max tree reduction (select-view gathers, $218-224, $289-295) | 28 | horizontal max over the 16 key lanes of each of 8 rows |
| broadcast of per-row scalars (sq/skv/bkv/m/alpha replicate_vs_w_hs, $210-217, 229-232, 237-240, 285-288, 300-303, 308-311) | 27 | lane->row broadcasts |
| s32->f32 convert of the QK result | 8 | |
| other | 8 | |
=> the requested "write the BF16 result straight into Src2" is ALREADY what the compiler generates; no source change can remove P movs because there are none. No change was made for it.
Measured bound for what IS there (timing-only ablation ABL5: row max taken from the first 8 scores instead of the tree; output relL2 0.00752 -> 0.00754 since the max only guards range; card1 120 W kernel-only, same worker): 115.69 -> **106.93 ms (−8.8 ms, −7.6 %)**. This bounds the cost of the horizontal row-max reduction INCLUDING its dependency chain (not just its 28 movs); it is a measured bound for removing the whole reduction, not an achievable saving of any specific code change. (Earlier ablations ABL1/ABL2/ABL3 removed rescale / exp / all softmax: 118.5 / 121.8 / 84.7 ms.)
Root cause of the reduction/broadcast movs: S = dpas C tile has lanes = keys, registers = 8 query rows, so max/sum over keys is a cross-lane operation and the per-row scalars m, alpha, sq must be broadcast across lanes. Candidate (NOT yet implemented, needs its own correctness/ISA/timing check): transposed formulation S^T = K·Q^T (A = K rows as stored, B = Q^T packed; lanes = 16 queries, 16 registers = 16 keys): max over keys = vertical max over registers, m/l/alpha are per-lane vectors that multiply O^T registers without replicate, P^T bf16 pairs are formed by two stride-2 converts per register (same 16 converts as today), O^T = V^T·P^T with V pre-packed as V^T A-tiles. Counts per 16-key block per thread (G=2 equivalent = 16 queries), derived from the dpas shapes and not yet from ISA: dpas 24 -> 24, V/K bytes loaded unchanged, Oacc registers unchanged (16 d-blocks x 8 GRF), the 28 gather + 27 broadcast movs expected to drop to ~0 (replaced by 15 vertical max + a few per-lane ops); l is summed in a different order (fp32 reassociation, not bit-identical to the current kernel); a final O^T->O transpose store is needed once per thread; pack_q/pack_k/pack_v change layouts. Risk: unknown compiler scheduling (e.g. ABL1/ABL2 got SLOWER when work was removed).

## 2026-12-12 — FAT: transposed-score attention prototype (xfa/fat_lib.cpp; card1 0000:08:00.0, 120 W cap; every number below is card1/120 W)
Design (all of it in one small complete loop): S^T = K·Q^T (DPAS A = K tile 8 keys x 32 dims int8, B = Q^T slice 32 dims x 16 queries; lanes = 16 queries, 2 C tiles = 16 keys), same fp32 op order as FAI2 for the scores (`((acc*sq)*sk)+bk`, mask bias bk per key, padded keys -1e30); max over keys = vertical max over registers; m, l, alpha per-lane vectors; P = exp2(S - m) -> bf16 pairs of keys packed into one dword (two stride-2 converts per register) = DPAS B operand; O^T += V^T·P^T (A = V^T tile 8 dims x 16 keys bf16, C = 8 dims x 16 queries); epilogue: o/l then 32-bit scatters (bf16 pairs of adjacent dims) into the row-major output. New pack kernels: Q^T (B layout), K (A layout), V^T (A layout) — included in all FAT timings below.
**ISA (loop body per 16-key block per thread, same 16 queries x 16 keys; docs/fat_vs_fai2_isa_1212.txt; loop = the BB with the DPAS):**
| | FAI2<2,4> | FAT NB=12 | FAT NB=8 |
|---|---|---|---|
| instructions in loop | 336 | 326 | 329 |
| dpas | 24 | 24 | 24 |
| loads (load.ugm) | 26 | 26 | 26 |
| mov | 87 | 30 | 30 |
| add / mul / mad | 26 / 72 / 16 | 45 / 80 / 17 | 45 / 80 / 17 |
| shl + or (mostly scalar 64-bit address arithmetic) | 17 + 10 | 29 + 22 | 29 + 22 |
| sel | 23 | 14 | 14 |
| math.exp | 10 | 9 | 9 |
| sync (scoreboard waits) | 17 | 22 | 25 |
| spills / numGRF | 0 / 256 | 0 / 256 | 0 / 256 (NB=24: 21 spills) |
So 57 movs (the row-max gathers and the lane->row broadcasts) disappear, but the instruction count only falls 336 -> 326 because adds (+19: vertical max/sum trees, per-lane sum), shl/or (+24: address arithmetic for 24 smaller 256 B tile loads), sync (+5) and mul (+8) grow. DPAS count, load count and Oacc size are unchanged (confirmed in the generated code, not assumed). Loaded bytes per block unchanged by construction (K 8x256 B, V^T 16x256 B).
**Accuracy (10 real q/k/v: steps 0/1 x blocks 2,10,25,40,48, S=15491, vs torch SDPA on 128 rows; bench/fat_acc.py):** relL2 FAT = FAI2 to 5 digits at every point (0.00535 … 0.01121), FAT-vs-FAI2 whole-output relL2 0.93e-4 … 1.12e-4, 99.82–99.93 % of the bf16 outputs bit-equal, no non-finite. (Only l's fp32 summation order differs.)
**Time, pack + attention, S=15491 H=56, kernel-only worker (bench/fat_worker.py), single-shot 5-call mean:** FAI2 115.6 (as_worker, incl. pack) ; FAT NB=12 102.95 (attn 91.6 + pack 4.8), NB=8 105.3, NB=6 110.2, NB=4 114.9.
**Sustained (250 back-to-back calls incl. pack, same card, alternating x3, bench/sust_worker.py; clock = act_freq sampled every 50 ms over the 2nd half, power = energy1 delta / time):**
| | first5 | last20 | mean | act_freq | pkg power |
|---|---|---|---|---|---|
| FAI2 libxfa10 | 117.5 / 117.9 / 118.1 | 120.4 / 120.6 / 120.8 | 120.0 / 120.5 / 120.6 | 2108 / 2094 / 2089 MHz | 120.1 W (cap 120 W) |
| FAT NB=12 | 99.9 / 100.3 / 100.5 | 106.9 / 109.4 / 109.4 | 106.8 / 108.1 / 109.0 | 1836 / 1802 / 1792 MHz | 120.3 W |
=> −11.5…−13.7 ms per call (−9.6…−11.4 %) at the cap even though the clock is ~15 % lower (FAT does more useful work per clock; first5 -> last20 grows 6.9-9 ms vs 2.9-3.0 for FAI2). The ratio single-shot/sustained is not carried over from the prefetch experiment: here −12.7 (single) vs −12…−14 (sustained).

### FAT in production (card1 0000:08:00.0, 120 W; config E6+F1+HQ2+F1-DPAS, sparse.cfg {"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1],"NB":4}, seed 6, XFA_LP_ALIGN=32; server restarted per library; run0 = warm-up discarded)
Enabled only by server env `XFAT_LIB=$REPO/xfa/libfat.so XFAT_NB=12` (xfa_attn.py gate; unset = old FAI2 path unchanged; deployed copy in /data/xepiflow/ComfyUI/custom_nodes/xfa_attn.py).
| block | [denoise] s (runs 1-3) | hash |
|---|---|---|
| FAT A1 | 25.07 / 25.25 / 25.26 | 64c56a2b |
| FAI2 B1 | 26.03 / 26.37 / 26.39 | 5b341e45 |
| FAT A2 | 24.93 / 25.25 / 25.24 | 64c56a2b |
| FAI2 B2 | 25.99 / 26.39 / 26.35 | 5b341e45 |
=> mean FAT 25.17 s vs FAI2 26.25 s: **−1.09 s (−4.1 %)** at 120 W; 0 xfa errors; libfat.so mapped in the server (preflight); the hash differs from FAI2 (different fp32 l-sum order) and is deterministic (64c56a2b in 8/8 runs). Expected from sustained kernel numbers: 98 calls x ~12 ms = ~1.2 s; observed 1.09 s.
**Quality gate v2 (pre-registered rule unchanged: PASS iff mean over seeds of [LPIPS(approx,dense_a) − LPIPS(XGOFF,dense_a)] ≤ 0.02), seeds 6-9, preflight run proved libfat.so mapped and hash ≠ FAI2:** E6_FAT12 per-seed [−0.016, +0.025, −0.007, +0.007], **mean +0.0023 (SE 0.009), dPSNR −0.3 dB → PASS (n=4)**; same-seed reference E6_F1HQ2on (FAI2) mean −0.0123 (SE 0.005). Gate denoise times 25.24/25.28/25.25/25.31 s. Caveats: n=4 not 8; the equivalence floor itself is large (LPIPS 0.154, 23.3 dB) because tiny numeric changes are amplified by the 2-step sampler; the kernel-level change is 1e-4 relL2 vs FAI2.
Restore point: production env without XFAT_LIB reproduces the previous quality-passing FAI2 configuration (hash 5b341e45).

## 2026-12-13 — FAT adopted as the new baseline; card0/200 W comparison; address (A) and write-back (B) experiments
**Adopted configuration (recorded)** — library xfa/libfat.so md5(12) 8b630c36efe0 (xfa/libfat.so.build.json); build: `icpx -fsycl -O2 -std=c++20 -fPIC -shared -fsycl-targets=spir64_gen -Xsycl-target-backend=spir64_gen "-device bmg -options -ze-opt-large-register-file" xfa/fat_lib.cpp -o xfa/libfat.so` (no -D macros, LWG=8, NB passed at run time); tested env `XFAT_LIB=/home/shi3z/xepiflow/xfa/libfat.so XFAT_NB=12` on top of the usual server env (XFA_LIB=libxfa10.so, XFA_LP_ALIGN=32, XG_LIB=libxg.so, XF1_LIB=XHQ_LIB=libf1v2.so, XPU_INT8=1, SPARSE_ATTN=1, MLP_CHUNK=4096, MLP_CHUNK_RT=1, F1_BLOCK=1, --cache-none). restart.sh now defaults to FAT (prints the chosen path). **Switch back: `XFAT_OFF=1 ./restart.sh`** (unsets XFAT_LIB; previous FAI2 path, hash 5b341e45).
**card0 (0000:03:00.0, 200 W cap) alternating, same seed 6 / config / measurement window ([denoise] first predict_noise -> end of sample, weights on device), server restarted per block, run0 = warm-up discarded; independent health check ALL PASS before, kchk clean after:**
| block | [denoise] s | hash |
|---|---|---|
| FAT 1 | 20.74 / 20.60 / 20.61 | 64c56a2b |
| FAI2 1 | 22.74 / 22.74 / 22.78 | 5b341e45 |
| FAT 2 | 20.62 / 20.41 / 20.60 | 64c56a2b |
| FAI2 2 | 22.69 / 22.69 / 22.72 | 5b341e45 |
=> **new card0/200 W baseline: 20.60 s (FAT, n=6, 20.41-20.74)**; old FAI2 measured the same day 22.73 s (n=6) => −2.13 s (−9.4 %). The earlier 23.0 s record is NOT used as a base (different day; the same FAI2 configuration measures 22.73 s now). The 120 W gain (−1.09 s) is not subtracted from anything: at 200 W the gain is larger (−2.13 s). Hashes equal those on card1 (deterministic across cards).
**A. in-loop address arithmetic (NB=12 fixed), loop body ISA, card1/120 W sustained 250 calls, alternating x3 (outputs bit-identical to the baseline FAT in all variants):**
| variant | loop instr | shl+or | add | sync | first5 / last20 / mean ms |
|---|---|---|---|---|---|
| FAT base (gated) | 326 | 51 | 45 | 22 | 99.8-100.6 / 107.0-109.5 / 106.8-109.2 |
| A2 per-block base pointers (kc,kn,vc,vn + constant offsets) | 263 | 6 | 24 | 20 | **117.3-117.4 / 117.9-119.8 / 117.9-119.6 (slower, +10 %)** |
| A3 32-bit element offsets (`kp + (kb*512+i*64)`) | 254 | 8 | 24 | 14 | 98.2-98.6 / 108.1-109.3 / 107.7-108.6 |
Source of the added shl/or: the 64-bit `size_t(kb*8+i)*64` index multiplications of each of the 24 tile loads (plus the clamped next-block index select for the last NB-1 tiles). A2 removes 63 instructions yet is 10 % slower: the generated order changes (loads clumped before the first DPAS instead of interleaved; pattern recorded), i.e. the scheduler matters more than the instruction count. A3 removes 72 instructions, keeps the interleaving, and gains only 0.1-0.9 ms per call (first5 -1.9 ms, last20 -0.1…-0.3 ms; same sign in 3/3 pairs) ≈ ≤0.1 s over 98 calls — below E2E resolution; **not integrated** (kept as `-DADDR3`, bit-identical). The instruction-count lever is therefore small: the scalar address arithmetic was not on the critical path.
**B. output write-back, same method:** timing-only ablation NOSTORE (no output scatters, one reduced scatter kept): mean 106.7/106.7/107.0 vs base 106.8/107.2/109.0 → the whole scatter epilogue costs ≤ ~0.1-2 ms (≤ 2 %), so B can win at most that. Implemented SLM transpose + 16 contiguous 256 B block stores (`-DSLMST`, with workgroup barrier, 32 KB SLM): loop unchanged (254), kernel +160 instr, 64 global scatters → 16 block stores + 64 SLM scatters + 16 SLM loads, 0 spills, GRF 256; output bit-identical; **time +10 ms (last20 117.5-118.3 vs 107.9-109.2 for A3)**. Not adopted. (Cause not isolated: candidates are the 32 KB/workgroup SLM allocation limiting residency and the end-of-thread barrier; neither was separately measured.)
**Timing regions of the "102.95 ms" line (bench/fat_worker.py):** `torch.xpu.synchronize(); t0; 5 consecutive calls of one function; synchronize` → mean per call, host wall clock around enqueue+execution. Three SEPARATE loops: pack only (4.82 ms), attention kernel only (91.55 ms), then pack+attention together (102.95 ms), each after the previous one (the first call of pack+attn was a warm-up before all three). Hence pack + attn (96.4) ≠ total (102.95): the three loops run at different clock/power states (the combined loop comes last, after ~10 more back-to-back kernel calls at the 120 W cap); the combined number is the one comparable to FAI2's 115.6 (as_worker: one warm-up, 5 calls of pack+attn). The sustained benchmark (250 calls) reports pack+attn per call; its first5 (99.9-100.5 ms) is the closest to a cold single-shot, last20 (106.9-109.4 ms) the power-capped steady state.
**Same-seed quality scores, old (E6_F1HQ2on, FAI2) vs FAT (E6_FAT12), gate v2 definition (LPIPS vs dense_a, minus the equivalence floor LPIPS(XGOFF,dense_a)), 8 frames, alexnet-LPIPS:**
| seed | floor | old−floor | FAT−floor | FAT−old | LPIPS(old,FAT) direct |
|---|---|---|---|---|---|
| 6 | 0.1584 | −0.0109 | −0.0164 | −0.0055 | 0.1531 |
| 7 | 0.1471 | −0.0140 | +0.0254 | +0.0394 | 0.1541 |
| 8 | 0.2469 | −0.0239 | −0.0067 | +0.0172 | 0.2834 |
| 9 | 0.1241 | −0.0004 | +0.0071 | +0.0075 | 0.1430 |
| mean | 0.1691 | −0.0123 | +0.0023 | **+0.0146 (paired SE 0.0095)** | 0.1834 |
FAT is on average 0.0146 LPIPS worse than the old path on these 4 seeds (not significant: SE 0.0095, n=4; seed 7 alone +0.039), but both are far from the gate limit (+0.02 vs floor) and the direct old-vs-FAT LPIPS (0.14-0.28) is of the size of the equivalence floor (0.12-0.25), i.e. the difference is within the chaotic spread produced by ~1e-4 numeric changes. Gate rule unchanged; n=4 only.

## 2026-12-13 (later) — next attention proposal on the FAT baseline: PIPE (in-thread QK/softmax software pipeline), SLM-allocation probe, LWG; card1 0000:08:00.0, 120 W kernel-only (fat_worker.py). No 200 W run: nothing passed the kernel stage, so nothing was taken to E2E.
Baseline for speed = FAT card0/200 W 20.60 s (E2E, n=6); card1/120 W 25.2 s. Quality gate v2 reference/floor/threshold unchanged; no gate run (no candidate adopted). A 200 W time breakdown does not exist: the only trace is card1/120 W (attention incl. pack 48 % of busy time); at 200 W only the E2E totals (20.60 / 22.73 s) are measured.
**PIPE (-DPIPE, NB=8; xfa/fat_lib.cpp)**: QK of block kb+1 issued before softmax of block kb (S double-buffered by 2x unroll; nkb even needs Lp%32). Intended to remove: the in-thread serial chain QK-dpas -> softmax -> PV-dpas (4 threads/EU at 256 GRF). Output bit-identical to FAT NB=12 (relL2 vs SDPA 0.00752 both). ISA (loop = 2 blocks): 643 instr (321.5/block vs 326), dpas 48, mov 52 (26/block vs 30), 0 spills at NB=8; NB=12 spills (46 stores). Time attn+pack: NB=8 111.9 ms vs FAT NB=12 105.8 (same session; attn 103.45 vs 94.57); NB=6 116.2; NB=4 115.3; NB=12 210.6 (spill). => slower in every NB; not adopted. Cause not isolated (candidates: shallower load ring NB=8 loses ~2.3 ms already without PIPE; load clumping in the generated order).
**SLM-allocation probe (-DSLMINIT=bytes: slm_init only, never used, normal global epilogue; zeinfo slm_size confirmed 32768/16384)**: attn 91.7 (no SLM) / 93.25 (16 KB) / 94.9 (32 KB) ms (32 KB repeated 94.92/94.82). => SLM allocation alone costs ~3.2 ms at 32 KB (~1.6 ms at 16 KB); of the +10 ms of SLMST about 3 ms is the allocation, the remaining ~7 ms is the SLM scatter + barrier + block loads (not separated further).
**LWG** (work-group size, no code change): 4: 93.6, 8 (production): 91.7, 16: 91.2 ms attn (x2 each). 16 saves ~0.5 ms = ~0.05 s per 98 calls: below E2E resolution, not adopted.
