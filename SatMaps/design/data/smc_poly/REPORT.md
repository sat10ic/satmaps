# SMC / Wyckoff / Fib polymorphic study: REPORT

Window 2024-10-28 to 2026-10-30; holdout from 2026-07-01.
Delivery coverage: {'finite': 1122687, 'total': 1229503, 'pct': 0.9131}. Delivery used for deliv_spike: True.

## Per family (primary exit)

| family | exit | raw | fresh | filled | not_filled | invalidated | pending | scored N | mean net R | paired N | mean baseline R | mean delta | delta 95% CI | win rate | holdout N | holdout mean R | missing twins |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F1_SWEEP_RECLAIM | hold5 | 4593 | 4500 | 2017 | 2464 | 0 | 19 | 2009 | -0.2258 | 1999 | -0.1728 | -0.0497 | [-0.122, 0.023] | 0.351 | 400 | -0.2688 | 10 |
| F2_FVG_RETRACE | tp1_be | 6632 | 5918 | 3714 | 2127 | 0 | 77 | 3703 | -0.2559 | 3684 | -0.3105 | 0.0535 | [-0.041, 0.152] | 0.270 | 686 | -0.3202 | 19 |
| F3_UNICORN | tp1_be | 121 | 121 | 61 | 56 | 0 | 4 | 60 | -0.1020 | 60 | 0.2541 | -0.3561 | [-0.682, -0.073] | 0.567 | 9 | -0.6124 | 0 |
| F4_ORDER_BLOCK_RETEST | tp1_be | 4552 | 4407 | 1306 | 3054 | 2 | 45 | 1303 | -0.4306 | 1257 | -0.4420 | 0.0145 | [-0.168, 0.206] | 0.145 | 278 | -0.4920 | 46 |
| F5_SOS_BAR | hold5 | 10387 | 8707 | 5488 | 3213 | 0 | 6 | 5410 | -0.0972 | 5390 | -0.1098 | 0.0136 | [-0.015, 0.043] | 0.423 | 967 | -0.1379 | 20 |
| F6_SECTOR_DIVERGENCE_LEADER | hold5 | 27778 | 8913 | 4263 | 4636 | 0 | 14 | 4229 | -0.1235 | 4209 | -0.1245 | 0.0022 | [-0.042, 0.05] | 0.392 | 930 | -0.2670 | 20 |

## Primary-exit FDR grid

