card1 (0000:08:00.0) 120 W, real q/k/v s0_b10, kernel-level relL2 gate <0.02 (video gate separate)

| rank | family | cfg | ms | relL2 |
|---|---|---|---|---|
| 1 | FAI8(M=2,fp16 Oacc) | G2 NB4 | 105.0 | 0.00936 |
| 2 | FAI8(M=2,fp16 Oacc) | G2 NB3 | 110.0 | 0.00936 |
| 3 | FAI2 | G2 NB3 | 113.9 | 0.00752 |
| 4 | Split-KV | G2 NB4 KS4 | 114.7 | 0.00752 |
| 5 | FAI2 | G2 NB4 | 115.2 | 0.00752 |
| 6 | Split-KV | G2 NB4 KS2 | 115.5 | 0.00752 |
| 7 | Split-KV | G2 NB4 KS1 | 116.0 | 0.00752 |
| 8 | Split-KV | G2 NB4 KS12 | 161.8 | 0.00752 |
| 9 | GEMM-style A | RT2 KS12 G2 NB2=4 HC8 | 242.7 | 0.00752 |
| 10 | K/V-centric | G1 NQ1 SLM | 300.3 | 0.00752 |
| 11 | K/V-centric | G1 NQ3 SLM | 436.8 | 0.00752 |
| 12 | K/V-centric | G1 NQ2 SLM | 466.2 | 0.00752 |
| 13 | K/V-centric | G2 NQ1 SLM | 518.1 | 0.00752 |
| 14 | K/V-centric | G1 NQ2 global | 557.1 | 0.00752 |
| 15 | K/V-centric | G1 NQ3 global | 588.1 | 0.00752 |
