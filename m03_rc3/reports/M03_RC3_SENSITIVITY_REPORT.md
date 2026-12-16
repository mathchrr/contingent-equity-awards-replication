# M-03-RC3 sensitivity report (baseline, twelve tranches eligible): valuation conventions, live and non-live thresholds

**Generated** by `m03_rc3/note/make_m03_tables.py` from `m03_rc3/models/m03_core.py`. Do not edit by hand.

- Model inputs: `models/exchange_consideration.py`, sha256 `2bfdd1641e094b381a3494090559d98e4eee9ac68305f67aa4030ce77aa8ea4c`, imported read-only.
- M-03 module: `m03_rc3/models/m03_core.py`, sha256 `9546519d5b04df5b100c4e457f51ad3236eb808a5428b64b6c07e285e533b25b`.
- All values are pre-tax and exact fractions, rounded only for display. Nothing here is a forecast. The ratio r, the combined value V, the last close c and the earlier achievements a are free parameters.
- Baseline: all twelve tranches can be earned on the price test (Assumption 1(vii) of the RC3 note: the CEO Succession Framework condition on tranches 11 and 12 is met or does not apply). The ten-tranche sensitivity is in `m03_rc3/reports/M03_RC2_ELIGIBILITY_SENSITIVITY.md`.

## 1. The four conventions for "value received"

The award agreement tests "the per Share value of any other consideration" received by Tesla's shareholders. It states no rule for valuing shares received and leaves the assessment to the Administrator (R9-RPC2 §4, *Valuing the consideration*, tagged CF). The note therefore treats the valuation rule as an explicit assumption and shows each alternative.

| # | Convention | Feedback from the award's own issuance? | Consistent count | Band with no consistent count? | What the model can say |
|---|---|---|---|---|---|
| (i) | Realised post-closing value, P(n) = A_n/B_n | Yes | At most one (Prop. 3) | Yes, at each live threshold; width s(P_k − o) (Prop. 4) | Everything in Section 5 of the note |
| (ii) | Parent price fixed before the count (pre-deal close or signing price): value = r·p_pre | No | Exactly one: count(max(c, r·p_pre)) ∨ a | No | The count is unique; the realised P(n) may differ from the measured value |
| (iii) | Average over a window that ends before certification | No, if the window prices are treated as given | Exactly one, as (ii) | No, under that treatment | If prices in the window anticipate the count, the feedback returns in expectations; the static model does not treat that case |
| (iv) | Administrator determination by a method not stated | Not represented | Not represented | Not represented | Outside the model (the code raises `OutsideModel`) |
| — | Any convention, threshold not live (c ≥ P_k or k ≤ a) | — | Threshold k counted whatever the value | No band at k | No step and no interval at k (Prop. 2) |

## 2. Convention (i) against convention (ii) at the lower edge of the first band

At V = V_lo of the first band, P(0) equals P_1 exactly. Under (i) neither count is consistent. Under (ii), with the parent price measured before any award share is issued (p_pre = P(0)/r, one admissible pre-count price), the count is 1. The realised value per share after counting is then below P_1 by s(P_1 − o)/B_1.

| λ | r | V_lo ($tn) | V_hi ($tn) | width ($bn) | width / V_lo | P_1 − P(1) at V_lo ($) | count (i) | count (ii) |
|---|---|---|---|---|---|---|---|---|
| 20% | 0.9608 | 8.9279 | 8.9340 | 6.07 | 0.068% | 0.3433 | none | 1 |
| 40% | 2.5621 | 4.4640 | 4.4700 | 6.07 | 0.136% | 0.6853 | none | 1 |
| 60% | 5.7647 | 2.9760 | 2.9821 | 6.07 | 0.204% | 1.0259 | none | 1 |

**Scale.** The band is 0.07–0.20% of the combined value across λ = 20–60%. By comparison, TON618 (23 Oct 2026, pp. 10 and 14, read as rendered images in M-02) reports that the first-tranche line is met at about a 36% premium when the test is applied at SpaceX's pre-deal price. If SpaceX's price absorbs the premium (net value), TON618 puts the premium needed at about 85%. Those are TON618's figures, on its basis. They are not recomputed here. The comparison shows only that the timing convention (whether the measured price absorbs the premium) moves the threshold by far more than the award's own issuance feedback, which is what the band measures.

## 3. Live and non-live thresholds (λ = 40%, offset applied, restricted shares as shares)

| Case | Live thresholds | Bands (k: V_lo–V_hi, $tn) |
|---|---|---|
| c = 0, a = 0 | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] | 1: 4.4640–4.4700; 2: 5.5905–5.6010; 3: 6.7260–6.7410 … |
| c = P_1 (last close meets the first milestone) | [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] | 2: 5.5905–5.6010; 3: 6.7260–6.7410; 4: 7.8704–7.8898 … |
| c = P_1 + $1 | [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] | 2: 5.5905–5.6010; 3: 6.7260–6.7410; 4: 7.8704–7.8898 … |
| a = 3 (three milestones achieved earlier) | [4, 5, 6, 7, 8, 9, 10, 11, 12] | 4: 7.8704–7.8898; 5: 9.0237–9.0476; 6: 10.1860–10.2144 … |
| c between P_3 and P_4 | [4, 5, 6, 7, 8, 9, 10, 11, 12] | 4: 7.8704–7.8898; 5: 9.0237–9.0476; 6: 10.1860–10.2144 … |
| c = P_12 | none | none: a count is always consistent |
| a = 12 | none | none: a count is always consistent |

## 4. Step and interval at the first threshold under the conventions for d_S

| Basis | d_S | m_0 (cents per $) | n* | J_1 ($bn) | w_1 ($) |
|---|---|---|---|---|---|
| restricted and options as fixed claims (baseline) | 38.88% | -19.05 | 31.15 | 3.71 | 5.52 |
| restricted counted as shares | 44.75% | -24.92 | 45.08 | 3.35 | 3.81 |
| restricted and options as shares | 46.14% | -26.31 | 48.82 | 3.27 | 3.52 |
| baseline, offset not applied | 38.88% | -19.05 | 31.15 | 10.92 | 16.24 |

Largest ratio of w_k to the distance to the next lower threshold, over all k and the six bases: 0.587. The interval therefore always lies inside the region in which k − 1 tranches count.

Fixed-ratio incidence of counting the first tranche, at the lowest V at which it is consistent, λ = 20–60%:
- executive +$3.66–4.26 bn, Tesla outside holders −$0.97–2.92 bn (restricted priced as shares);
- executive +$3.96–4.43 bn, Tesla outside holders −$1.05–3.04 bn (restricted held as fixed claims).

## 5. Contract-reading sensitivities that change the inputs

- **Offset not applied at a Change in Control:** J_1 $10.92 bn, w_1 $16.24, band width $17.87 bn.
- **Award shares not counted as outstanding:** P_1 = $566.75. At a given P, s(P_1 − o) = $8.22 bn and J_1 = $5.02 bn. The fixed-ratio results would also need the share count used in the test under that reading, which the agreement does not state. They are not recomputed.
- **Administrator determination:** outside the model.

_Generated 2026-12-06T23:03:08Z._