| family | cell | N | mean R | CI | q | holdout R | status |
|---|---|---|---|---|---|---|---|
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rank_tier=clean_top_tier | 3251 | -0.0820 | [-0.171, 0.023] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rank_tier=clean_top_tier | 4367 | -0.0893 | [-0.139, -0.037] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=normal | 3169 | -0.0808 | [-0.172, 0.022] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=normal | 4256 | -0.0974 | [-0.145, -0.049] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB | 4182 | -0.0901 | [-0.139, -0.036] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / quant_trend=other | 2882 | -0.0874 | [-0.19, 0.022] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / quant_trend=other | 3878 | -0.0934 | [-0.146, -0.04] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / fno=cash | 3068 | -0.0931 | [-0.144, -0.041] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / fno=cash | 2164 | -0.0994 | [-0.196, 0.004] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / rsi2_band=normal | 2959 | -0.2628 | [-0.365, -0.17] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / rank_tier=clean_top_tier | 2959 | -0.2628 | [-0.365, -0.17] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 | 2892 | -0.0828 | [-0.138, -0.024] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST | 1521 | -0.1086 | [-0.189, -0.032] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=10to50cr | 2579 | -0.1026 | [-0.154, -0.046] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / quant_trend=other | 2657 | -0.2832 | [-0.393, -0.181] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=10to50cr | 1770 | -0.1179 | [-0.216, -0.027] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / ddr20=resilient | 1869 | -0.0462 | [-0.134, 0.055] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 | 1844 | -0.0741 | [-0.196, 0.064] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=NORMAL | 2420 | -0.1332 | [-0.187, -0.078] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / ddr20=resilient | 2376 | -0.0765 | [-0.126, -0.02] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rank_tier=clean_top_tier | 1593 | -0.2172 | [-0.367, -0.057] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / rsi2_band=normal | 970 | -0.4018 | [-0.561, -0.22] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / rank_tier=clean_top_tier | 970 | -0.4018 | [-0.561, -0.22] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / quant_trend=other | 1538 | -0.2227 | [-0.372, -0.049] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=NORMAL | 1522 | -0.1680 | [-0.261, -0.079] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST | 2227 | -0.2894 | [-0.39, -0.181] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / fno=cash | 2013 | -0.2730 | [-0.388, -0.161] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / ddr20=weak | 1991 | -0.1046 | [-0.165, -0.043] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / ddr20=weak | 1382 | -0.1303 | [-0.236, -0.005] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 | 1891 | -0.2568 | [-0.379, -0.124] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / quant_trend=other | 872 | -0.4083 | [-0.583, -0.229] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=ge50cr | 1481 | -0.0390 | [-0.148, 0.083] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING | 1558 | -0.1675 | [-0.238, -0.104] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no | 1331 | -0.2163 | [-0.379, -0.058] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 | 1314 | -0.2258 | [-0.375, -0.071] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP | 1281 | -0.0010 | [-0.103, 0.088] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=NORMAL | 1765 | -0.3160 | [-0.442, -0.191] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=ge50cr | 1788 | -0.0701 | [-0.126, -0.008] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB | 723 | -0.4423 | [-0.61, -0.271] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / sector_state=leading | 1755 | -0.0985 | [-0.164, -0.034] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP | 1869 | -0.0253 | [-0.114, 0.07] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=10to50cr | 1647 | -0.3108 | [-0.422, -0.195] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING | 925 | -0.2341 | [-0.334, -0.132] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / ddr20=resilient | 1553 | -0.1562 | [-0.273, -0.04] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / fno=cash | 1054 | -0.2841 | [-0.444, -0.117] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / fno=cash | 663 | -0.4956 | [-0.695, -0.288] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / sector_state=leading | 1186 | -0.0480 | [-0.16, 0.075] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / sector_state=neutral | 1051 | -0.1076 | [-0.197, -0.021] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / sector_state=lagging | 998 | -0.0891 | [-0.206, 0.042] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=RECOVERY | 1134 | 0.0069 | [-0.115, 0.113] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST | 768 | -0.2751 | [-0.427, -0.119] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / ddr20=weak | 981 | -0.2163 | [-0.39, -0.038] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 | 617 | -0.4477 | [-0.655, -0.229] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / ddr20=weak | 1406 | -0.3805 | [-0.521, -0.247] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=ge50cr | 1312 | -0.2026 | [-0.349, -0.067] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=NORMAL | 598 | -0.4201 | [-0.636, -0.192] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING | 828 | -0.2932 | [-0.452, -0.114] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / fno=fno | 1087 | -0.0473 | [-0.153, 0.085] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=10to50cr | 903 | -0.2958 | [-0.468, -0.122] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / ddr20=resilient | 587 | -0.2141 | [-0.457, 0.05] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP | 1196 | -0.2911 | [-0.461, -0.105] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / sector_state=neutral | 1251 | -0.0762 | [-0.138, -0.011] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=10to50cr | 562 | -0.6621 | [-0.859, -0.462] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB | 1460 | -0.0444 | [-0.181, 0.122] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 | 877 | -0.1232 | [-0.203, -0.037] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / sector_state=leading | 1203 | -0.2450 | [-0.369, -0.107] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=normal | 954 | -0.1900 | [-0.335, -0.049] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / fno=fno | 1299 | -0.0802 | [-0.138, -0.014] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=RECOVERY | 1162 | -0.0383 | [-0.131, 0.052] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED | 1045 | -0.0465 | [-0.3, 0.231] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / sector_state=lagging | 1026 | -0.0805 | [-0.145, -0.016] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=washout_lt10 | 639 | -0.2577 | [-0.444, -0.064] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING | 1043 | -0.3234 | [-0.43, -0.213] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP | 374 | -0.5554 | [-0.807, -0.276] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 | 1008 | -0.0970 | [-0.162, -0.035] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=RECOVERY | 928 | -0.1475 | [-0.311, 0.043] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=ge50cr | 408 | -0.0432 | [-0.328, 0.273] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / sector_state=leading | 420 | -0.4882 | [-0.711, -0.234] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / fno=fno | 946 | -0.2412 | [-0.397, -0.083] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=ge50cr | 690 | -0.1143 | [-0.283, 0.056] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / ddr20=weak | 383 | -0.6894 | [-0.896, -0.473] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=NORMAL | 555 | -0.2987 | [-0.469, -0.14] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / sector_state=neutral | 852 | -0.2245 | [-0.393, -0.059] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB | 692 | -0.1724 | [-0.333, -0.001] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / ddr20=resilient | 612 | -0.2186 | [-0.361, -0.081] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED | 940 | -0.0869 | [-0.179, -0.001] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / sector_state=lagging | 527 | -0.2440 | [-0.392, -0.086] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING | 372 | -0.2388 | [-0.506, 0.065] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 | 530 | -0.0413 | [-0.147, 0.052] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=STRIKE | 461 | 0.0805 | [-0.326, 0.577] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / fno=fno | 539 | -0.0864 | [-0.254, 0.064] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 | 703 | -0.2547 | [-0.403, -0.093] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / sector_state=lagging | 663 | -0.3998 | [-0.541, -0.271] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / fno=fno | 307 | -0.1992 | [-0.507, 0.175] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / sector_state=neutral | 451 | -0.1291 | [-0.312, 0.062] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / sector_state=leading | 482 | -0.2447 | [-0.434, -0.053] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=RECOVERY | 280 | -0.4863 | [-0.753, -0.176] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / sector_state=neutral | 272 | -0.4002 | [-0.689, -0.071] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED | 720 | -0.1280 | [-0.344, 0.077] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=FLUSH | 480 | -0.2178 | [-0.579, 0.16] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=RECOVERY | 374 | -0.2340 | [-0.446, -0.038] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / quant_trend=smooth_fip_clenow | 369 | -0.0393 | [-0.145, 0.069] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 | 239 | -0.3112 | [-0.638, 0.034] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP | 408 | -0.1749 | [-0.484, 0.132] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB | 626 | -0.1346 | [-0.341, 0.079] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / quant_trend=smooth_fip_clenow | 489 | -0.0564 | [-0.142, 0.026] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / sector_state=lagging | 199 | -0.3792 | [-0.774, 0.04] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST | 241 | -0.3169 | [-0.682, 0.096] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=STRIKE | 409 | -0.0137 | [-0.17, 0.142] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED | 224 | -0.4159 | [-0.769, -0.045] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 | 467 | -0.1132 | [-0.2, -0.026] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET | 270 | -0.1353 | [-0.308, 0.059] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes | 252 | -0.2106 | [-0.397, -0.033] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED | 357 | -0.0894 | [-0.444, 0.247] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / quant_trend=smooth_fip_clenow | 302 | -0.0837 | [-0.322, 0.17] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 | 365 | -0.3094 | [-0.487, -0.118] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=FLUSH | 376 | -0.0463 | [-0.367, 0.193] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 | 232 | -0.1658 | [-0.389, 0.049] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET | 199 | -0.2538 | [-0.463, -0.039] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST | 179 | -0.0790 | [-0.196, 0.05] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / quant_trend=smooth_fip_clenow | 98 | -0.3439 | [-0.823, 0.24] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 | 114 | -0.3431 | [-0.803, 0.238] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=FLUSH | 134 | -0.4159 | [-0.689, -0.061] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=STRIKE | 205 | -0.2082 | [-0.463, 0.053] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=STRIKE | 184 | 0.0646 | [-0.424, 0.456] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=washout_lt10 | 82 | -0.1276 | [-0.4, 0.147] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=STRIKE | 61 | 0.1365 | [-0.56, 0.74] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=washout_lt10 | 111 | 0.2219 | [-0.16, 0.408] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / quant_trend=smooth_fip_clenow | 55 | -0.0630 | [-0.354, 0.241] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 | 47 | -0.2304 | [-0.549, 0.067] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / rsi2_band=normal | 49 | -0.0361 | [-0.256, 0.183] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / rank_tier=clean_top_tier | 49 | -0.0361 | [-0.256, 0.183] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / quant_trend=other | 47 | -0.0433 | [-0.279, 0.195] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=FLUSH | 61 | -0.6632 | [-1.058, -0.253] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / confluence=le1 | 45 | -0.0084 | [-0.236, 0.223] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=FLUSH | 31 | -0.3442 | [-1.165, 0.741] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / fno=cash | 30 | 0.0056 | [-0.27, 0.278] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / footprint_cls=ACCUM_ABSORB | 25 | -0.1220 | [-0.437, 0.227] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=QUIET | 40 | -0.3470 | [-0.779, 0.144] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / liquidity=10to50cr | 26 | 0.0986 | [-0.17, 0.365] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / ddr20=resilient | 25 | 0.0253 | [-0.253, 0.309] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP | 26 | 0.1314 | [-0.117, 0.382] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / ddr20=weak | 24 | -0.1000 | [-0.455, 0.248] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / liquidity=ge50cr | 23 | -0.1884 | [-0.555, 0.174] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / regime=NORMAL | 20 | -0.0984 | [-0.441, 0.223] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / regime=RECOVERY | 25 | 0.0159 | [-0.304, 0.345] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / footprint_cls=CHURN_DIST | 23 | 0.0529 | [-0.248, 0.36] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / sector_state=leading | 20 | 0.0227 | [-0.316, 0.359] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / fno=fno | 19 | -0.1019 | [-0.499, 0.298] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=TRENDING | 14 | -0.2754 | [-0.71, 0.176] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / sector_state=lagging | 17 | -0.1480 | [-0.547, 0.236] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / sector_state=neutral | 7 | 0.0359 | [-0.595, 0.597] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=QUIET | 6 | 0.1514 | [-0.552, 0.773] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=10to50cr / rsi2_band=normal | 2523 | -0.1090 | [-0.157, -0.057] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / liquidity=10to50cr | 2466 | -0.1043 | [-0.157, -0.051] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=10to50cr / rsi2_band=normal | 1729 | -0.1200 | [-0.22, -0.017] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=NORMAL / rsi2_band=normal | 2401 | -0.1336 | [-0.189, -0.079] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / regime=NORMAL | 2310 | -0.1319 | [-0.188, -0.078] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=NORMAL / rsi2_band=normal | 1482 | -0.1664 | [-0.256, -0.079] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=ge50cr / rsi2_band=normal | 1440 | -0.0337 | [-0.143, 0.092] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / rsi2_band=normal | 1519 | -0.1729 | [-0.243, -0.11] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / liquidity=10to50cr | 1706 | -0.1052 | [-0.17, -0.044] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=NORMAL / rsi2_band=normal | 1765 | -0.3160 | [-0.442, -0.191] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / footprint_cls=ACCUM_ABSORB | 1483 | -0.1700 | [-0.24, -0.108] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=normal / sector_state=leading | 1727 | -0.1037 | [-0.168, -0.042] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / rsi2_band=normal | 1254 | 0.0011 | [-0.1, 0.094] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / rsi2_band=normal | 1818 | -0.0384 | [-0.118, 0.042] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=ge50cr / rsi2_band=normal | 1733 | -0.0806 | [-0.135, -0.025] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / liquidity=10to50cr | 859 | -0.1282 | [-0.213, -0.039] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=10to50cr / rsi2_band=normal | 1647 | -0.3108 | [-0.422, -0.195] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / liquidity=ge50cr | 1716 | -0.0696 | [-0.125, -0.009] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / sector_state=leading | 1681 | -0.0971 | [-0.158, -0.032] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / footprint_cls=ACCUM_ABSORB | 1797 | -0.0272 | [-0.123, 0.062] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / rsi2_band=normal | 891 | -0.2396 | [-0.337, -0.139] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=normal / sector_state=leading | 1161 | -0.0510 | [-0.167, 0.094] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / sector_state=leading | 617 | -0.1450 | [-0.225, -0.062] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / regime=NORMAL | 1451 | -0.1319 | [-0.188, -0.078] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=normal / sector_state=neutral | 1022 | -0.0998 | [-0.19, -0.008] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / liquidity=10to50cr | 995 | -0.1100 | [-0.235, 0.034] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=normal / sector_state=lagging | 970 | -0.0899 | [-0.211, 0.046] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=RECOVERY / rsi2_band=normal | 1113 | 0.0029 | [-0.118, 0.11] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=ge50cr / rsi2_band=normal | 1312 | -0.2026 | [-0.349, -0.067] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / regime=NORMAL | 725 | -0.1775 | [-0.279, -0.081] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=NORMAL / rsi2_band=normal | 598 | -0.4201 | [-0.636, -0.192] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / sector_state=leading | 766 | -0.0644 | [-0.171, 0.05] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / confluence=le1 | 1055 | -0.1548 | [-0.232, -0.089] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / rsi2_band=normal | 1196 | -0.2911 | [-0.461, -0.105] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / sector_state=lagging | 461 | -0.0387 | [-0.162, 0.067] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=10to50cr / rsi2_band=normal | 562 | -0.6621 | [-0.859, -0.462] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=normal / sector_state=neutral | 1218 | -0.0834 | [-0.142, -0.025] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / sector_state=leading | 399 | -0.2099 | [-0.327, -0.07] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / regime=NORMAL | 1354 | -0.3410 | [-0.49, -0.2] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / rsi2_band=normal / sector_state=leading | 1203 | -0.2450 | [-0.369, -0.107] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / regime=NORMAL | 1260 | -0.1343 | [-0.213, -0.061] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / sector_state=neutral | 1197 | -0.0786 | [-0.137, -0.015] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / sector_state=neutral | 412 | -0.0238 | [-0.141, 0.082] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / liquidity=ge50cr | 1186 | -0.0505 | [-0.118, 0.021] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / liquidity=ge50cr | 662 | -0.0831 | [-0.18, 0.015] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / liquidity=10to50cr | 1266 | -0.3280 | [-0.448, -0.203] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / liquidity=10to50cr | 917 | -0.1973 | [-0.269, -0.132] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / regime=NORMAL | 843 | -0.1709 | [-0.273, -0.08] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=RECOVERY / rsi2_band=normal | 1149 | -0.0430 | [-0.135, 0.048] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / liquidity=ge50cr | 849 | -0.0319 | [-0.176, 0.148] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / confluence=le1 | 1217 | -0.0035 | [-0.103, 0.103] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / deliv_spike=no | 683 | -0.3026 | [-0.482, -0.111] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / confluence=le1 | 678 | -0.2904 | [-0.473, -0.102] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / sector_state=leading | 1091 | -0.1186 | [-0.184, -0.049] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / sector_state=neutral | 291 | -0.2021 | [-0.332, -0.061] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / footprint_cls=CHURN_DIST | 599 | 0.0144 | [-0.083, 0.102] | 1.000 | n/a | PROMISING |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / rsi2_band=normal | 1024 | -0.0429 | [-0.301, 0.228] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=normal / sector_state=lagging | 989 | -0.0932 | [-0.162, -0.026] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / sector_state=leading | 496 | -0.3297 | [-0.546, -0.117] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / regime=RECOVERY | 1128 | -0.0445 | [-0.135, 0.046] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / liquidity=10to50cr | 737 | -0.2945 | [-0.476, -0.114] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / liquidity=10to50cr | 739 | -0.2906 | [-0.465, -0.103] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / sector_state=neutral | 549 | 0.0012 | [-0.088, 0.099] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / footprint_cls=CHURN_DIST | 442 | -0.2465 | [-0.351, -0.115] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / sector_state=neutral | 440 | -0.1748 | [-0.263, -0.094] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / regime=NORMAL | 441 | -0.4591 | [-0.691, -0.217] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / rsi2_band=normal | 1043 | -0.3234 | [-0.43, -0.213] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / liquidity=10to50cr | 1115 | -0.0398 | [-0.13, 0.052] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / liquidity=10to50cr | 1047 | -0.3407 | [-0.464, -0.2] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / regime=NORMAL | 1023 | -0.2673 | [-0.44, -0.09] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / sector_state=leading | 402 | 0.0688 | [-0.088, 0.203] | 1.000 | n/a | PROMISING |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / liquidity=10to50cr | 715 | -0.0911 | [-0.201, 0.015] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / rsi2_band=normal | 374 | -0.5554 | [-0.807, -0.276] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / sector_state=lagging | 978 | -0.0839 | [-0.153, -0.018] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / regime=NORMAL | 750 | -0.1257 | [-0.239, -0.014] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=10to50cr / sector_state=leading | 971 | -0.1071 | [-0.179, -0.039] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=RECOVERY / rsi2_band=normal | 928 | -0.1475 | [-0.311, 0.043] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / sector_state=lagging | 381 | -0.1617 | [-0.272, -0.051] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / liquidity=10to50cr | 401 | -0.6601 | [-0.881, -0.402] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=ge50cr / rsi2_band=normal | 408 | -0.0432 | [-0.328, 0.273] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / sector_state=leading | 520 | -0.1066 | [-0.222, 0.014] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / confluence=le1 | 703 | 0.0006 | [-0.112, 0.103] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / rsi2_band=normal / sector_state=leading | 420 | -0.4882 | [-0.711, -0.234] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=NORMAL / sector_state=leading | 970 | -0.1228 | [-0.189, -0.055] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / sector_state=neutral | 517 | -0.1269 | [-0.235, -0.027] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / confluence=le1 | 527 | -0.2786 | [-0.394, -0.148] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / sector_state=lagging | 476 | -0.0886 | [-0.203, 0.022] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / liquidity=10to50cr | 493 | -0.2193 | [-0.338, -0.09] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / sector_state=lagging | 229 | -0.3075 | [-0.449, -0.141] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / liquidity=ge50cr | 961 | -0.2385 | [-0.421, -0.059] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / liquidity=ge50cr | 844 | -0.1528 | [-0.348, 0.037] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / footprint_cls=CHURN_DIST | 890 | -0.3309 | [-0.52, -0.131] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / regime=NORMAL | 901 | -0.4163 | [-0.59, -0.218] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / regime=RECOVERY | 538 | 0.0091 | [-0.104, 0.113] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / rsi2_band=normal / sector_state=neutral | 852 | -0.2245 | [-0.393, -0.059] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / sector_state=lagging | 256 | -0.2170 | [-0.429, 0.007] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / sector_state=leading | 444 | -0.2879 | [-0.47, -0.091] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / footprint_cls=CHURN_DIST | 430 | -0.2767 | [-0.466, -0.084] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / sector_state=lagging | 618 | -0.0785 | [-0.223, 0.091] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / sector_state=neutral | 832 | -0.0615 | [-0.133, 0.014] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=10to50cr / sector_state=leading | 640 | -0.0557 | [-0.165, 0.058] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=10to50cr / sector_state=lagging | 559 | -0.1566 | [-0.277, -0.026] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / sector_state=leading | 156 | -0.6600 | [-1.055, -0.134] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / liquidity=10to50cr | 457 | -0.3923 | [-0.538, -0.239] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / sector_state=leading | 294 | -0.3734 | [-0.552, -0.2] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / confluence=le1 | 729 | -0.2614 | [-0.494, -0.031] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=10to50cr / sector_state=neutral | 566 | -0.1498 | [-0.253, -0.047] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / sector_state=neutral | 603 | -0.0889 | [-0.199, 0.037] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / regime=RECOVERY | 831 | -0.0445 | [-0.142, 0.056] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / sector_state=leading | 890 | -0.2811 | [-0.422, -0.132] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / sector_state=lagging | 422 | -0.0181 | [-0.121, 0.09] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / sector_state=leading | 614 | -0.0497 | [-0.222, 0.18] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / regime=RECOVERY | 627 | 0.0212 | [-0.119, 0.147] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / regime=NORMAL | 353 | -0.4388 | [-0.716, -0.13] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / sector_state=leading | 385 | -0.0022 | [-0.281, 0.325] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / liquidity=10to50cr | 473 | -0.3064 | [-0.472, -0.135] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / sector_state=neutral | 362 | -0.1562 | [-0.449, 0.124] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / footprint_cls=ACCUM_ABSORB | 281 | -0.5180 | [-0.799, -0.234] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / rsi2_band=normal | 919 | -0.0894 | [-0.183, -0.001] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / sector_state=lagging | 733 | -0.0626 | [-0.143, 0.017] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / liquidity=ge50cr | 592 | -0.1236 | [-0.298, 0.051] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / sector_state=neutral | 215 | -0.2437 | [-0.461, -0.008] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=10to50cr / sector_state=neutral | 743 | -0.0857 | [-0.154, -0.018] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / liquidity=10to50cr | 349 | -0.7297 | [-0.967, -0.477] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / liquidity=ge50cr | 577 | -0.1380 | [-0.305, 0.031] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / sector_state=leading | 750 | -0.1539 | [-0.329, 0.034] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / liquidity=ge50cr | 322 | -0.1711 | [-0.439, 0.164] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / footprint_cls=ACCUM_ABSORB | 902 | -0.0840 | [-0.177, 0.002] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=NORMAL / sector_state=lagging | 521 | -0.1908 | [-0.307, -0.06] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / regime=NORMAL | 634 | -0.1624 | [-0.257, -0.071] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=ge50cr / sector_state=leading | 784 | -0.0877 | [-0.169, -0.005] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / rsi2_band=normal | 372 | -0.2388 | [-0.506, 0.065] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / liquidity=ge50cr | 566 | 0.1128 | [0.0, 0.221] | 1.000 | n/a | PROMISING |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / sector_state=leading | 308 | -0.4480 | [-0.709, -0.133] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / liquidity=10to50cr | 487 | -0.1692 | [-0.269, -0.074] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / rsi2_band=normal | 521 | -0.2698 | [-0.461, -0.092] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / liquidity=ge50cr | 641 | -0.1249 | [-0.211, -0.046] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / footprint_cls=CHURN_DIST | 794 | -0.3229 | [-0.45, -0.203] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=NORMAL / sector_state=neutral | 704 | -0.1191 | [-0.19, -0.049] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / sector_state=lagging | 308 | -0.0020 | [-0.326, 0.327] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=10to50cr / sector_state=lagging | 646 | -0.1143 | [-0.189, -0.038] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / liquidity=10to50cr | 687 | -0.2623 | [-0.45, -0.06] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=NORMAL / sector_state=neutral | 497 | -0.1238 | [-0.226, -0.033] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / liquidity=ge50cr | 432 | -0.2510 | [-0.361, -0.144] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=NORMAL / sector_state=leading | 730 | -0.3237 | [-0.487, -0.151] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / regime=RECOVERY | 667 | -0.2256 | [-0.438, 0.02] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / regime=NORMAL | 447 | -0.3289 | [-0.514, -0.159] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / sector_state=neutral | 348 | -0.1279 | [-0.34, 0.073] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / footprint_cls=CHURN_DIST | 480 | -0.1350 | [-0.332, 0.021] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=10to50cr / rsi2_band=normal | 526 | -0.2705 | [-0.425, -0.116] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / confluence=le1 | 666 | -0.3172 | [-0.447, -0.186] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / rsi2_band=normal / sector_state=lagging | 663 | -0.3998 | [-0.541, -0.271] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / regime=NORMAL | 290 | -0.5925 | [-0.87, -0.281] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / regime=NORMAL | 447 | -0.2746 | [-0.455, -0.083] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=STRIKE / rsi2_band=normal | 448 | 0.0886 | [-0.325, 0.594] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / liquidity=ge50cr | 754 | -0.0038 | [-0.107, 0.1] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=ge50cr / sector_state=leading | 546 | -0.0390 | [-0.188, 0.12] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / confluence=le1 | 238 | -0.6215 | [-0.93, -0.251] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / regime=RECOVERY | 678 | -0.1804 | [-0.377, 0.045] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=RECOVERY / rsi2_band=normal | 280 | -0.4863 | [-0.753, -0.176] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / sector_state=lagging | 448 | -0.2591 | [-0.413, -0.111] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / liquidity=10to50cr | 751 | -0.0865 | [-0.225, 0.069] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=NORMAL / sector_state=leading | 494 | -0.1878 | [-0.294, -0.064] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / confluence=le1 | 614 | 0.0161 | [-0.294, 0.402] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=ge50cr / sector_state=neutral | 485 | -0.0585 | [-0.167, 0.061] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / regime=NORMAL | 666 | -0.1318 | [-0.207, -0.057] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / rsi2_band=normal / sector_state=neutral | 272 | -0.4002 | [-0.689, -0.071] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / sector_state=lagging | 434 | -0.2471 | [-0.417, -0.086] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=10to50cr / rsi2_band=washout_lt10 | 377 | -0.3310 | [-0.536, -0.14] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / rsi2_band=normal | 720 | -0.1280 | [-0.344, 0.077] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / sector_state=leading | 166 | -0.3290 | [-0.677, 0.076] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / regime=NORMAL | 422 | -0.2164 | [-0.336, -0.107] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / sector_state=leading | 372 | -0.0914 | [-0.189, 0.019] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / liquidity=ge50cr | 268 | -0.0804 | [-0.412, 0.313] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=10to50cr / sector_state=leading | 619 | -0.2709 | [-0.449, -0.073] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / rsi2_band=washout_lt10 | 307 | -0.3328 | [-0.514, -0.114] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / sector_state=neutral | 109 | -0.5162 | [-0.845, -0.13] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / sector_state=neutral | 647 | -0.2722 | [-0.505, -0.04] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / liquidity=10to50cr | 562 | -0.0631 | [-0.308, 0.166] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / liquidity=ge50cr | 709 | 0.0002 | [-0.142, 0.17] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / liquidity=10to50cr | 604 | -0.0676 | [-0.145, 0.007] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=ge50cr / sector_state=lagging | 439 | -0.0031 | [-0.133, 0.164] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=NORMAL / sector_state=lagging | 571 | -0.1355 | [-0.222, -0.052] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / liquidity=ge50cr | 509 | -0.3300 | [-0.599, -0.072] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=ge50cr / sector_state=leading | 584 | -0.2176 | [-0.381, -0.05] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / sector_state=neutral | 279 | -0.3455 | [-0.591, -0.087] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / regime=NORMAL | 371 | -0.1643 | [-0.315, 0.003] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / liquidity=10to50cr | 593 | -0.3527 | [-0.516, -0.176] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / liquidity=ge50cr | 311 | -0.1028 | [-0.298, 0.116] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / sector_state=lagging | 250 | -0.5457 | [-0.749, -0.322] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / sector_state=neutral | 546 | -0.2538 | [-0.461, -0.046] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / footprint_cls=ACCUM_ABSORB | 269 | -0.4089 | [-0.657, -0.15] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / liquidity=10to50cr | 213 | -0.8857 | [-1.157, -0.574] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / sector_state=leading | 257 | -0.4127 | [-0.743, -0.047] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=NORMAL / sector_state=leading | 266 | -0.5272 | [-0.78, -0.206] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / regime=RECOVERY | 475 | -0.1352 | [-0.271, -0.01] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / regime=NORMAL | 276 | -0.3327 | [-0.527, -0.125] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / regime=RECOVERY | 443 | 0.1696 | [0.041, 0.279] | 1.000 | n/a | PROMISING |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / regime=NORMAL | 639 | -0.1742 | [-0.281, -0.065] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / liquidity=ge50cr | 355 | -0.2755 | [-0.451, -0.069] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / sector_state=leading | 414 | -0.2348 | [-0.456, -0.01] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / regime=FLUSH | 431 | -0.1994 | [-0.59, 0.197] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / sector_state=neutral | 373 | -0.1346 | [-0.343, 0.065] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / regime=NORMAL | 401 | -0.2507 | [-0.469, -0.077] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / sector_state=neutral | 368 | -0.1392 | [-0.341, 0.057] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / regime=FLUSH | 415 | -0.2120 | [-0.589, 0.177] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / liquidity=ge50cr | 390 | -0.0656 | [-0.188, 0.041] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / confluence=le1 | 620 | -0.1157 | [-0.218, -0.013] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=NORMAL / sector_state=neutral | 511 | -0.2318 | [-0.461, -0.013] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=RECOVERY / sector_state=leading | 455 | 0.0364 | [-0.116, 0.172] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / regime=RECOVERY | 218 | -0.4509 | [-0.718, -0.103] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / sector_state=leading | 380 | -0.2696 | [-0.496, -0.038] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / sector_state=neutral | 206 | -0.5127 | [-0.787, -0.22] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=10to50cr / sector_state=leading | 228 | -0.5698 | [-0.864, -0.249] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / confluence=eq2 | 360 | -0.0426 | [-0.159, 0.084] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / liquidity=ge50cr | 483 | -0.0273 | [-0.331, 0.285] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=10to50cr / sector_state=neutral | 499 | -0.2440 | [-0.438, -0.05] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=ge50cr / rsi2_band=normal | 428 | -0.0911 | [-0.26, 0.081] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / sector_state=lagging | 254 | -0.3061 | [-0.491, -0.116] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / footprint_cls=ACCUM_ABSORB | 557 | 0.0299 | [-0.092, 0.159] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=ge50cr / sector_state=neutral | 508 | -0.0623 | [-0.141, 0.019] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / sector_state=leading | 263 | -0.0129 | [-0.273, 0.267] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / regime=RECOVERY | 285 | -0.2038 | [-0.372, 0.006] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / rsi2_band=normal / sector_state=lagging | 199 | -0.3792 | [-0.774, 0.04] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / regime=NORMAL | 393 | -0.2150 | [-0.454, -0.003] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / regime=NORMAL | 526 | -0.0955 | [-0.227, 0.034] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / sector_state=lagging | 493 | -0.3757 | [-0.516, -0.224] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / liquidity=10to50cr | 547 | -0.0720 | [-0.179, 0.034] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / sector_state=lagging | 230 | -0.3277 | [-0.549, -0.108] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / regime=NORMAL | 488 | -0.2324 | [-0.426, -0.047] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=STRIKE / rsi2_band=normal | 397 | -0.0142 | [-0.17, 0.141] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / regime=FLUSH | 306 | -0.2523 | [-0.552, 0.127] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / sector_state=lagging | 445 | -0.4969 | [-0.649, -0.336] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / rsi2_band=normal | 224 | -0.4159 | [-0.769, -0.045] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=RECOVERY / sector_state=neutral | 360 | -0.0530 | [-0.193, 0.074] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / liquidity=ge50cr | 450 | -0.2848 | [-0.427, -0.127] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / regime=NORMAL | 488 | -0.3617 | [-0.546, -0.171] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / sector_state=leading | 583 | 0.0110 | [-0.144, 0.195] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=10to50cr / sector_state=lagging | 300 | -0.2964 | [-0.469, -0.116] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=RECOVERY / sector_state=leading | 489 | -0.0625 | [-0.178, 0.071] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / regime=RECOVERY | 305 | -0.2926 | [-0.506, -0.104] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / liquidity=10to50cr | 360 | -0.2358 | [-0.443, -0.015] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / sector_state=neutral | 262 | -0.0728 | [-0.207, 0.058] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / confluence=le1 | 231 | -0.3446 | [-0.645, -0.026] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=NORMAL / rsi2_band=normal | 325 | -0.2683 | [-0.444, -0.109] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / liquidity=ge50cr | 161 | -0.1183 | [-0.548, 0.338] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / confluence=eq2 | 262 | -0.1897 | [-0.346, -0.018] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / regime=STRIKE | 393 | -0.0056 | [-0.163, 0.151] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / sector_state=leading | 349 | -0.1028 | [-0.22, 0.019] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=RECOVERY / sector_state=lagging | 318 | 0.0359 | [-0.095, 0.157] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / regime=RECOVERY | 197 | -0.5645 | [-0.86, -0.255] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / footprint_cls=ACCUM_ABSORB | 401 | -0.2422 | [-0.35, -0.126] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / liquidity=10to50cr | 225 | -0.4462 | [-0.76, -0.079] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / footprint_cls=CHURN_DIST | 543 | -0.1722 | [-0.408, 0.064] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / regime=STRIKE | 291 | 0.1182 | [-0.446, 0.739] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / regime=RECOVERY | 305 | -0.2505 | [-0.458, -0.058] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=ge50cr / rsi2_band=washout_lt10 | 262 | -0.1523 | [-0.357, 0.075] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / sector_state=leading | 461 | -0.0569 | [-0.144, 0.025] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=ge50cr / sector_state=leading | 192 | -0.3912 | [-0.751, 0.032] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / deliv_spike=no | 350 | -0.2050 | [-0.533, 0.121] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / sector_state=lagging | 78 | -0.7614 | [-1.163, -0.252] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=NORMAL / rsi2_band=washout_lt10 | 230 | -0.3417 | [-0.548, -0.118] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / confluence=le1 | 352 | -0.1320 | [-0.454, 0.215] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / liquidity=ge50cr | 332 | -0.1038 | [-0.321, 0.107] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=normal / sector_state=lagging | 320 | -0.1545 | [-0.338, 0.037] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / confluence=le1 | 496 | -0.1691 | [-0.436, 0.093] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / sector_state=neutral | 212 | -0.1761 | [-0.378, 0.029] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / sector_state=neutral | 182 | -0.4586 | [-0.783, -0.081] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / liquidity=10to50cr | 288 | -0.0584 | [-0.169, 0.047] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / regime=FLUSH | 260 | -0.3438 | [-0.625, -0.009] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / sector_state=neutral | 106 | -0.2581 | [-0.744, 0.326] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / sector_state=neutral | 441 | -0.0705 | [-0.205, 0.076] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / sector_state=leading | 237 | -0.2896 | [-0.487, -0.055] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / sector_state=lagging | 146 | -0.4833 | [-0.742, -0.209] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / sector_state=lagging | 223 | -0.0597 | [-0.188, 0.082] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / confluence=eq2 | 434 | -0.0624 | [-0.162, 0.039] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / sector_state=neutral | 276 | -0.1639 | [-0.276, -0.045] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / liquidity=10to50cr | 410 | -0.2696 | [-0.457, -0.076] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / regime=RECOVERY | 507 | 0.0390 | [-0.097, 0.162] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / sector_state=leading | 98 | -0.4843 | [-0.818, -0.098] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / sector_state=lagging | 250 | -0.1011 | [-0.243, 0.039] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / regime=STRIKE | 181 | -0.0074 | [-0.294, 0.365] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=10to50cr / sector_state=lagging | 387 | -0.4985 | [-0.643, -0.329] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=NORMAL / sector_state=neutral | 150 | -0.5120 | [-0.838, -0.158] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=10to50cr / sector_state=leading | 274 | -0.2927 | [-0.507, -0.066] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=NORMAL / sector_state=lagging | 386 | -0.4743 | [-0.649, -0.312] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / regime=RECOVERY | 316 | -0.0171 | [-0.166, 0.119] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / sector_state=lagging | 430 | -0.0828 | [-0.252, 0.105] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / regime=RECOVERY | 406 | -0.0226 | [-0.283, 0.142] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=RECOVERY / sector_state=leading | 354 | -0.0207 | [-0.25, 0.232] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=ge50cr / sector_state=lagging | 380 | -0.0229 | [-0.129, 0.08] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / footprint_cls=ACCUM_ABSORB | 291 | -0.1635 | [-0.416, 0.088] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / sector_state=leading | 303 | -0.1343 | [-0.382, 0.1] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / confluence=eq2 | 354 | -0.1890 | [-0.292, -0.097] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / regime=STRIKE | 190 | -0.3084 | [-0.493, -0.119] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=ge50cr / sector_state=neutral | 353 | -0.1969 | [-0.509, 0.083] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=10to50cr / sector_state=neutral | 255 | -0.2537 | [-0.488, -0.042] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / regime=NORMAL | 177 | -0.2100 | [-0.515, 0.123] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / sector_state=neutral | 211 | -0.1817 | [-0.54, 0.154] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / regime=RECOVERY | 433 | 0.1061 | [-0.062, 0.263] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / liquidity=ge50cr | 404 | -0.1408 | [-0.219, -0.057] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / regime=NORMAL | 183 | -0.2097 | [-0.585, 0.266] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / regime=STRIKE | 315 | -0.0119 | [-0.181, 0.151] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / regime=RECOVERY | 249 | -0.3699 | [-0.673, -0.157] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / sector_state=lagging | 151 | -0.4483 | [-0.866, -0.004] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / regime=RECOVERY | 270 | 0.0612 | [-0.302, 0.518] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=10to50cr / sector_state=neutral | 167 | -0.6262 | [-0.978, -0.185] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / regime=RECOVERY | 374 | -0.3749 | [-0.526, -0.208] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / regime=NORMAL | 263 | -0.4114 | [-0.614, -0.209] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / regime=NORMAL | 376 | -0.1839 | [-0.448, 0.045] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / regime=NORMAL | 169 | -0.3501 | [-0.698, 0.036] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=washout_lt10 / sector_state=lagging | 207 | -0.3824 | [-0.564, -0.183] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / footprint_cls=ACCUM_ABSORB | 173 | -0.3713 | [-0.791, 0.141] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / regime=NORMAL | 257 | -0.0793 | [-0.224, 0.07] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=normal / sector_state=neutral | 269 | -0.0820 | [-0.284, 0.113] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=FLUSH / rsi2_band=washout_lt10 | 243 | -0.3046 | [-0.657, 0.136] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=RECOVERY / rsi2_band=normal | 276 | -0.2215 | [-0.471, -0.041] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / liquidity=10to50cr | 367 | -0.3338 | [-0.594, -0.124] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / regime=RECOVERY | 153 | -0.2118 | [-0.476, 0.037] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=normal / sector_state=leading | 293 | -0.2887 | [-0.482, -0.092] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / liquidity=10to50cr | 147 | -0.4945 | [-0.876, -0.08] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=washout_lt10 / sector_state=leading | 189 | -0.1765 | [-0.441, 0.103] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / footprint_cls=CHURN_DIST | 173 | -0.5004 | [-0.71, -0.259] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / liquidity=ge50cr | 393 | -0.1078 | [-0.202, -0.016] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / regime=STRIKE | 252 | -0.1805 | [-0.332, -0.018] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=ge50cr / sector_state=lagging | 227 | -0.1747 | [-0.379, 0.03] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / footprint_cls=ACCUM_ABSORB | 502 | 0.0312 | [-0.317, 0.396] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / sector_state=lagging | 127 | -0.5327 | [-0.953, -0.041] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=ACCUM_ABSORB / regime=FLUSH | 351 | -0.0561 | [-0.373, 0.206] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=RECOVERY / sector_state=neutral | 318 | -0.0573 | [-0.172, 0.054] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / sector_state=lagging | 66 | 0.0902 | [-0.695, 1.065] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / liquidity=10to50cr | 237 | -0.3029 | [-0.711, 0.099] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / confluence=eq2 | 312 | -0.3959 | [-0.577, -0.202] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / sector_state=neutral | 121 | 0.0800 | [-0.292, 0.479] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=NORMAL / sector_state=lagging | 206 | -0.4184 | [-0.614, -0.194] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / deliv_spike=no | 298 | -0.0316 | [-0.448, 0.343] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / rsi2_band=washout_lt10 / sector_state=neutral | 182 | -0.1987 | [-0.446, 0.06] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / sector_state=lagging | 183 | -0.2912 | [-0.601, -0.014] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / regime=NORMAL | 303 | -0.1425 | [-0.246, -0.047] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / footprint_cls=ACCUM_ABSORB | 238 | -0.3040 | [-0.541, -0.057] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / confluence=le1 | 284 | -0.1877 | [-0.527, 0.175] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / confluence=ge3 | 218 | 0.0625 | [-0.09, 0.208] | 1.000 | n/a | PROMISING |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=FLUSH / rsi2_band=normal | 309 | -0.1259 | [-0.372, 0.095] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / regime=NORMAL | 153 | -0.3784 | [-0.799, 0.152] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=NORMAL / sector_state=lagging | 136 | -0.3447 | [-0.861, 0.277] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / regime=RECOVERY | 228 | -0.0533 | [-0.326, 0.27] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / confluence=eq2 | 255 | -0.1685 | [-0.389, -0.013] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / liquidity=ge50cr | 353 | 0.0859 | [-0.176, 0.359] | 1.000 | n/a | PROMISING |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / regime=RECOVERY | 79 | -0.4710 | [-1.005, 0.108] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=10to50cr / sector_state=lagging | 119 | -0.9824 | [-1.244, -0.665] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / liquidity=ge50cr | 242 | -0.0210 | [-0.137, 0.095] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / sector_state=leading | 298 | -0.3460 | [-0.562, -0.134] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / liquidity=ge50cr | 147 | 0.0786 | [-0.401, 0.7] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / confluence=le1 | 148 | -0.3291 | [-0.729, 0.202] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / liquidity=ge50cr / sector_state=lagging | 276 | -0.2616 | [-0.464, -0.053] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / liquidity=10to50cr | 158 | -0.6553 | [-0.99, -0.197] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / regime=NORMAL | 125 | -0.3280 | [-0.896, 0.242] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / sector_state=lagging | 125 | -0.0198 | [-0.388, 0.346] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=RECOVERY / sector_state=lagging | 267 | -0.0000 | [-0.13, 0.142] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / liquidity=10to50cr | 269 | -0.1650 | [-0.282, -0.05] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / liquidity=ge50cr | 293 | -0.2338 | [-0.418, -0.016] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=RECOVERY / sector_state=neutral | 269 | -0.3448 | [-0.65, -0.009] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=le1 / regime=FLUSH | 295 | -0.0244 | [-0.374, 0.224] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=RECOVERY / sector_state=leading | 106 | -0.3975 | [-0.897, 0.144] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / footprint_cls=ACCUM_ABSORB | 283 | -0.2591 | [-0.476, -0.07] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=ge50cr / sector_state=neutral | 196 | 0.0331 | [-0.196, 0.261] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=FLUSH / rsi2_band=normal | 237 | -0.1289 | [-0.543, 0.288] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / sector_state=leading | 101 | -0.0745 | [-0.567, 0.351] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / sector_state=neutral | 278 | -0.1163 | [-0.203, -0.025] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / rsi2_band=normal | 240 | -0.1729 | [-0.429, 0.104] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=ge50cr / sector_state=neutral | 105 | -0.0408 | [-0.531, 0.479] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=NORMAL / sector_state=neutral | 168 | -0.1486 | [-0.401, 0.151] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / sector_state=leading | 223 | 0.0424 | [-0.083, 0.173] | 1.000 | n/a | PROMISING |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / liquidity=ge50cr / sector_state=leading | 208 | -0.1815 | [-0.431, 0.058] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / regime=STRIKE | 261 | 0.1545 | [-0.413, 0.711] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=STRIKE / sector_state=leading | 189 | 0.1842 | [-0.273, 0.706] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / rsi2_band=washout_lt10 | 168 | -0.1778 | [-0.601, 0.261] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / liquidity=10to50cr | 308 | -0.1558 | [-0.437, 0.081] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / sector_state=neutral | 195 | -0.0702 | [-0.43, 0.281] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / liquidity=10to50cr | 155 | -0.3142 | [-0.537, -0.062] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / sector_state=leading | 112 | -0.5945 | [-0.934, -0.154] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / sector_state=neutral | 57 | -0.4427 | [-1.126, 0.351] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / liquidity=ge50cr | 318 | -0.1140 | [-0.336, 0.102] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / liquidity=10to50cr | 124 | -0.6696 | [-1.082, -0.245] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / liquidity=10to50cr | 160 | -0.2100 | [-0.437, 0.012] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / confluence=ge3 | 136 | -0.1470 | [-0.304, 0.038] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=NORMAL / sector_state=leading | 138 | -0.3174 | [-0.519, -0.112] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / sector_state=neutral | 172 | -0.0829 | [-0.213, 0.057] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / regime=FLUSH | 197 | -0.2454 | [-0.435, -0.056] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=STRIKE / sector_state=neutral | 151 | -0.1143 | [-0.467, 0.283] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 / regime=NORMAL | 254 | -0.4240 | [-0.621, -0.208] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / confluence=eq2 | 89 | -0.3850 | [-0.865, 0.213] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=RECOVERY / sector_state=lagging | 229 | -0.2012 | [-0.405, 0.039] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / deliv_spike=yes | 137 | -0.2224 | [-0.459, 0.03] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / regime=RECOVERY | 284 | -0.0463 | [-0.452, 0.35] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / footprint_cls=CHURN_DIST | 165 | -0.0346 | [-0.366, 0.32] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / regime=RECOVERY | 191 | -0.0001 | [-0.161, 0.128] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=STRIKE / rsi2_band=normal | 205 | -0.2082 | [-0.463, 0.053] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / confluence=eq2 | 231 | -0.3200 | [-0.562, -0.052] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / liquidity=ge50cr | 92 | -0.0182 | [-0.616, 0.554] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / regime=NORMAL | 158 | -0.0997 | [-0.347, 0.16] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / sector_state=lagging | 205 | -0.1205 | [-0.229, -0.001] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / sector_state=neutral | 115 | -0.1348 | [-0.514, 0.256] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / sector_state=lagging | 55 | -0.4007 | [-1.184, 0.62] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / regime=RECOVERY | 119 | -0.4486 | [-0.848, 0.014] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=FLUSH / rsi2_band=normal | 126 | -0.4153 | [-0.689, -0.057] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / footprint_cls=CHURN_DIST | 91 | -0.8128 | [-1.158, -0.391] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / liquidity=ge50cr | 171 | 0.0025 | [-0.277, 0.309] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / regime=RECOVERY | 217 | -0.0200 | [-0.145, 0.114] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=FLUSH / sector_state=lagging | 153 | -0.2044 | [-0.543, 0.204] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / liquidity=10to50cr | 138 | -0.2886 | [-0.542, -0.013] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / sector_state=leading | 110 | -0.7155 | [-1.124, -0.226] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / liquidity=10to50cr | 136 | -0.2895 | [-0.57, -0.035] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / liquidity=ge50cr | 100 | -0.1014 | [-0.644, 0.618] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / confluence=eq2 | 132 | -0.3273 | [-0.541, -0.095] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=RECOVERY / rsi2_band=washout_lt10 | 98 | -0.2693 | [-0.59, 0.066] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / liquidity=10to50cr | 111 | -0.0685 | [-0.217, 0.09] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / sector_state=neutral | 205 | -0.1814 | [-0.461, 0.106] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / liquidity=10to50cr | 193 | -0.2609 | [-0.606, 0.113] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=RECOVERY / sector_state=lagging | 121 | -0.1235 | [-0.389, 0.085] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / regime=RECOVERY | 254 | -0.1034 | [-0.26, 0.053] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / confluence=ge3 | 218 | -0.0730 | [-0.185, 0.041] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / confluence=eq2 | 220 | -0.0170 | [-0.178, 0.132] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 / liquidity=10to50cr | 190 | -0.2349 | [-0.514, 0.051] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / regime=NORMAL | 209 | -0.2500 | [-0.446, -0.027] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / sector_state=lagging | 130 | -0.1163 | [-0.289, 0.047] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / sector_state=leading | 87 | -0.0072 | [-0.631, 0.605] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / footprint_cls=QUIET | 115 | -0.4386 | [-0.667, -0.233] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=STRIKE / sector_state=lagging | 120 | 0.1648 | [-0.396, 0.71] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / sector_state=leading | 203 | -0.0843 | [-0.209, 0.052] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / rsi2_band=washout_lt10 | 164 | -0.1992 | [-0.583, 0.232] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / liquidity=ge50cr | 83 | 0.3273 | [-0.439, 1.214] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / liquidity=ge50cr / sector_state=lagging | 80 | 0.5179 | [-0.28, 1.463] | 1.000 | n/a | PROMISING |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / confluence=eq2 | 97 | -0.2340 | [-0.711, 0.256] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=FLUSH / sector_state=leading | 160 | -0.1681 | [-0.583, 0.297] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=RECOVERY / sector_state=neutral | 102 | -0.5029 | [-0.966, 0.038] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / rsi2_band=normal | 193 | 0.0040 | [-0.354, 0.354] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / footprint_cls=ACCUM_ABSORB | 163 | 0.0036 | [-0.329, 0.292] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=STRIKE / sector_state=leading | 165 | -0.0588 | [-0.208, 0.13] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / sector_state=lagging | 151 | -0.4808 | [-0.752, -0.182] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=CHURN_DIST / regime=FLUSH | 77 | -0.5197 | [-0.743, -0.23] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / regime=STRIKE | 162 | -0.2736 | [-0.591, 0.036] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / regime=RECOVERY | 172 | 0.0319 | [-0.254, 0.358] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / regime=NORMAL | 107 | -0.1656 | [-0.465, 0.156] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / liquidity=ge50cr | 164 | 0.1125 | [-0.343, 0.551] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / confluence=ge3 | 149 | -0.2063 | [-0.362, -0.046] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / regime=NORMAL | 105 | -0.1742 | [-0.324, -0.017] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 / regime=NORMAL | 76 | -0.4885 | [-1.083, 0.295] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / liquidity=ge50cr | 198 | -0.0429 | [-0.157, 0.067] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / footprint_cls=QUIET | 125 | -0.2124 | [-0.473, 0.051] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / regime=STRIKE | 69 | 0.1714 | [-0.354, 0.633] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=FLUSH / sector_state=neutral | 120 | -0.3196 | [-0.691, 0.138] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / sector_state=lagging | 205 | -0.0687 | [-0.312, 0.167] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=no / regime=STRIKE | 164 | 0.1433 | [-0.355, 0.583] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / regime=FLUSH | 79 | -0.4926 | [-0.751, -0.049] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=STRIKE / rsi2_band=normal | 61 | 0.1365 | [-0.56, 0.74] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / regime=STRIKE | 102 | -0.0086 | [-0.292, 0.246] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / confluence=ge3 | 176 | -0.0881 | [-0.276, 0.064] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / regime=STRIKE | 138 | -0.3344 | [-0.588, -0.061] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / footprint_cls=CHURN_DIST | 100 | 0.2537 | [-0.465, 1.015] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=RECOVERY / sector_state=neutral | 112 | 0.0163 | [-0.263, 0.296] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / regime=NORMAL | 86 | -0.3197 | [-0.599, -0.001] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 / liquidity=ge50cr | 175 | -0.3903 | [-0.642, -0.111] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / liquidity=ge50cr | 110 | -0.0266 | [-0.266, 0.252] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 / liquidity=10to50cr | 66 | -0.6775 | [-1.097, -0.182] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / sector_state=leading | 194 | -0.1433 | [-0.445, 0.12] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / sector_state=neutral | 63 | -0.1952 | [-0.785, 0.453] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 / sector_state=leading | 155 | -0.4918 | [-0.719, -0.249] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=RECOVERY / sector_state=leading | 112 | -0.5009 | [-0.841, -0.163] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / sector_state=neutral | 173 | -0.1679 | [-0.411, 0.074] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / confluence=ge3 | 155 | -0.2197 | [-0.576, 0.135] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=le1 / regime=STRIKE | 131 | 0.0093 | [-0.432, 0.422] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / liquidity=ge50cr | 97 | -0.0450 | [-0.275, 0.202] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / sector_state=lagging | 142 | -0.2177 | [-0.501, 0.056] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=RECOVERY / sector_state=lagging | 49 | -0.6070 | [-1.007, -0.118] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / regime=STRIKE | 202 | 0.4153 | [-0.455, 1.258] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / confluence=eq2 | 160 | 0.1150 | [-0.28, 0.494] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / regime=STRIKE | 146 | -0.1963 | [-0.455, 0.078] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / regime=RECOVERY | 82 | -0.5559 | [-0.957, -0.037] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / sector_state=lagging | 92 | -0.1208 | [-0.409, 0.161] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / regime=FLUSH | 177 | -0.0118 | [-0.61, 0.541] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / sector_state=neutral | 141 | -0.0841 | [-0.216, 0.054] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=STRIKE / sector_state=neutral | 115 | 0.0010 | [-0.209, 0.202] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=le1 / regime=FLUSH | 83 | -0.4847 | [-0.696, -0.238] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / regime=STRIKE | 47 | -0.0650 | [-0.658, 0.521] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / regime=RECOVERY | 53 | -0.3512 | [-1.011, 0.481] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / regime=RECOVERY | 60 | -0.5859 | [-1.03, -0.068] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / regime=RECOVERY | 89 | -0.1888 | [-0.459, 0.105] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / sector_state=lagging | 89 | -0.2449 | [-0.469, -0.006] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / regime=NORMAL | 115 | -0.1776 | [-0.541, 0.121] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / footprint_cls=ACCUM_ABSORB | 190 | 0.0342 | [-0.425, 0.401] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / footprint_cls=CHURN_DIST | 73 | -0.1437 | [-0.319, 0.04] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / footprint_cls=QUIET | 82 | -0.1278 | [-0.394, 0.154] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / sector_state=neutral | 93 | -0.1765 | [-0.426, 0.106] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / liquidity=ge50cr | 96 | 0.0095 | [-0.289, 0.289] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / confluence=ge3 | 146 | -0.3572 | [-0.604, -0.102] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=FLUSH / sector_state=leading | 131 | -0.1024 | [-0.454, 0.192] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / sector_state=neutral | 65 | -0.0322 | [-0.734, 0.782] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / sector_state=leading | 83 | -0.0957 | [-0.354, 0.176] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / sector_state=neutral | 79 | -0.0503 | [-0.413, 0.37] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / regime=NORMAL | 70 | -0.3104 | [-0.639, 0.144] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / footprint_cls=CHURN_DIST | 70 | 0.0329 | [-0.18, 0.24] | 1.000 | n/a | PROMISING |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / confluence=ge3 | 47 | -0.5431 | [-1.076, 0.115] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / sector_state=leading | 70 | -0.1592 | [-0.338, 0.021] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / regime=STRIKE | 96 | -0.3774 | [-0.62, 0.049] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / confluence=eq2 | 53 | -0.3284 | [-1.008, 0.539] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 / sector_state=leading | 51 | -0.6350 | [-1.17, -0.015] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / sector_state=leading | 87 | -0.0635 | [-0.408, 0.235] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / regime=STRIKE | 45 | 0.0992 | [-0.733, 0.973] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=10to50cr / rsi2_band=washout_lt10 | 41 | -0.0315 | [-0.39, 0.375] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / sector_state=lagging | 68 | -0.5404 | [-0.768, -0.289] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / regime=RECOVERY | 152 | -0.2290 | [-0.535, -0.022] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / sector_state=leading | 66 | -0.2769 | [-0.537, 0.042] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=STRIKE / sector_state=lagging | 94 | 0.0448 | [-0.179, 0.288] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=CHURN_DIST / regime=STRIKE | 79 | 0.0298 | [-0.459, 0.504] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / regime=RECOVERY | 64 | -0.1471 | [-0.448, 0.16] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=STRIKE / rsi2_band=normal | 116 | -0.0209 | [-0.544, 0.424] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / sector_state=lagging | 48 | -0.2209 | [-0.942, 0.652] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 / liquidity=ge50cr | 48 | 0.1166 | [-0.736, 1.284] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / sector_state=lagging | 45 | -0.0825 | [-1.041, 1.162] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 / sector_state=neutral | 101 | -0.1535 | [-0.518, 0.259] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / regime=STRIKE | 46 | 0.1643 | [-0.668, 0.907] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / liquidity=ge50cr | 68 | -0.0962 | [-0.261, 0.071] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / footprint_cls=CHURN_DIST | 50 | -0.5557 | [-1.102, 0.089] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / sector_state=lagging | 66 | -0.2888 | [-0.609, 0.059] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / liquidity=ge50cr | 61 | -0.1750 | [-0.464, 0.157] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / footprint_cls=ACCUM_ABSORB | 153 | -0.1138 | [-0.54, 0.358] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / regime=RECOVERY | 114 | -0.0284 | [-0.226, 0.168] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / regime=RECOVERY | 69 | -0.2942 | [-0.64, -0.03] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / sector_state=neutral | 64 | -0.0127 | [-0.363, 0.351] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / deliv_spike=yes | 57 | 0.0262 | [-0.433, 0.58] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=FLUSH / sector_state=neutral | 114 | 0.0578 | [-0.245, 0.279] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=FLUSH / sector_state=leading | 48 | -0.3233 | [-0.519, 0.043] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / regime=STRIKE | 68 | 0.0529 | [-0.156, 0.277] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / footprint_cls=QUIET | 63 | 0.0081 | [-0.435, 0.492] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=FLUSH / sector_state=lagging | 94 | -0.0997 | [-0.443, 0.167] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / regime=RECOVERY | 55 | -0.0429 | [-0.285, 0.356] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / sector_state=leading | 51 | -0.4217 | [-0.739, -0.045] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 / regime=RECOVERY | 89 | 0.0915 | [-0.374, 0.651] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=STRIKE / sector_state=leading | 84 | -0.4751 | [-0.841, -0.101] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / sector_state=lagging | 88 | -0.1360 | [-0.302, 0.032] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / regime=FLUSH | 88 | -0.7726 | [-0.957, -0.309] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / regime=FLUSH | 62 | -0.2418 | [-0.611, 0.209] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / confluence=ge3 | 44 | 0.3057 | [-0.653, 1.703] | 1.000 | n/a | PROMISING |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=NORMAL / rsi2_band=washout_lt10 | 40 | -0.2276 | [-0.589, 0.093] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / sector_state=neutral | 66 | 0.1237 | [-0.276, 0.574] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=STRIKE / rsi2_band=washout_lt10 | 68 | 0.2106 | [-0.338, 0.688] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / sector_state=neutral | 54 | -0.0242 | [-0.265, 0.208] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / sector_state=lagging | 46 | 0.0026 | [-0.188, 0.205] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / confluence=eq2 | 46 | -0.3483 | [-0.745, 0.112] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / regime=RECOVERY | 70 | 0.0994 | [-0.423, 0.695] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / confluence=ge3 | 100 | -0.0623 | [-0.235, 0.101] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=TRENDING / rsi2_band=washout_lt10 | 34 | -0.0901 | [-0.541, 0.427] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=ACCUM_ABSORB / regime=STRIKE | 59 | -0.2377 | [-0.649, 0.293] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / regime=STRIKE | 109 | 0.0710 | [-0.207, 0.33] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / regime=RECOVERY | 33 | 0.1597 | [-0.138, 0.445] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=FLUSH / sector_state=neutral | 43 | -0.3537 | [-0.81, 0.121] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / footprint_cls=QUIET | 45 | 0.1937 | [-0.263, 0.857] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / liquidity=ge50cr / rsi2_band=washout_lt10 | 41 | -0.2237 | [-0.555, 0.196] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / regime=FLUSH | 44 | -0.4731 | [-0.825, -0.032] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / regime=RECOVERY | 62 | 0.0270 | [-0.375, 0.333] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / regime=FLUSH | 128 | 0.3429 | [-0.427, 0.488] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / regime=STRIKE | 48 | 0.6691 | [0.309, 1.07] | 1.000 | n/a | PROMISING |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / confluence=ge3 | 64 | -0.4176 | [-0.858, 0.022] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=ge3 / sector_state=lagging | 76 | -0.1716 | [-0.571, 0.223] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=STRIKE / sector_state=leading | 72 | 0.1232 | [-0.444, 0.688] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / regime=STRIKE | 63 | 0.0453 | [-0.141, 0.252] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=FLUSH / sector_state=lagging | 39 | -0.5302 | [-0.889, -0.049] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=eq2 / regime=FLUSH | 37 | -0.2818 | [-0.711, 0.273] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=STRIKE / sector_state=leading | 29 | -0.7117 | [-1.201, 0.132] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / regime=FLUSH | 43 | -0.3046 | [-0.705, 0.148] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / rsi2_band=washout_lt10 | 27 | -0.1002 | [-0.527, 0.192] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=washout_lt10 / sector_state=lagging | 28 | -0.0605 | [-0.551, 0.414] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / deliv_spike=yes | 58 | -0.4155 | [-0.717, -0.121] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 / regime=RECOVERY | 30 | -0.2118 | [-0.918, 0.68] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 / sector_state=neutral | 27 | -0.4850 | [-1.055, 0.194] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / regime=STRIKE | 84 | 0.5898 | [-0.386, 1.084] | 1.000 | n/a | PROMISING |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / regime=FLUSH | 86 | 0.4724 | [-0.906, 0.82] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=washout_lt10 / sector_state=neutral | 29 | -0.3828 | [-0.729, -0.012] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=ACCUM_ABSORB / regime=STRIKE | 88 | 0.0558 | [-0.499, 0.504] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=STRIKE / sector_state=neutral | 59 | 0.5647 | [0.099, 1.193] | 1.000 | n/a | PROMISING |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=STRIKE / sector_state=lagging | 47 | 0.0813 | [-0.538, 0.722] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / rsi2_band=washout_lt10 / sector_state=leading | 25 | 0.0932 | [-0.316, 0.556] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=eq2 / regime=FLUSH | 62 | -0.1361 | [-0.409, 0.131] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=ge3 / sector_state=lagging | 24 | 0.1159 | [-1.195, 2.399] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / regime=STRIKE / sector_state=neutral | 51 | 0.0642 | [-0.519, 0.448] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=FLUSH / rsi2_band=normal | 61 | -0.6632 | [-1.058, -0.253] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 / liquidity=10to50cr | 30 | -0.3553 | [-0.733, 0.044] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=FLUSH / rsi2_band=washout_lt10 | 67 | 0.3206 | [-0.342, 0.493] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=RECOVERY / rsi2_band=washout_lt10 | 21 | 0.2195 | [-0.431, 0.926] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / footprint_cls=CHURN_DIST | 36 | -0.1655 | [-0.472, 0.136] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=ACCUM_ABSORB / regime=FLUSH | 53 | -0.2569 | [-0.67, 0.3] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / confluence=eq2 | 54 | 0.3844 | [-0.172, 0.758] | 1.000 | n/a | PROMISING |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / confluence=ge3 | 23 | -1.1758 | [-1.349, -0.996] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=10to50cr / rsi2_band=washout_lt10 | 56 | 0.1834 | [-0.33, 0.449] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=STRIKE / sector_state=neutral | 14 | 1.8910 | [-0.069, 4.173] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=TRENDING / rsi2_band=washout_lt10 | 39 | 0.0430 | [-0.317, 0.317] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / liquidity=ge50cr / rsi2_band=washout_lt10 | 55 | 0.2610 | [-0.064, 0.424] | 1.000 | n/a | PROMISING |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=STRIKE / sector_state=lagging | 43 | -0.6771 | [-1.097, -0.139] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / regime=FLUSH | 36 | -0.6328 | [-0.882, -0.542] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=FLUSH / rsi2_band=normal | 31 | -0.3442 | [-1.165, 0.741] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / footprint_cls=QUIET | 39 | -0.2252 | [-0.771, 0.283] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=CHURN_DIST / regime=FLUSH | 49 | -0.6488 | [-1.052, -0.175] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 / regime=NORMAL | 22 | -0.7074 | [-0.968, -0.407] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=TRENDING / confluence=ge3 | 18 | -0.1446 | [-0.69, 0.432] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=TRENDING / regime=FLUSH | 43 | -0.8729 | [-1.162, -0.431] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / footprint_cls=QUIET / regime=STRIKE | 19 | -0.0988 | [-0.654, 0.363] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / regime=FLUSH | 51 | -0.2539 | [-0.661, 0.117] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=MIXED / rsi2_band=washout_lt10 | 21 | -0.2236 | [-0.739, 0.386] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=eq2 / regime=STRIKE | 40 | 0.2042 | [-0.532, 0.698] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=CHOP / regime=STRIKE | 2 | 1.3278 | None | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=eq2 / regime=STRIKE | 11 | -0.3692 | [-1.284, 1.306] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / confluence=ge3 / regime=FLUSH | 14 | -0.3623 | [-0.851, 0.317] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 / liquidity=ge50cr | 17 | -0.0098 | [-0.503, 0.512] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=CHOP / rsi2_band=washout_lt10 | 51 | 0.4408 | [-0.328, 0.525] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=TRENDING / regime=FLUSH | 24 | -0.1935 | [-1.287, 1.314] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / liquidity=10to50cr / rsi2_band=normal | 26 | 0.0986 | [-0.17, 0.365] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=le1 / regime=FLUSH | 39 | -0.4466 | [-0.964, 0.198] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=MIXED / regime=STRIKE | 47 | -0.1006 | [-0.767, 0.394] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=washout_lt10 / sector_state=lagging | 37 | 0.2592 | [-0.123, 0.466] | 1.000 | n/a | PROMISING |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=STRIKE / sector_state=lagging | 11 | -0.0128 | [-1.222, 1.605] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / confluence=eq2 / regime=STRIKE | 29 | 0.1737 | [-0.543, 0.824] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=washout_lt10 / sector_state=leading | 28 | 0.2227 | [-0.354, 0.466] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / regime=FLUSH | 25 | 0.0914 | [-0.138, 0.354] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / regime=STRIKE | 20 | 0.4098 | [-0.398, 1.767] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / confluence=le1 / regime=FLUSH | 22 | -0.6629 | [-1.179, -0.119] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / regime=STRIKE | 31 | -0.1518 | [-0.554, 0.194] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=ACCUM_ABSORB / regime=FLUSH | 17 | -0.9386 | [-1.366, -0.264] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / regime=FLUSH / sector_state=leading | 35 | -0.3207 | [-0.934, 0.531] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP / rsi2_band=normal | 26 | 0.1314 | [-0.117, 0.382] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 / sector_state=leading | 15 | -0.6637 | [-0.93, -0.349] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 / sector_state=neutral | 14 | -0.5151 | [-0.921, -0.063] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / liquidity=ge50cr / rsi2_band=normal | 23 | -0.1884 | [-0.555, 0.174] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / regime=STRIKE | 14 | 0.8131 | [-0.965, 3.093] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / footprint_cls=CHURN_DIST / regime=STRIKE | 16 | -0.2128 | [-0.672, 0.243] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / confluence=le1 / liquidity=10to50cr | 25 | 0.1452 | [-0.139, 0.398] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / rsi2_band=washout_lt10 / sector_state=neutral | 33 | 0.1881 | [-0.429, 0.496] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=FLUSH / rsi2_band=washout_lt10 | 8 | -0.4251 | [-0.878, 0.227] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / regime=NORMAL / rsi2_band=normal | 20 | -0.0984 | [-0.441, 0.223] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / regime=RECOVERY / rsi2_band=normal | 25 | 0.0159 | [-0.304, 0.345] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / regime=FLUSH / sector_state=leading | 19 | -0.1064 | [-1.109, 2.1] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=CHOP / confluence=ge3 | 10 | -0.8863 | [-1.152, -0.526] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP / confluence=le1 | 24 | 0.1584 | [-0.096, 0.409] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / confluence=le1 / regime=RECOVERY | 24 | 0.0139 | [-0.314, 0.335] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / deliv_spike=yes / regime=STRIKE | 19 | -0.5759 | [-0.969, -0.026] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 / sector_state=lagging | 13 | 0.5044 | [-0.19, 1.208] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP / sector_state=leading | 11 | -0.0938 | [-0.546, 0.294] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / confluence=le1 / liquidity=ge50cr | 20 | -0.2004 | [-0.578, 0.167] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / regime=NORMAL / rsi2_band=washout_lt10 | 19 | -0.0889 | [-0.349, 0.174] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / chop_er15=MIXED / regime=STRIKE | 13 | -0.1450 | [-1.129, 0.642] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / chop_er15=CHOP / regime=FLUSH | 19 | 0.3143 | None | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / confluence=ge3 / regime=RECOVERY | 7 | 0.0075 | [-0.812, 0.849] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / rsi2_band=normal / sector_state=leading | 20 | 0.0227 | [-0.316, 0.359] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / chop_er15=MIXED / confluence=ge3 | 19 | 0.0336 | [-0.367, 0.352] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / footprint_cls=ACCUM_ABSORB / liquidity=10to50cr | 16 | 0.0186 | [-0.366, 0.38] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / confluence=le1 / regime=NORMAL | 18 | -0.0879 | [-0.431, 0.201] | 1.000 | n/a | UNPROVEN |
| F1_SWEEP_RECLAIM | family=F1_SWEEP_RECLAIM / footprint_cls=QUIET / regime=STRIKE | 17 | 0.2720 | [-0.808, 0.828] | 1.000 | n/a | UNPROVEN |
| F6_SECTOR_DIVERGENCE_LEADER | family=F6_SECTOR_DIVERGENCE_LEADER / regime=STRIKE / rsi2_band=washout_lt10 | 13 | -0.1976 | [-0.754, 0.496] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=QUIET / liquidity=10to50cr | 21 | -0.5600 | [-1.095, 0.069] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=TRENDING / rsi2_band=normal | 14 | -0.2754 | [-0.71, 0.176] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / rsi2_band=normal / sector_state=lagging | 17 | -0.1480 | [-0.547, 0.236] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / confluence=ge3 / regime=FLUSH | 19 | -0.0929 | [-0.412, 0.213] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP / regime=NORMAL | 15 | 0.0087 | [-0.311, 0.298] | 1.000 | n/a | UNPROVEN |
| F4_ORDER_BLOCK_RETEST | family=F4_ORDER_BLOCK_RETEST / footprint_cls=CHURN_DIST / regime=FLUSH | 14 | 0.3776 | [-0.796, 2.208] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=QUIET / regime=RECOVERY | 22 | -0.1094 | [-0.706, 0.611] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / confluence=le1 / sector_state=lagging | 16 | -0.1611 | [-0.596, 0.228] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / footprint_cls=ACCUM_ABSORB / regime=NORMAL | 9 | 0.0313 | [-0.416, 0.444] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP / sector_state=lagging | 10 | 0.2447 | [-0.135, 0.593] | 1.000 | n/a | UNPROVEN |
| F5_SOS_BAR | family=F5_SOS_BAR / chop_er15=MIXED / rsi2_band=washout_lt10 | 21 | 0.0224 | [-0.385, 0.528] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=QUIET / regime=NORMAL | 18 | -0.6374 | [-1.137, 0.075] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=QUIET / liquidity=ge50cr | 19 | -0.1116 | [-0.781, 0.684] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP / footprint_cls=ACCUM_ABSORB | 12 | 0.0979 | [-0.298, 0.47] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / footprint_cls=QUIET / sector_state=lagging | 19 | -0.3828 | [-1.0, 0.412] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / footprint_cls=ACCUM_ABSORB / regime=RECOVERY | 14 | -0.2013 | [-0.65, 0.304] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / confluence=le1 / sector_state=leading | 18 | 0.1530 | [-0.155, 0.447] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / footprint_cls=ACCUM_ABSORB / liquidity=ge50cr | 9 | -0.3718 | [-0.915, 0.258] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=CHOP / liquidity=10to50cr | 13 | 0.2337 | [-0.006, 0.504] | 1.000 | n/a | UNPROVEN |
| F2_FVG_RETRACE | family=F2_FVG_RETRACE / chop_er15=CHOP / footprint_cls=QUIET | 15 | -0.4042 | [-1.05, 0.546] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / rsi2_band=normal / sector_state=neutral | 7 | 0.0359 | [-0.595, 0.597] | 1.000 | n/a | UNPROVEN |
| F3_UNICORN | family=F3_UNICORN / chop_er15=TRENDING / confluence=le1 | 12 | -0.2377 | [-0.728, 0.225] | 1.000 | n/a | UNPROVEN |

## Heat tables (primary exit, development + holdout pooled): mean net R and N

### F1_SWEEP_RECLAIM: sector_state_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| leading | -0.0754 (N=117) | -0.0275 (N=90) | -0.3535 (N=381) |
| neutral | -0.0164 (N=151) | -0.1678 (N=128) | -0.2555 (N=319) |
| lagging | -0.4378 (N=182) | -0.0428 (N=138) | -0.2406 (N=350) |

### F1_SWEEP_RECLAIM: regime_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| FLUSH | 0.4724 (N=86) | -0.7275 (N=91) | -0.1585 (N=388) |
| STRIKE | -0.5447 (N=5) | 0.5898 (N=84) | -0.4110 (N=133) |
| RECOVERY | -0.1625 (N=80) | 0.0163 (N=79) | -0.4186 (N=299) |
| NORMAL | -0.3741 (N=323) | -0.2175 (N=133) | -0.2340 (N=308) |

### F2_FVG_RETRACE: sector_state_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| leading | -0.2243 (N=620) | -0.0039 (N=293) | -0.3501 (N=594) |
| neutral | -0.1634 (N=452) | -0.1778 (N=246) | -0.3101 (N=386) |
| lagging | -0.4329 (N=309) | -0.2721 (N=199) | -0.3944 (N=324) |

### F2_FVG_RETRACE: regime_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| FLUSH | 0.4471 (N=5) | -0.4906 (N=15) | -0.8157 (N=67) |
| STRIKE | 0.2923 (N=37) | -0.1006 (N=47) | -0.4607 (N=200) |
| RECOVERY | -0.0061 (N=357) | -0.0528 (N=314) | -0.4165 (N=493) |
| NORMAL | -0.3255 (N=1088) | -0.1716 (N=432) | -0.2303 (N=648) |

### F3_UNICORN: sector_state_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| leading | -0.0938 (N=11) | 0.1771 (N=5) | -0.1350 (N=6) |
| neutral | 0.6108 (N=4) | n/a (N=0) | -0.3462 (N=6) |
| lagging | 0.1178 (N=11) | -0.7587 (N=5) | -0.4395 (N=7) |

### F3_UNICORN: regime_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| FLUSH | n/a (N=0) | n/a (N=0) | n/a (N=0) |
| STRIKE | 1.3817 (N=1) | -1.0420 (N=1) | -0.5606 (N=5) |
| RECOVERY | 0.2526 (N=11) | 0.0907 (N=7) | -0.2313 (N=11) |
| NORMAL | -0.0433 (N=17) | -0.5788 (N=3) | -0.5136 (N=4) |

### F4_ORDER_BLOCK_RETEST: sector_state_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| leading | -0.4986 (N=209) | -0.5955 (N=113) | -0.4924 (N=250) |
| neutral | -0.5703 (N=151) | -0.3922 (N=70) | -0.2967 (N=150) |
| lagging | -0.5804 (N=92) | -0.4210 (N=66) | -0.1570 (N=107) |

### F4_ORDER_BLOCK_RETEST: regime_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| FLUSH | -0.4419 (N=3) | -1.1747 (N=4) | 0.1138 (N=31) |
| STRIKE | -0.3562 (N=10) | -0.1450 (N=13) | -0.2892 (N=79) |
| RECOVERY | -0.3343 (N=108) | -0.6405 (N=98) | -0.5316 (N=165) |
| NORMAL | -0.5511 (N=370) | -0.2890 (N=151) | -0.3547 (N=271) |

### F5_SOS_BAR: sector_state_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| leading | -0.0654 (N=927) | -0.0951 (N=413) | -0.1729 (N=811) |
| neutral | -0.0171 (N=692) | -0.0569 (N=297) | -0.1571 (N=601) |
| lagging | -0.0146 (N=530) | -0.0415 (N=244) | -0.1788 (N=516) |

### F5_SOS_BAR: regime_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| FLUSH | 0.3429 (N=128) | -0.2366 (N=55) | -0.1478 (N=256) |
| STRIKE | 0.2983 (N=95) | 0.0759 (N=110) | -0.2044 (N=351) |
| RECOVERY | 0.0919 (N=499) | -0.0884 (N=275) | -0.1821 (N=592) |
| NORMAL | -0.1256 (N=1582) | -0.0873 (N=600) | -0.1687 (N=867) |

### F6_SECTOR_DIVERGENCE_LEADER: sector_state_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| leading | 0.0143 (N=528) | 0.0216 (N=423) | -0.2919 (N=537) |
| neutral | -0.0784 (N=585) | -0.1416 (N=373) | -0.2383 (N=434) |
| lagging | -0.1089 (N=616) | 0.0312 (N=362) | -0.3286 (N=355) |

### F6_SECTOR_DIVERGENCE_LEADER: regime_x_chop_er15
| row \ chop | CHOP | MIXED | TRENDING |
|---|---|---|---|
| FLUSH | 0.3143 (N=19) | -0.5346 (N=42) | -0.4852 (N=124) |
| STRIKE | -0.0357 (N=139) | 0.4153 (N=202) | -0.3504 (N=320) |
| RECOVERY | 0.0351 (N=561) | -0.0308 (N=420) | -0.2871 (N=373) |
| NORMAL | -0.1254 (N=1016) | -0.1677 (N=498) | -0.1962 (N=515) |

## Monthly primary net R (YYYY-MM)

- F1_SWEEP_RECLAIM: 2024-10 N=11 R=-0.1792; 2024-11 N=66 R=-0.0815; 2024-12 N=65 R=-0.4448; 2025-01 N=101 R=-0.3336; 2025-02 N=126 R=-0.7539; 2025-03 N=48 R=0.0531; 2025-04 N=71 R=0.6475; 2025-05 N=42 R=0.0515; 2025-06 N=77 R=-0.2300; 2025-07 N=69 R=-0.5526; 2025-08 N=73 R=-0.2476; 2025-09 N=63 R=-0.2078; 2025-10 N=60 R=-0.0511; 2025-11 N=72 R=-0.4773; 2025-12 N=106 R=-0.1660; 2026-01 N=102 R=-0.6132; 2026-02 N=92 R=-0.0544; 2026-03 N=171 R=-0.4191; 2026-04 N=26 R=1.1645; 2026-05 N=92 R=0.0588; 2026-06 N=76 R=0.1804; 2026-07 N=114 R=-0.0908; 2026-08 N=69 R=-0.4828; 2026-09 N=120 R=-0.1235; 2026-10 N=97 R=-0.5056
- F2_FVG_RETRACE: 2024-10 N=33 R=0.0138; 2024-11 N=143 R=-0.3384; 2024-12 N=172 R=-0.4972; 2025-01 N=180 R=-0.7142; 2025-02 N=102 R=-0.6120; 2025-03 N=173 R=-0.1897; 2025-04 N=121 R=-0.2455; 2025-05 N=101 R=0.6927; 2025-06 N=197 R=-0.4324; 2025-07 N=186 R=-0.4382; 2025-08 N=123 R=-0.1024; 2025-09 N=173 R=-0.0313; 2025-10 N=179 R=-0.3152; 2025-11 N=138 R=0.0001; 2025-12 N=137 R=-0.1379; 2026-01 N=178 R=-0.4608; 2026-02 N=131 R=-0.6908; 2026-03 N=80 R=-0.1863; 2026-04 N=123 R=0.5531; 2026-05 N=190 R=-0.1344; 2026-06 N=157 R=-0.0374; 2026-07 N=187 R=-0.0044; 2026-08 N=171 R=-0.1903; 2026-09 N=200 R=-0.4521; 2026-10 N=128 R=-0.7493
- F3_UNICORN: 2024-10 N=1 R=-0.7699; 2024-11 N=2 R=0.9108; 2024-12 N=1 R=-1.0514; 2025-01 N=3 R=-0.6603; 2025-02 N=2 R=-1.0385; 2025-03 N=3 R=-0.3168; 2025-04 N=5 R=0.0240; 2025-06 N=5 R=0.5040; 2025-08 N=1 R=0.0629; 2025-09 N=3 R=0.2368; 2025-10 N=4 R=-0.1722; 2025-11 N=3 R=-0.2860; 2025-12 N=1 R=0.2845; 2026-01 N=3 R=0.3976; 2026-02 N=2 R=-1.1426; 2026-03 N=3 R=0.0225; 2026-04 N=2 R=0.6037; 2026-05 N=2 R=0.1517; 2026-06 N=5 R=0.3521; 2026-07 N=2 R=-0.8991; 2026-08 N=1 R=-1.0438; 2026-09 N=5 R=-0.6950; 2026-10 N=1 R=0.8047
- F4_ORDER_BLOCK_RETEST: 2024-10 N=7 R=-0.6435; 2024-11 N=39 R=-0.3556; 2024-12 N=63 R=-0.5450; 2025-01 N=75 R=-0.7500; 2025-02 N=48 R=-0.3154; 2025-03 N=45 R=-0.4293; 2025-04 N=51 R=-0.0713; 2025-05 N=14 R=2.9017; 2025-06 N=69 R=-0.1102; 2025-07 N=82 R=-0.3492; 2025-08 N=28 R=0.3520; 2025-09 N=53 R=-0.1508; 2025-10 N=56 R=-0.3354; 2025-11 N=47 R=-0.8808; 2025-12 N=39 R=-0.4506; 2026-01 N=86 R=-0.9531; 2026-02 N=42 R=-0.9082; 2026-03 N=25 R=0.1534; 2026-04 N=27 R=-0.5585; 2026-05 N=91 R=-0.7182; 2026-06 N=38 R=-0.2368; 2026-07 N=61 R=0.1757; 2026-08 N=71 R=-0.6365; 2026-09 N=103 R=-0.4934; 2026-10 N=43 R=-1.1974
- F5_SOS_BAR: 2024-10 N=59 R=0.1061; 2024-11 N=191 R=-0.0575; 2024-12 N=215 R=-0.1353; 2025-01 N=204 R=-0.2682; 2025-02 N=117 R=-0.5094; 2025-03 N=172 R=-0.0774; 2025-04 N=234 R=0.0908; 2025-05 N=241 R=0.0645; 2025-06 N=280 R=-0.1468; 2025-07 N=284 R=-0.1753; 2025-08 N=163 R=-0.2457; 2025-09 N=233 R=0.0814; 2025-10 N=247 R=0.0062; 2025-11 N=197 R=-0.1919; 2025-12 N=206 R=0.0039; 2026-01 N=283 R=-0.3428; 2026-02 N=175 R=-0.1751; 2026-03 N=116 R=-0.3605; 2026-04 N=268 R=0.3602; 2026-05 N=249 R=-0.1404; 2026-06 N=309 R=-0.0402; 2026-07 N=276 R=-0.0107; 2026-08 N=275 R=-0.1621; 2026-09 N=276 R=-0.1662; 2026-10 N=140 R=-0.2852
- F6_SECTOR_DIVERGENCE_LEADER: 2024-10 N=42 R=0.2064; 2024-11 N=114 R=-0.1718; 2024-12 N=79 R=0.0130; 2025-01 N=208 R=-0.4637; 2025-02 N=49 R=-0.5702; 2025-03 N=196 R=-0.0385; 2025-04 N=131 R=-0.1628; 2025-05 N=74 R=0.0660; 2025-06 N=126 R=0.0123; 2025-07 N=123 R=-0.2454; 2025-08 N=216 R=-0.0635; 2025-09 N=119 R=-0.0217; 2025-10 N=179 R=-0.0439; 2025-11 N=190 R=-0.2625; 2025-12 N=178 R=-0.1763; 2026-01 N=103 R=-0.2818; 2026-02 N=169 R=-0.3423; 2026-03 N=137 R=-0.4048; 2026-04 N=445 R=0.4585; 2026-05 N=181 R=-0.0466; 2026-06 N=240 R=-0.1448; 2026-07 N=329 R=-0.1316; 2026-08 N=241 R=-0.2373; 2026-09 N=174 R=-0.2086; 2026-10 N=186 R=-0.5996

Missing twins by family (excluded from the grid): {'F1_SWEEP_RECLAIM': 10, 'F2_FVG_RETRACE': 19, 'F3_UNICORN': 0, 'F4_ORDER_BLOCK_RETEST': 46, 'F5_SOS_BAR': 20, 'F6_SECTOR_DIVERGENCE_LEADER': 20}
Void counts by reason: {'F1_SWEEP_RECLAIM': {'not_filled': 4928}, 'F2_FVG_RETRACE': {'not_filled': 4254, 'no day-2 bar': 1}, 'F3_UNICORN': {'not_filled': 112}, 'F4_ORDER_BLOCK_RETEST': {'not_filled': 6108, 'invalidated': 4}, 'F5_SOS_BAR': {'not_filled': 6426, 'price break (split/bonus/consolidation) inside the holding window': 8}, 'F6_SECTOR_DIVERGENCE_LEADER': {'not_filled': 9272, 'price break (split/bonus/consolidation) inside the holding window': 2}}

Exploratory exits (not corrected) are in edge_map.json under 'exploratory'.

