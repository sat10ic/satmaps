window.DECK = {
 "source": {
  "edge_map": "C:\\Users\\satta\\Downloads\\koreanguy\\SatMaps\\design\\data\\smc_poly\\edge_map.json",
  "dryrun": "C:\\Users\\satta\\Downloads\\koreanguy\\SatMaps\\design\\data\\smc_poly\\dryrun.json",
  "built_by": "orchestrator make_deck_data.py"
 },
 "window": {
  "start": "2024-10-28",
  "end": "2026-10-30",
  "holdoutStart": "2026-07-01"
 },
 "families": {
  "F1_SWEEP_RECLAIM": {
   "primary_exit": "hold5",
   "raw_signals": 4593,
   "fresh": 4500,
   "fill_status": {
    "filled": 2017,
    "not_filled": 2464,
    "invalidated": 0,
    "pending": 19
   },
   "scored_n": 2009,
   "pooled_mean_net_r": -0.2258,
   "paired_n": 1999,
   "pooled_mean_baseline_r": -0.1728,
   "mean_paired_delta": -0.0497,
   "paired_delta_ci95": [
    -0.122,
    0.023
   ],
   "win_rate": 0.3514,
   "holdout_n": 400,
   "holdout_pooled_mean_net_r": -0.2688,
   "missing_twins": 10,
   "voids": {
    "not_filled": 4928
   },
   "pending_primary": 8,
   "dryrun_fresh": 4500,
   "dryrun_raw": 4593
  },
  "F2_FVG_RETRACE": {
   "primary_exit": "tp1_be",
   "raw_signals": 6632,
   "fresh": 5918,
   "fill_status": {
    "filled": 3731,
    "not_filled": 2135,
    "invalidated": 0,
    "pending": 77
   },
   "scored_n": 3703,
   "pooled_mean_net_r": -0.2559,
   "paired_n": 3684,
   "pooled_mean_baseline_r": -0.3105,
   "mean_paired_delta": 0.0535,
   "paired_delta_ci95": [
    -0.041,
    0.152
   ],
   "win_rate": 0.2703,
   "holdout_n": 686,
   "holdout_pooled_mean_net_r": -0.3202,
   "missing_twins": 19,
   "voids": {
    "not_filled": 4254,
    "no day-2 bar": 1
   },
   "pending_primary": 10,
   "dryrun_fresh": 5943,
   "dryrun_raw": 6658
  },
  "F3_UNICORN": {
   "primary_exit": "tp1_be",
   "raw_signals": 121,
   "fresh": 121,
   "fill_status": {
    "filled": 61,
    "not_filled": 56,
    "invalidated": 0,
    "pending": 4
   },
   "scored_n": 60,
   "pooled_mean_net_r": -0.102,
   "paired_n": 60,
   "pooled_mean_baseline_r": 0.2541,
   "mean_paired_delta": -0.3561,
   "paired_delta_ci95": [
    -0.682,
    -0.073
   ],
   "win_rate": 0.5667,
   "holdout_n": 9,
   "holdout_pooled_mean_net_r": -0.6124,
   "missing_twins": 0,
   "voids": {
    "not_filled": 112
   },
   "pending_primary": 1,
   "dryrun_fresh": 121,
   "dryrun_raw": 121
  },
  "F4_ORDER_BLOCK_RETEST": {
   "primary_exit": "tp1_be",
   "raw_signals": 4552,
   "fresh": 4407,
   "fill_status": {
    "filled": 1308,
    "not_filled": 3061,
    "invalidated": 2,
    "pending": 45
   },
   "scored_n": 1303,
   "pooled_mean_net_r": -0.4306,
   "paired_n": 1257,
   "pooled_mean_baseline_r": -0.442,
   "mean_paired_delta": 0.0145,
   "paired_delta_ci95": [
    -0.168,
    0.206
   ],
   "win_rate": 0.145,
   "holdout_n": 278,
   "holdout_pooled_mean_net_r": -0.492,
   "missing_twins": 46,
   "voids": {
    "not_filled": 6108,
    "invalidated": 4
   },
   "pending_primary": 3,
   "dryrun_fresh": 4416,
   "dryrun_raw": 4561
  },
  "F5_SOS_BAR": {
   "primary_exit": "hold5",
   "raw_signals": 10387,
   "fresh": 8707,
   "fill_status": {
    "filled": 5507,
    "not_filled": 3225,
    "invalidated": 0,
    "pending": 6
   },
   "scored_n": 5410,
   "pooled_mean_net_r": -0.0972,
   "paired_n": 5390,
   "pooled_mean_baseline_r": -0.1098,
   "mean_paired_delta": 0.0136,
   "paired_delta_ci95": [
    -0.015,
    0.043
   ],
   "win_rate": 0.4226,
   "holdout_n": 967,
   "holdout_pooled_mean_net_r": -0.1379,
   "missing_twins": 20,
   "voids": {
    "not_filled": 6426,
    "price break (split/bonus/consolidation) inside the holding window": 8
   },
   "pending_primary": 70,
   "dryrun_fresh": 8738,
   "dryrun_raw": 10423
  },
  "F6_SECTOR_DIVERGENCE_LEADER": {
   "primary_exit": "hold5",
   "raw_signals": 27778,
   "fresh": 8913,
   "fill_status": {
    "filled": 4278,
    "not_filled": 4657,
    "invalidated": 0,
    "pending": 14
   },
   "scored_n": 4229,
   "pooled_mean_net_r": -0.1235,
   "paired_n": 4209,
   "pooled_mean_baseline_r": -0.1245,
   "mean_paired_delta": 0.0022,
   "paired_delta_ci95": [
    -0.042,
    0.05
   ],
   "win_rate": 0.3921,
   "holdout_n": 930,
   "holdout_pooled_mean_net_r": -0.267,
   "missing_twins": 20,
   "voids": {
    "not_filled": 9272,
    "price break (split/bonus/consolidation) inside the holding window": 2
   },
   "pending_primary": 32,
   "dryrun_fresh": 8949,
   "dryrun_raw": 27895
  }
 },
 "heat": {
  "F1_SWEEP_RECLAIM": {
   "label": "primary exit, development and holdout pooled",
   "sector_state_x_chop_er15": {
    "rows": [
     "leading",
     "neutral",
     "lagging"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      -0.07541452991452988,
      -0.0274522222222222,
      -0.3535456692913386
     ],
     [
      -0.016382781456953648,
      -0.16779062500000003,
      -0.2554996865203762
     ],
     [
      -0.43784230769230764,
      -0.04283985507246376,
      -0.24060771428571429
     ]
    ],
    "n": [
     [
      117,
      90,
      381
     ],
     [
      151,
      128,
      319
     ],
     [
      182,
      138,
      350
     ]
    ]
   },
   "regime_x_chop_er15": {
    "rows": [
     "FLUSH",
     "STRIKE",
     "RECOVERY",
     "NORMAL"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      0.4724023255813954,
      -0.7275263736263736,
      -0.15854561855670105
     ],
     [
      -0.54466,
      0.5898488095238095,
      -0.4109601503759399
     ],
     [
      -0.16248625000000003,
      0.016281012658227855,
      -0.4186498327759197
     ],
     [
      -0.37407647058823523,
      -0.21749999999999997,
      -0.2340107142857143
     ]
    ],
    "n": [
     [
      86,
      91,
      388
     ],
     [
      5,
      84,
      133
     ],
     [
      80,
      79,
      299
     ],
     [
      323,
      133,
      308
     ]
    ]
   }
  },
  "F2_FVG_RETRACE": {
   "label": "primary exit, development and holdout pooled",
   "sector_state_x_chop_er15": {
    "rows": [
     "leading",
     "neutral",
     "lagging"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      -0.22427645161290322,
      -0.003916723549488069,
      -0.3501378787878788
     ],
     [
      -0.16338606194690267,
      -0.17776951219512194,
      -0.3101124352331607
     ],
     [
      -0.43287022653721685,
      -0.2720678391959799,
      -0.3943543209876543
     ]
    ],
    "n": [
     [
      620,
      293,
      594
     ],
     [
      452,
      246,
      386
     ],
     [
      309,
      199,
      324
     ]
    ]
   },
   "regime_x_chop_er15": {
    "rows": [
     "FLUSH",
     "STRIKE",
     "RECOVERY",
     "NORMAL"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      0.4471400000000001,
      -0.4906333333333334,
      -0.8157253731343284
     ],
     [
      0.29234054054054054,
      -0.1006042553191489,
      -0.46074200000000004
     ],
     [
      -0.0061154061624650044,
      -0.05284904458598726,
      -0.41651521298174443
     ],
     [
      -0.3255069852941177,
      -0.17159513888888892,
      -0.23033935185185184
     ]
    ],
    "n": [
     [
      5,
      15,
      67
     ],
     [
      37,
      47,
      200
     ],
     [
      357,
      314,
      493
     ],
     [
      1088,
      432,
      648
     ]
    ]
   }
  },
  "F3_UNICORN": {
   "label": "primary exit, development and holdout pooled",
   "sector_state_x_chop_er15": {
    "rows": [
     "leading",
     "neutral",
     "lagging"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      -0.0938272727272727,
      0.17710000000000004,
      -0.1350166666666667
     ],
     [
      0.61075,
      null,
      -0.34623333333333334
     ],
     [
      0.11783636363636361,
      -0.75866,
      -0.4394857142857143
     ]
    ],
    "n": [
     [
      11,
      5,
      6
     ],
     [
      4,
      0,
      6
     ],
     [
      11,
      5,
      7
     ]
    ]
   },
   "regime_x_chop_er15": {
    "rows": [
     "FLUSH",
     "STRIKE",
     "RECOVERY",
     "NORMAL"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      null,
      null,
      null
     ],
     [
      1.3817,
      -1.042,
      -0.56064
     ],
     [
      0.2525545454545454,
      0.09065714285714288,
      -0.23129090909090913
     ],
     [
      -0.043347058823529426,
      -0.5788333333333333,
      -0.513575
     ]
    ],
    "n": [
     [
      0,
      0,
      0
     ],
     [
      1,
      1,
      5
     ],
     [
      11,
      7,
      11
     ],
     [
      17,
      3,
      4
     ]
    ]
   }
  },
  "F4_ORDER_BLOCK_RETEST": {
   "label": "primary exit, development and holdout pooled",
   "sector_state_x_chop_er15": {
    "rows": [
     "leading",
     "neutral",
     "lagging"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      -0.49864928229665073,
      -0.5954522123893806,
      -0.49236759999999996
     ],
     [
      -0.570258940397351,
      -0.3922457142857143,
      -0.2966946666666667
     ],
     [
      -0.5804010869565216,
      -0.42100606060606066,
      -0.1570028037383177
     ]
    ],
    "n": [
     [
      209,
      113,
      250
     ],
     [
      151,
      70,
      150
     ],
     [
      92,
      66,
      107
     ]
    ]
   },
   "regime_x_chop_er15": {
    "rows": [
     "FLUSH",
     "STRIKE",
     "RECOVERY",
     "NORMAL"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      -0.44189999999999996,
      -1.1747,
      0.11377741935483873
     ],
     [
      -0.35623999999999995,
      -0.1449923076923077,
      -0.2892113924050633
     ],
     [
      -0.3342601851851852,
      -0.6405357142857143,
      -0.5315539393939394
     ],
     [
      -0.5511043243243242,
      -0.2889900662251656,
      -0.3546797047970481
     ]
    ],
    "n": [
     [
      3,
      4,
      31
     ],
     [
      10,
      13,
      79
     ],
     [
      108,
      98,
      165
     ],
     [
      370,
      151,
      271
     ]
    ]
   }
  },
  "F5_SOS_BAR": {
   "label": "primary exit, development and holdout pooled",
   "sector_state_x_chop_er15": {
    "rows": [
     "leading",
     "neutral",
     "lagging"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      -0.06542286947141315,
      -0.09514939467312349,
      -0.17287706535141803
     ],
     [
      -0.017084971098265896,
      -0.056873063973063964,
      -0.15712562396006655
     ],
     [
      -0.014575849056603776,
      -0.04152868852459016,
      -0.17882189922480618
     ]
    ],
    "n": [
     [
      927,
      413,
      811
     ],
     [
      692,
      297,
      601
     ],
     [
      530,
      244,
      516
     ]
    ]
   },
   "regime_x_chop_er15": {
    "rows": [
     "FLUSH",
     "STRIKE",
     "RECOVERY",
     "NORMAL"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      0.34289765625,
      -0.23664545454545455,
      -0.14783125
     ],
     [
      0.2982578947368421,
      0.07594818181818182,
      -0.20436866096866094
     ],
     [
      0.09190100200400803,
      -0.08841490909090907,
      -0.18210320945945946
     ],
     [
      -0.12564810366624526,
      -0.08726866666666666,
      -0.16873471741637833
     ]
    ],
    "n": [
     [
      128,
      55,
      256
     ],
     [
      95,
      110,
      351
     ],
     [
      499,
      275,
      592
     ],
     [
      1582,
      600,
      867
     ]
    ]
   }
  },
  "F6_SECTOR_DIVERGENCE_LEADER": {
   "label": "primary exit, development and holdout pooled",
   "sector_state_x_chop_er15": {
    "rows": [
     "leading",
     "neutral",
     "lagging"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      0.014290151515151518,
      0.021643735224586288,
      -0.29192849162011175
     ],
     [
      -0.0783839316239316,
      -0.14158391420911529,
      -0.23826497695852533
     ],
     [
      -0.10893636363636361,
      0.031178453038674052,
      -0.32856957746478876
     ]
    ],
    "n": [
     [
      528,
      423,
      537
     ],
     [
      585,
      373,
      434
     ],
     [
      616,
      362,
      355
     ]
    ]
   },
   "regime_x_chop_er15": {
    "rows": [
     "FLUSH",
     "STRIKE",
     "RECOVERY",
     "NORMAL"
    ],
    "cols": [
     "CHOP",
     "MIXED",
     "TRENDING"
    ],
    "mean_net_r": [
     [
      0.3142947368421053,
      -0.534607142857143,
      -0.48517338709677416
     ],
     [
      -0.035719424460431665,
      0.4152643564356435,
      -0.35037624999999994
     ],
     [
      0.03505953654188949,
      -0.030813095238095247,
      -0.2870506702412869
     ],
     [
      -0.12538385826771653,
      -0.1677078313253012,
      -0.1962087378640777
     ]
    ],
    "n": [
     [
      19,
      42,
      124
     ],
     [
      139,
      202,
      320
     ],
     [
      561,
      420,
      373
     ],
     [
      1016,
      498,
      515
     ]
    ]
   }
  }
 },
 "monthly": {
  "F1_SWEEP_RECLAIM": [
   {
    "month": "2024-10",
    "n": 11,
    "mean_net_r": -0.1792
   },
   {
    "month": "2024-11",
    "n": 66,
    "mean_net_r": -0.08151363636363634
   },
   {
    "month": "2024-12",
    "n": 65,
    "mean_net_r": -0.44476923076923075
   },
   {
    "month": "2025-01",
    "n": 101,
    "mean_net_r": -0.33361386138613863
   },
   {
    "month": "2025-02",
    "n": 126,
    "mean_net_r": -0.753918253968254
   },
   {
    "month": "2025-03",
    "n": 48,
    "mean_net_r": 0.053149999999999996
   },
   {
    "month": "2025-04",
    "n": 71,
    "mean_net_r": 0.6474873239436622
   },
   {
    "month": "2025-05",
    "n": 42,
    "mean_net_r": 0.05148095238095241
   },
   {
    "month": "2025-06",
    "n": 77,
    "mean_net_r": -0.22999740259740253
   },
   {
    "month": "2025-07",
    "n": 69,
    "mean_net_r": -0.552559420289855
   },
   {
    "month": "2025-08",
    "n": 73,
    "mean_net_r": -0.24757397260273972
   },
   {
    "month": "2025-09",
    "n": 63,
    "mean_net_r": -0.20781587301587304
   },
   {
    "month": "2025-10",
    "n": 60,
    "mean_net_r": -0.051103333333333355
   },
   {
    "month": "2025-11",
    "n": 72,
    "mean_net_r": -0.4773152777777777
   },
   {
    "month": "2025-12",
    "n": 106,
    "mean_net_r": -0.1660075471698113
   },
   {
    "month": "2026-01",
    "n": 102,
    "mean_net_r": -0.6132303921568628
   },
   {
    "month": "2026-02",
    "n": 92,
    "mean_net_r": -0.054378260869565216
   },
   {
    "month": "2026-03",
    "n": 171,
    "mean_net_r": -0.4191450292397661
   },
   {
    "month": "2026-04",
    "n": 26,
    "mean_net_r": 1.1644923076923077
   },
   {
    "month": "2026-05",
    "n": 92,
    "mean_net_r": 0.0588195652173913
   },
   {
    "month": "2026-06",
    "n": 76,
    "mean_net_r": 0.18035263157894738
   },
   {
    "month": "2026-07",
    "n": 114,
    "mean_net_r": -0.09075614035087722
   },
   {
    "month": "2026-08",
    "n": 69,
    "mean_net_r": -0.4827927536231884
   },
   {
    "month": "2026-09",
    "n": 120,
    "mean_net_r": -0.12348166666666666
   },
   {
    "month": "2026-10",
    "n": 97,
    "mean_net_r": -0.5055896907216494
   }
  ],
  "F2_FVG_RETRACE": [
   {
    "month": "2024-10",
    "n": 33,
    "mean_net_r": 0.013845454545454576
   },
   {
    "month": "2024-11",
    "n": 143,
    "mean_net_r": -0.3384433566433565
   },
   {
    "month": "2024-12",
    "n": 172,
    "mean_net_r": -0.4971808139534884
   },
   {
    "month": "2025-01",
    "n": 180,
    "mean_net_r": -0.7142094444444445
   },
   {
    "month": "2025-02",
    "n": 102,
    "mean_net_r": -0.6120068627450981
   },
   {
    "month": "2025-03",
    "n": 173,
    "mean_net_r": -0.1897150289017341
   },
   {
    "month": "2025-04",
    "n": 121,
    "mean_net_r": -0.2455338842975207
   },
   {
    "month": "2025-05",
    "n": 101,
    "mean_net_r": 0.6926990099009901
   },
   {
    "month": "2025-06",
    "n": 197,
    "mean_net_r": -0.4324370558375635
   },
   {
    "month": "2025-07",
    "n": 186,
    "mean_net_r": -0.4382268817204301
   },
   {
    "month": "2025-08",
    "n": 123,
    "mean_net_r": -0.10240406504065043
   },
   {
    "month": "2025-09",
    "n": 173,
    "mean_net_r": -0.03133930635838148
   },
   {
    "month": "2025-10",
    "n": 179,
    "mean_net_r": -0.3151608938547486
   },
   {
    "month": "2025-11",
    "n": 138,
    "mean_net_r": 0.00013478260869569848
   },
   {
    "month": "2025-12",
    "n": 137,
    "mean_net_r": -0.1379226277372263
   },
   {
    "month": "2026-01",
    "n": 178,
    "mean_net_r": -0.4607528089887641
   },
   {
    "month": "2026-02",
    "n": 131,
    "mean_net_r": -0.6908190839694656
   },
   {
    "month": "2026-03",
    "n": 80,
    "mean_net_r": -0.18632624999999994
   },
   {
    "month": "2026-04",
    "n": 123,
    "mean_net_r": 0.5531048780487804
   },
   {
    "month": "2026-05",
    "n": 190,
    "mean_net_r": -0.13440894736842107
   },
   {
    "month": "2026-06",
    "n": 157,
    "mean_net_r": -0.03742356687898091
   },
   {
    "month": "2026-07",
    "n": 187,
    "mean_net_r": -0.004388770053475929
   },
   {
    "month": "2026-08",
    "n": 171,
    "mean_net_r": -0.19025263157894734
   },
   {
    "month": "2026-09",
    "n": 200,
    "mean_net_r": -0.45212800000000003
   },
   {
    "month": "2026-10",
    "n": 128,
    "mean_net_r": -0.7492640625
   }
  ],
  "F3_UNICORN": [
   {
    "month": "2024-10",
    "n": 1,
    "mean_net_r": -0.7699
   },
   {
    "month": "2024-11",
    "n": 2,
    "mean_net_r": 0.9108
   },
   {
    "month": "2024-12",
    "n": 1,
    "mean_net_r": -1.0514
   },
   {
    "month": "2025-01",
    "n": 3,
    "mean_net_r": -0.6603
   },
   {
    "month": "2025-02",
    "n": 2,
    "mean_net_r": -1.03845
   },
   {
    "month": "2025-03",
    "n": 3,
    "mean_net_r": -0.3168
   },
   {
    "month": "2025-04",
    "n": 5,
    "mean_net_r": 0.023960000000000002
   },
   {
    "month": "2025-06",
    "n": 5,
    "mean_net_r": 0.5040199999999999
   },
   {
    "month": "2025-08",
    "n": 1,
    "mean_net_r": 0.0629
   },
   {
    "month": "2025-09",
    "n": 3,
    "mean_net_r": 0.2368333333333333
   },
   {
    "month": "2025-10",
    "n": 4,
    "mean_net_r": -0.17222500000000002
   },
   {
    "month": "2025-11",
    "n": 3,
    "mean_net_r": -0.286
   },
   {
    "month": "2025-12",
    "n": 1,
    "mean_net_r": 0.2845
   },
   {
    "month": "2026-01",
    "n": 3,
    "mean_net_r": 0.3976333333333333
   },
   {
    "month": "2026-02",
    "n": 2,
    "mean_net_r": -1.14265
   },
   {
    "month": "2026-03",
    "n": 3,
    "mean_net_r": 0.022466666666666635
   },
   {
    "month": "2026-04",
    "n": 2,
    "mean_net_r": 0.6037499999999999
   },
   {
    "month": "2026-05",
    "n": 2,
    "mean_net_r": 0.15175
   },
   {
    "month": "2026-06",
    "n": 5,
    "mean_net_r": 0.35206
   },
   {
    "month": "2026-07",
    "n": 2,
    "mean_net_r": -0.8990500000000001
   },
   {
    "month": "2026-08",
    "n": 1,
    "mean_net_r": -1.0438
   },
   {
    "month": "2026-09",
    "n": 5,
    "mean_net_r": -0.69496
   },
   {
    "month": "2026-10",
    "n": 1,
    "mean_net_r": 0.8047
   }
  ],
  "F4_ORDER_BLOCK_RETEST": [
   {
    "month": "2024-10",
    "n": 7,
    "mean_net_r": -0.6435428571428572
   },
   {
    "month": "2024-11",
    "n": 39,
    "mean_net_r": -0.3556410256410256
   },
   {
    "month": "2024-12",
    "n": 63,
    "mean_net_r": -0.5449777777777779
   },
   {
    "month": "2025-01",
    "n": 75,
    "mean_net_r": -0.7499733333333333
   },
   {
    "month": "2025-02",
    "n": 48,
    "mean_net_r": -0.31535833333333346
   },
   {
    "month": "2025-03",
    "n": 45,
    "mean_net_r": -0.4293066666666667
   },
   {
    "month": "2025-04",
    "n": 51,
    "mean_net_r": -0.07129411764705884
   },
   {
    "month": "2025-05",
    "n": 14,
    "mean_net_r": 2.901685714285715
   },
   {
    "month": "2025-06",
    "n": 69,
    "mean_net_r": -0.11017971014492753
   },
   {
    "month": "2025-07",
    "n": 82,
    "mean_net_r": -0.3491536585365853
   },
   {
    "month": "2025-08",
    "n": 28,
    "mean_net_r": 0.3519892857142856
   },
   {
    "month": "2025-09",
    "n": 53,
    "mean_net_r": -0.1508245283018868
   },
   {
    "month": "2025-10",
    "n": 56,
    "mean_net_r": -0.33535714285714285
   },
   {
    "month": "2025-11",
    "n": 47,
    "mean_net_r": -0.8808234042553191
   },
   {
    "month": "2025-12",
    "n": 39,
    "mean_net_r": -0.4506076923076924
   },
   {
    "month": "2026-01",
    "n": 86,
    "mean_net_r": -0.9531383720930232
   },
   {
    "month": "2026-02",
    "n": 42,
    "mean_net_r": -0.9082166666666667
   },
   {
    "month": "2026-03",
    "n": 25,
    "mean_net_r": 0.15338400000000005
   },
   {
    "month": "2026-04",
    "n": 27,
    "mean_net_r": -0.5584814814814817
   },
   {
    "month": "2026-05",
    "n": 91,
    "mean_net_r": -0.7181769230769229
   },
   {
    "month": "2026-06",
    "n": 38,
    "mean_net_r": -0.23679999999999987
   },
   {
    "month": "2026-07",
    "n": 61,
    "mean_net_r": 0.17568196721311474
   },
   {
    "month": "2026-08",
    "n": 71,
    "mean_net_r": -0.6364605633802819
   },
   {
    "month": "2026-09",
    "n": 103,
    "mean_net_r": -0.49336796116504866
   },
   {
    "month": "2026-10",
    "n": 43,
    "mean_net_r": -1.1973627906976745
   }
  ],
  "F5_SOS_BAR": [
   {
    "month": "2024-10",
    "n": 59,
    "mean_net_r": 0.10606440677966102
   },
   {
    "month": "2024-11",
    "n": 191,
    "mean_net_r": -0.057473821989528794
   },
   {
    "month": "2024-12",
    "n": 215,
    "mean_net_r": -0.1353479069767442
   },
   {
    "month": "2025-01",
    "n": 204,
    "mean_net_r": -0.2682127450980392
   },
   {
    "month": "2025-02",
    "n": 117,
    "mean_net_r": -0.5094102564102564
   },
   {
    "month": "2025-03",
    "n": 172,
    "mean_net_r": -0.07741918604651163
   },
   {
    "month": "2025-04",
    "n": 234,
    "mean_net_r": 0.09080128205128206
   },
   {
    "month": "2025-05",
    "n": 241,
    "mean_net_r": 0.06453029045643152
   },
   {
    "month": "2025-06",
    "n": 280,
    "mean_net_r": -0.14680035714285716
   },
   {
    "month": "2025-07",
    "n": 284,
    "mean_net_r": -0.17527570422535213
   },
   {
    "month": "2025-08",
    "n": 163,
    "mean_net_r": -0.24571840490797545
   },
   {
    "month": "2025-09",
    "n": 233,
    "mean_net_r": 0.08143690987124465
   },
   {
    "month": "2025-10",
    "n": 247,
    "mean_net_r": 0.006225910931174094
   },
   {
    "month": "2025-11",
    "n": 197,
    "mean_net_r": -0.19190253807106594
   },
   {
    "month": "2025-12",
    "n": 206,
    "mean_net_r": 0.0039145631067961165
   },
   {
    "month": "2026-01",
    "n": 283,
    "mean_net_r": -0.34275265017667844
   },
   {
    "month": "2026-02",
    "n": 175,
    "mean_net_r": -0.17509314285714286
   },
   {
    "month": "2026-03",
    "n": 116,
    "mean_net_r": -0.36045775862068963
   },
   {
    "month": "2026-04",
    "n": 268,
    "mean_net_r": 0.36018582089552237
   },
   {
    "month": "2026-05",
    "n": 249,
    "mean_net_r": -0.14036345381526102
   },
   {
    "month": "2026-06",
    "n": 309,
    "mean_net_r": -0.04016699029126214
   },
   {
    "month": "2026-07",
    "n": 276,
    "mean_net_r": -0.010718115942028988
   },
   {
    "month": "2026-08",
    "n": 275,
    "mean_net_r": -0.1621130909090909
   },
   {
    "month": "2026-09",
    "n": 276,
    "mean_net_r": -0.16623260869565218
   },
   {
    "month": "2026-10",
    "n": 140,
    "mean_net_r": -0.28518499999999997
   }
  ],
  "F6_SECTOR_DIVERGENCE_LEADER": [
   {
    "month": "2024-10",
    "n": 42,
    "mean_net_r": 0.2063547619047619
   },
   {
    "month": "2024-11",
    "n": 114,
    "mean_net_r": -0.17176578947368423
   },
   {
    "month": "2024-12",
    "n": 79,
    "mean_net_r": 0.013044303797468354
   },
   {
    "month": "2025-01",
    "n": 208,
    "mean_net_r": -0.46374278846153855
   },
   {
    "month": "2025-02",
    "n": 49,
    "mean_net_r": -0.5701714285714286
   },
   {
    "month": "2025-03",
    "n": 196,
    "mean_net_r": -0.03848571428571428
   },
   {
    "month": "2025-04",
    "n": 131,
    "mean_net_r": -0.1628435114503817
   },
   {
    "month": "2025-05",
    "n": 74,
    "mean_net_r": 0.06602162162162159
   },
   {
    "month": "2025-06",
    "n": 126,
    "mean_net_r": 0.01228333333333334
   },
   {
    "month": "2025-07",
    "n": 123,
    "mean_net_r": -0.24540325203252034
   },
   {
    "month": "2025-08",
    "n": 216,
    "mean_net_r": -0.06353472222222224
   },
   {
    "month": "2025-09",
    "n": 119,
    "mean_net_r": -0.02166470588235294
   },
   {
    "month": "2025-10",
    "n": 179,
    "mean_net_r": -0.0438659217877095
   },
   {
    "month": "2025-11",
    "n": 190,
    "mean_net_r": -0.26254736842105264
   },
   {
    "month": "2025-12",
    "n": 178,
    "mean_net_r": -0.1762561797752809
   },
   {
    "month": "2026-01",
    "n": 103,
    "mean_net_r": -0.2817970873786408
   },
   {
    "month": "2026-02",
    "n": 169,
    "mean_net_r": -0.342284023668639
   },
   {
    "month": "2026-03",
    "n": 137,
    "mean_net_r": -0.40480510948905113
   },
   {
    "month": "2026-04",
    "n": 445,
    "mean_net_r": 0.45845325842696627
   },
   {
    "month": "2026-05",
    "n": 181,
    "mean_net_r": -0.04663149171270718
   },
   {
    "month": "2026-06",
    "n": 240,
    "mean_net_r": -0.14476291666666666
   },
   {
    "month": "2026-07",
    "n": 329,
    "mean_net_r": -0.13162948328267476
   },
   {
    "month": "2026-08",
    "n": 241,
    "mean_net_r": -0.2373340248962656
   },
   {
    "month": "2026-09",
    "n": 174,
    "mean_net_r": -0.20859942528735634
   },
   {
    "month": "2026-10",
    "n": 186,
    "mean_net_r": -0.5995935483870969
   }
  ]
 },
 "delivery_coverage": {
  "finite": 1122687,
  "total": 1229503,
  "pct": 0.9131
 },
 "missing_twins_by_family": {
  "F1_SWEEP_RECLAIM": 10,
  "F2_FVG_RETRACE": 19,
  "F3_UNICORN": 0,
  "F4_ORDER_BLOCK_RETEST": 46,
  "F5_SOS_BAR": 20,
  "F6_SECTOR_DIVERGENCE_LEADER": 20
 },
 "void_counts": {
  "F1_SWEEP_RECLAIM": {
   "not_filled": 4928
  },
  "F2_FVG_RETRACE": {
   "not_filled": 4254,
   "no day-2 bar": 1
  },
  "F3_UNICORN": {
   "not_filled": 112
  },
  "F4_ORDER_BLOCK_RETEST": {
   "not_filled": 6108,
   "invalidated": 4
  },
  "F5_SOS_BAR": {
   "not_filled": 6426,
   "price break (split/bonus/consolidation) inside the holding window": 8
  },
  "F6_SECTOR_DIVERGENCE_LEADER": {
   "not_filled": 9272,
   "price break (split/bonus/consolidation) inside the holding window": 2
  }
 },
 "cells": [
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rank_tier=clean_top_tier",
   "n": 3251,
   "mean_r": -0.082,
   "shrunk_r": -0.0953,
   "ci": [
    -0.171,
    0.023
   ],
   "paired_ci": [
    -0.03,
    0.073
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9512,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rank_tier=clean_top_tier",
   "n": 4367,
   "mean_r": -0.0893,
   "shrunk_r": -0.0928,
   "ci": [
    -0.139,
    -0.037
   ],
   "paired_ci": [
    -0.027,
    0.036
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=normal",
   "n": 3169,
   "mean_r": -0.0808,
   "shrunk_r": -0.0953,
   "ci": [
    -0.172,
    0.022
   ],
   "paired_ci": [
    -0.031,
    0.073
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9487,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=normal",
   "n": 4256,
   "mean_r": -0.0974,
   "shrunk_r": -0.0973,
   "ci": [
    -0.145,
    -0.049
   ],
   "paired_ci": [
    -0.03,
    0.033
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB",
   "n": 4182,
   "mean_r": -0.0901,
   "shrunk_r": -0.0928,
   "ci": [
    -0.139,
    -0.036
   ],
   "paired_ci": [
    -0.028,
    0.033
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "quant_trend=other",
   "n": 2882,
   "mean_r": -0.0874,
   "shrunk_r": -0.0953,
   "ci": [
    -0.19,
    0.022
   ],
   "paired_ci": [
    -0.046,
    0.062
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.947,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "quant_trend=other",
   "n": 3878,
   "mean_r": -0.0934,
   "shrunk_r": -0.0928,
   "ci": [
    -0.146,
    -0.04
   ],
   "paired_ci": [
    -0.04,
    0.03
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "fno=cash",
   "n": 3068,
   "mean_r": -0.0931,
   "shrunk_r": -0.0928,
   "ci": [
    -0.144,
    -0.041
   ],
   "paired_ci": [
    -0.033,
    0.045
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "fno=cash",
   "n": 2164,
   "mean_r": -0.0994,
   "shrunk_r": -0.0953,
   "ci": [
    -0.196,
    0.004
   ],
   "paired_ci": [
    -0.043,
    0.065
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9743,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "rsi2_band=normal",
   "n": 2959,
   "mean_r": -0.2628,
   "shrunk_r": -0.2474,
   "ci": [
    -0.365,
    -0.17
   ],
   "paired_ci": [
    -0.078,
    0.135
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "rank_tier=clean_top_tier",
   "n": 2959,
   "mean_r": -0.2628,
   "shrunk_r": -0.2474,
   "ci": [
    -0.365,
    -0.17
   ],
   "paired_ci": [
    -0.078,
    0.135
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1",
   "n": 2892,
   "mean_r": -0.0828,
   "shrunk_r": -0.0928,
   "ci": [
    -0.138,
    -0.024
   ],
   "paired_ci": [
    -0.053,
    0.02
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9978,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST",
   "n": 1521,
   "mean_r": -0.1086,
   "shrunk_r": -0.0953,
   "ci": [
    -0.189,
    -0.032
   ],
   "paired_ci": [
    -0.053,
    0.082
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9966,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=10to50cr",
   "n": 2579,
   "mean_r": -0.1026,
   "shrunk_r": -0.0928,
   "ci": [
    -0.154,
    -0.046
   ],
   "paired_ci": [
    -0.045,
    0.038
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "quant_trend=other",
   "n": 2657,
   "mean_r": -0.2832,
   "shrunk_r": -0.275,
   "ci": [
    -0.393,
    -0.181
   ],
   "paired_ci": [
    -0.155,
    0.1
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=10to50cr",
   "n": 1770,
   "mean_r": -0.1179,
   "shrunk_r": -0.0963,
   "ci": [
    -0.216,
    -0.027
   ],
   "paired_ci": [
    -0.041,
    0.076
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9928,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "ddr20=resilient",
   "n": 1869,
   "mean_r": -0.0462,
   "shrunk_r": -0.0884,
   "ci": [
    -0.134,
    0.055
   ],
   "paired_ci": [
    -0.019,
    0.107
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8313,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1",
   "n": 1844,
   "mean_r": -0.0741,
   "shrunk_r": -0.0953,
   "ci": [
    -0.196,
    0.064
   ],
   "paired_ci": [
    -0.065,
    0.095
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8679,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=NORMAL",
   "n": 2420,
   "mean_r": -0.1332,
   "shrunk_r": -0.0928,
   "ci": [
    -0.187,
    -0.078
   ],
   "paired_ci": [
    -0.011,
    0.07
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "ddr20=resilient",
   "n": 2376,
   "mean_r": -0.0765,
   "shrunk_r": -0.0928,
   "ci": [
    -0.126,
    -0.02
   ],
   "paired_ci": [
    -0.046,
    0.045
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9977,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rank_tier=clean_top_tier",
   "n": 1593,
   "mean_r": -0.2172,
   "shrunk_r": -0.2013,
   "ci": [
    -0.367,
    -0.057
   ],
   "paired_ci": [
    -0.112,
    0.053
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.997,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "rsi2_band=normal",
   "n": 970,
   "mean_r": -0.4018,
   "shrunk_r": -0.315,
   "ci": [
    -0.561,
    -0.22
   ],
   "paired_ci": [
    -0.165,
    0.278
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "rank_tier=clean_top_tier",
   "n": 970,
   "mean_r": -0.4018,
   "shrunk_r": -0.315,
   "ci": [
    -0.561,
    -0.22
   ],
   "paired_ci": [
    -0.165,
    0.278
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "quant_trend=other",
   "n": 1538,
   "mean_r": -0.2227,
   "shrunk_r": -0.2013,
   "ci": [
    -0.372,
    -0.049
   ],
   "paired_ci": [
    -0.117,
    0.04
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9966,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=NORMAL",
   "n": 1522,
   "mean_r": -0.168,
   "shrunk_r": -0.1621,
   "ci": [
    -0.261,
    -0.079
   ],
   "paired_ci": [
    -0.04,
    0.077
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST",
   "n": 2227,
   "mean_r": -0.2894,
   "shrunk_r": -0.2474,
   "ci": [
    -0.39,
    -0.181
   ],
   "paired_ci": [
    -0.107,
    0.169
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "fno=cash",
   "n": 2013,
   "mean_r": -0.273,
   "shrunk_r": -0.2474,
   "ci": [
    -0.388,
    -0.161
   ],
   "paired_ci": [
    -0.075,
    0.166
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "ddr20=weak",
   "n": 1991,
   "mean_r": -0.1046,
   "shrunk_r": -0.0928,
   "ci": [
    -0.165,
    -0.043
   ],
   "paired_ci": [
    -0.033,
    0.05
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9996,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "ddr20=weak",
   "n": 1382,
   "mean_r": -0.1303,
   "shrunk_r": -0.0989,
   "ci": [
    -0.236,
    -0.005
   ],
   "paired_ci": [
    -0.083,
    0.063
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9865,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1",
   "n": 1891,
   "mean_r": -0.2568,
   "shrunk_r": -0.2474,
   "ci": [
    -0.379,
    -0.124
   ],
   "paired_ci": [
    -0.135,
    0.124
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "quant_trend=other",
   "n": 872,
   "mean_r": -0.4083,
   "shrunk_r": -0.315,
   "ci": [
    -0.583,
    -0.229
   ],
   "paired_ci": [
    -0.179,
    0.295
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=ge50cr",
   "n": 1481,
   "mean_r": -0.039,
   "shrunk_r": -0.0937,
   "ci": [
    -0.148,
    0.083
   ],
   "paired_ci": [
    -0.046,
    0.101
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.746,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING",
   "n": 1558,
   "mean_r": -0.1675,
   "shrunk_r": -0.148,
   "ci": [
    -0.238,
    -0.104
   ],
   "paired_ci": [
    -0.077,
    0.023
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no",
   "n": 1331,
   "mean_r": -0.2163,
   "shrunk_r": -0.2013,
   "ci": [
    -0.379,
    -0.058
   ],
   "paired_ci": [
    -0.11,
    0.071
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9959,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1",
   "n": 1314,
   "mean_r": -0.2258,
   "shrunk_r": -0.2013,
   "ci": [
    -0.375,
    -0.071
   ],
   "paired_ci": [
    -0.137,
    0.066
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9982,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP",
   "n": 1281,
   "mean_r": -0.001,
   "shrunk_r": -0.0234,
   "ci": [
    -0.103,
    0.088
   ],
   "paired_ci": [
    -0.042,
    0.095
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5083,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=NORMAL",
   "n": 1765,
   "mean_r": -0.316,
   "shrunk_r": -0.3086,
   "ci": [
    -0.442,
    -0.191
   ],
   "paired_ci": [
    -0.046,
    0.259
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=ge50cr",
   "n": 1788,
   "mean_r": -0.0701,
   "shrunk_r": -0.0928,
   "ci": [
    -0.126,
    -0.008
   ],
   "paired_ci": [
    -0.034,
    0.058
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.99,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB",
   "n": 723,
   "mean_r": -0.4423,
   "shrunk_r": -0.315,
   "ci": [
    -0.61,
    -0.271
   ],
   "paired_ci": [
    -0.271,
    0.243
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "sector_state=leading",
   "n": 1755,
   "mean_r": -0.0985,
   "shrunk_r": -0.0928,
   "ci": [
    -0.164,
    -0.034
   ],
   "paired_ci": [
    -0.047,
    0.063
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9985,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP",
   "n": 1869,
   "mean_r": -0.0253,
   "shrunk_r": -0.0516,
   "ci": [
    -0.114,
    0.07
   ],
   "paired_ci": [
    -0.029,
    0.08
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7049,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=10to50cr",
   "n": 1647,
   "mean_r": -0.3108,
   "shrunk_r": -0.2655,
   "ci": [
    -0.422,
    -0.195
   ],
   "paired_ci": [
    -0.084,
    0.172
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING",
   "n": 925,
   "mean_r": -0.2341,
   "shrunk_r": -0.1971,
   "ci": [
    -0.334,
    -0.132
   ],
   "paired_ci": [
    -0.064,
    0.088
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "ddr20=resilient",
   "n": 1553,
   "mean_r": -0.1562,
   "shrunk_r": -0.17,
   "ci": [
    -0.273,
    -0.04
   ],
   "paired_ci": [
    -0.003,
    0.279
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9957,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "fno=cash",
   "n": 1054,
   "mean_r": -0.2841,
   "shrunk_r": -0.2537,
   "ci": [
    -0.444,
    -0.117
   ],
   "paired_ci": [
    -0.176,
    0.056
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "fno=cash",
   "n": 663,
   "mean_r": -0.4956,
   "shrunk_r": -0.4411,
   "ci": [
    -0.695,
    -0.288
   ],
   "paired_ci": [
    -0.187,
    0.343
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "sector_state=leading",
   "n": 1186,
   "mean_r": -0.048,
   "shrunk_r": -0.0953,
   "ci": [
    -0.16,
    0.075
   ],
   "paired_ci": [
    -0.007,
    0.159
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7884,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "sector_state=neutral",
   "n": 1051,
   "mean_r": -0.1076,
   "shrunk_r": -0.0953,
   "ci": [
    -0.197,
    -0.021
   ],
   "paired_ci": [
    -0.113,
    0.035
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9917,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "sector_state=lagging",
   "n": 998,
   "mean_r": -0.0891,
   "shrunk_r": -0.0953,
   "ci": [
    -0.206,
    0.042
   ],
   "paired_ci": [
    -0.057,
    0.104
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9204,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=RECOVERY",
   "n": 1134,
   "mean_r": 0.0069,
   "shrunk_r": -0.0059,
   "ci": [
    -0.115,
    0.113
   ],
   "paired_ci": [
    -0.066,
    0.1
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4525,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST",
   "n": 768,
   "mean_r": -0.2751,
   "shrunk_r": -0.2013,
   "ci": [
    -0.427,
    -0.119
   ],
   "paired_ci": [
    -0.148,
    0.095
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "ddr20=weak",
   "n": 981,
   "mean_r": -0.2163,
   "shrunk_r": -0.2013,
   "ci": [
    -0.39,
    -0.038
   ],
   "paired_ci": [
    -0.099,
    0.148
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.992,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1",
   "n": 617,
   "mean_r": -0.4477,
   "shrunk_r": -0.315,
   "ci": [
    -0.655,
    -0.229
   ],
   "paired_ci": [
    -0.3,
    0.262
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "ddr20=weak",
   "n": 1406,
   "mean_r": -0.3805,
   "shrunk_r": -0.3546,
   "ci": [
    -0.521,
    -0.247
   ],
   "paired_ci": [
    -0.263,
    0.083
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=ge50cr",
   "n": 1312,
   "mean_r": -0.2026,
   "shrunk_r": -0.2385,
   "ci": [
    -0.349,
    -0.067
   ],
   "paired_ci": [
    -0.172,
    0.209
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9976,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=NORMAL",
   "n": 598,
   "mean_r": -0.4201,
   "shrunk_r": -0.315,
   "ci": [
    -0.636,
    -0.192
   ],
   "paired_ci": [
    -0.078,
    0.442
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING",
   "n": 828,
   "mean_r": -0.2932,
   "shrunk_r": -0.2013,
   "ci": [
    -0.452,
    -0.114
   ],
   "paired_ci": [
    -0.094,
    0.09
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "fno=fno",
   "n": 1087,
   "mean_r": -0.0473,
   "shrunk_r": -0.0953,
   "ci": [
    -0.153,
    0.085
   ],
   "paired_ci": [
    -0.047,
    0.142
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7822,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=10to50cr",
   "n": 903,
   "mean_r": -0.2958,
   "shrunk_r": -0.2543,
   "ci": [
    -0.468,
    -0.122
   ],
   "paired_ci": [
    -0.187,
    0.074
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9996,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "ddr20=resilient",
   "n": 587,
   "mean_r": -0.2141,
   "shrunk_r": -0.2284,
   "ci": [
    -0.457,
    0.05
   ],
   "paired_ci": [
    -0.056,
    0.549
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9511,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP",
   "n": 1196,
   "mean_r": -0.2911,
   "shrunk_r": -0.2597,
   "ci": [
    -0.461,
    -0.105
   ],
   "paired_ci": [
    -0.169,
    0.263
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9993,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "sector_state=neutral",
   "n": 1251,
   "mean_r": -0.0762,
   "shrunk_r": -0.0928,
   "ci": [
    -0.138,
    -0.011
   ],
   "paired_ci": [
    -0.044,
    0.072
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9907,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=10to50cr",
   "n": 562,
   "mean_r": -0.6621,
   "shrunk_r": -0.6416,
   "ci": [
    -0.859,
    -0.462
   ],
   "paired_ci": [
    -0.344,
    0.176
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB",
   "n": 1460,
   "mean_r": -0.0444,
   "shrunk_r": -0.0953,
   "ci": [
    -0.181,
    0.122
   ],
   "paired_ci": [
    -0.042,
    0.097
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7172,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2",
   "n": 877,
   "mean_r": -0.1232,
   "shrunk_r": -0.0953,
   "ci": [
    -0.203,
    -0.037
   ],
   "paired_ci": [
    -0.05,
    0.113
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9982,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "sector_state=leading",
   "n": 1203,
   "mean_r": -0.245,
   "shrunk_r": -0.2464,
   "ci": [
    -0.369,
    -0.107
   ],
   "paired_ci": [
    -0.116,
    0.217
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=normal",
   "n": 954,
   "mean_r": -0.19,
   "shrunk_r": -0.2013,
   "ci": [
    -0.335,
    -0.049
   ],
   "paired_ci": [
    -0.162,
    0.04
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9954,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "fno=fno",
   "n": 1299,
   "mean_r": -0.0802,
   "shrunk_r": -0.0928,
   "ci": [
    -0.138,
    -0.014
   ],
   "paired_ci": [
    -0.048,
    0.057
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9944,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=RECOVERY",
   "n": 1162,
   "mean_r": -0.0383,
   "shrunk_r": -0.0928,
   "ci": [
    -0.131,
    0.052
   ],
   "paired_ci": [
    -0.091,
    0.053
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7942,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED",
   "n": 1045,
   "mean_r": -0.0465,
   "shrunk_r": -0.0811,
   "ci": [
    -0.3,
    0.231
   ],
   "paired_ci": [
    -0.088,
    0.154
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6344,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "sector_state=lagging",
   "n": 1026,
   "mean_r": -0.0805,
   "shrunk_r": -0.0928,
   "ci": [
    -0.145,
    -0.016
   ],
   "paired_ci": [
    -0.054,
    0.062
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9928,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=washout_lt10",
   "n": 639,
   "mean_r": -0.2577,
   "shrunk_r": -0.2013,
   "ci": [
    -0.444,
    -0.064
   ],
   "paired_ci": [
    -0.113,
    0.13
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9961,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING",
   "n": 1043,
   "mean_r": -0.3234,
   "shrunk_r": -0.2839,
   "ci": [
    -0.43,
    -0.213
   ],
   "paired_ci": [
    -0.118,
    0.164
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP",
   "n": 374,
   "mean_r": -0.5554,
   "shrunk_r": -0.3177,
   "ci": [
    -0.807,
    -0.276
   ],
   "paired_ci": [
    0.05,
    0.597
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2",
   "n": 1008,
   "mean_r": -0.097,
   "shrunk_r": -0.0928,
   "ci": [
    -0.162,
    -0.035
   ],
   "paired_ci": [
    -0.013,
    0.112
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9986,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=RECOVERY",
   "n": 928,
   "mean_r": -0.1475,
   "shrunk_r": -0.1693,
   "ci": [
    -0.311,
    0.043
   ],
   "paired_ci": [
    -0.222,
    0.143
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9488,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=ge50cr",
   "n": 408,
   "mean_r": -0.0432,
   "shrunk_r": -0.0762,
   "ci": [
    -0.328,
    0.273
   ],
   "paired_ci": [
    -0.165,
    0.581
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.611,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "sector_state=leading",
   "n": 420,
   "mean_r": -0.4882,
   "shrunk_r": -0.315,
   "ci": [
    -0.711,
    -0.234
   ],
   "paired_ci": [
    -0.543,
    0.169
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "fno=fno",
   "n": 946,
   "mean_r": -0.2412,
   "shrunk_r": -0.2474,
   "ci": [
    -0.397,
    -0.083
   ],
   "paired_ci": [
    -0.246,
    0.218
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9987,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=ge50cr",
   "n": 690,
   "mean_r": -0.1143,
   "shrunk_r": -0.1533,
   "ci": [
    -0.283,
    0.056
   ],
   "paired_ci": [
    -0.09,
    0.098
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.907,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "ddr20=weak",
   "n": 383,
   "mean_r": -0.6894,
   "shrunk_r": -0.6525,
   "ci": [
    -0.896,
    -0.473
   ],
   "paired_ci": [
    -0.576,
    0.082
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=NORMAL",
   "n": 555,
   "mean_r": -0.2987,
   "shrunk_r": -0.2013,
   "ci": [
    -0.469,
    -0.14
   ],
   "paired_ci": [
    -0.126,
    0.145
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "sector_state=neutral",
   "n": 852,
   "mean_r": -0.2245,
   "shrunk_r": -0.2402,
   "ci": [
    -0.393,
    -0.059
   ],
   "paired_ci": [
    -0.155,
    0.231
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9958,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB",
   "n": 692,
   "mean_r": -0.1724,
   "shrunk_r": -0.2474,
   "ci": [
    -0.333,
    -0.001
   ],
   "paired_ci": [
    -0.237,
    0.187
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9791,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "ddr20=resilient",
   "n": 612,
   "mean_r": -0.2186,
   "shrunk_r": -0.2013,
   "ci": [
    -0.361,
    -0.081
   ],
   "paired_ci": [
    -0.218,
    0.012
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9989,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED",
   "n": 940,
   "mean_r": -0.0869,
   "shrunk_r": -0.0893,
   "ci": [
    -0.179,
    -0.001
   ],
   "paired_ci": [
    -0.047,
    0.089
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9722,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "sector_state=lagging",
   "n": 527,
   "mean_r": -0.244,
   "shrunk_r": -0.2013,
   "ci": [
    -0.392,
    -0.086
   ],
   "paired_ci": [
    -0.126,
    0.134
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9991,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING",
   "n": 372,
   "mean_r": -0.2388,
   "shrunk_r": -0.3143,
   "ci": [
    -0.506,
    0.065
   ],
   "paired_ci": [
    -0.56,
    0.271
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9495,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3",
   "n": 530,
   "mean_r": -0.0413,
   "shrunk_r": -0.0953,
   "ci": [
    -0.147,
    0.052
   ],
   "paired_ci": [
    -0.056,
    0.124
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.792,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=STRIKE",
   "n": 461,
   "mean_r": 0.0805,
   "shrunk_r": -0.0539,
   "ci": [
    -0.326,
    0.577
   ],
   "paired_ci": [
    -0.138,
    0.299
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3634,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "fno=fno",
   "n": 539,
   "mean_r": -0.0864,
   "shrunk_r": -0.1296,
   "ci": [
    -0.254,
    0.064
   ],
   "paired_ci": [
    -0.088,
    0.137
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8566,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2",
   "n": 703,
   "mean_r": -0.2547,
   "shrunk_r": -0.2474,
   "ci": [
    -0.403,
    -0.093
   ],
   "paired_ci": [
    -0.217,
    0.159
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "sector_state=lagging",
   "n": 663,
   "mean_r": -0.3998,
   "shrunk_r": -0.311,
   "ci": [
    -0.541,
    -0.271
   ],
   "paired_ci": [
    -0.234,
    0.123
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "fno=fno",
   "n": 307,
   "mean_r": -0.1992,
   "shrunk_r": -0.2622,
   "ci": [
    -0.507,
    0.175
   ],
   "paired_ci": [
    -0.423,
    0.351
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8739,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "sector_state=neutral",
   "n": 451,
   "mean_r": -0.1291,
   "shrunk_r": -0.2013,
   "ci": [
    -0.312,
    0.062
   ],
   "paired_ci": [
    -0.144,
    0.15
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.912,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "sector_state=leading",
   "n": 482,
   "mean_r": -0.2447,
   "shrunk_r": -0.2013,
   "ci": [
    -0.434,
    -0.053
   ],
   "paired_ci": [
    -0.248,
    0.076
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9941,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=RECOVERY",
   "n": 280,
   "mean_r": -0.4863,
   "shrunk_r": -0.315,
   "ci": [
    -0.753,
    -0.176
   ],
   "paired_ci": [
    -0.524,
    0.168
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "sector_state=neutral",
   "n": 272,
   "mean_r": -0.4002,
   "shrunk_r": -0.315,
   "ci": [
    -0.689,
    -0.071
   ],
   "paired_ci": [
    -0.075,
    0.594
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9944,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED",
   "n": 720,
   "mean_r": -0.128,
   "shrunk_r": -0.2235,
   "ci": [
    -0.344,
    0.077
   ],
   "paired_ci": [
    -0.217,
    0.212
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8834,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=FLUSH",
   "n": 480,
   "mean_r": -0.2178,
   "shrunk_r": -0.2013,
   "ci": [
    -0.579,
    0.16
   ],
   "paired_ci": [
    -0.143,
    0.114
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8761,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=RECOVERY",
   "n": 374,
   "mean_r": -0.234,
   "shrunk_r": -0.2013,
   "ci": [
    -0.446,
    -0.038
   ],
   "paired_ci": [
    -0.306,
    0.018
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9877,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "quant_trend=smooth_fip_clenow",
   "n": 369,
   "mean_r": -0.0393,
   "shrunk_r": -0.0953,
   "ci": [
    -0.145,
    0.069
   ],
   "paired_ci": [
    0.006,
    0.246
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7641,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2",
   "n": 239,
   "mean_r": -0.3112,
   "shrunk_r": -0.315,
   "ci": [
    -0.638,
    0.034
   ],
   "paired_ci": [
    -0.296,
    0.614
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9652,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP",
   "n": 408,
   "mean_r": -0.1749,
   "shrunk_r": -0.2013,
   "ci": [
    -0.484,
    0.132
   ],
   "paired_ci": [
    -0.231,
    0.168
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8671,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB",
   "n": 626,
   "mean_r": -0.1346,
   "shrunk_r": -0.2013,
   "ci": [
    -0.341,
    0.079
   ],
   "paired_ci": [
    -0.175,
    0.077
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8954,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "quant_trend=smooth_fip_clenow",
   "n": 489,
   "mean_r": -0.0564,
   "shrunk_r": -0.0928,
   "ci": [
    -0.142,
    0.026
   ],
   "paired_ci": [
    -0.008,
    0.189
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9059,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "sector_state=lagging",
   "n": 199,
   "mean_r": -0.3792,
   "shrunk_r": -0.315,
   "ci": [
    -0.774,
    0.04
   ],
   "paired_ci": [
    -0.424,
    0.572
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9661,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST",
   "n": 241,
   "mean_r": -0.3169,
   "shrunk_r": -0.315,
   "ci": [
    -0.682,
    0.096
   ],
   "paired_ci": [
    -0.219,
    0.704
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9448,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=STRIKE",
   "n": 409,
   "mean_r": -0.0137,
   "shrunk_r": -0.0928,
   "ci": [
    -0.17,
    0.142
   ],
   "paired_ci": [
    -0.079,
    0.085
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5685,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED",
   "n": 224,
   "mean_r": -0.4159,
   "shrunk_r": -0.3156,
   "ci": [
    -0.769,
    -0.045
   ],
   "paired_ci": [
    -0.55,
    0.4
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9878,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3",
   "n": 467,
   "mean_r": -0.1132,
   "shrunk_r": -0.0928,
   "ci": [
    -0.2,
    -0.026
   ],
   "paired_ci": [
    -0.048,
    0.137
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9946,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET",
   "n": 270,
   "mean_r": -0.1353,
   "shrunk_r": -0.0953,
   "ci": [
    -0.308,
    0.059
   ],
   "paired_ci": [
    -0.141,
    0.234
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9257,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes",
   "n": 252,
   "mean_r": -0.2106,
   "shrunk_r": -0.2013,
   "ci": [
    -0.397,
    -0.033
   ],
   "paired_ci": [
    -0.371,
    0.127
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9883,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED",
   "n": 357,
   "mean_r": -0.0894,
   "shrunk_r": -0.2013,
   "ci": [
    -0.444,
    0.247
   ],
   "paired_ci": [
    -0.26,
    0.043
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9198,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "quant_trend=smooth_fip_clenow",
   "n": 302,
   "mean_r": -0.0837,
   "shrunk_r": -0.1855,
   "ci": [
    -0.322,
    0.17
   ],
   "paired_ci": [
    0.129,
    0.787
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7476,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3",
   "n": 365,
   "mean_r": -0.3094,
   "shrunk_r": -0.2474,
   "ci": [
    -0.487,
    -0.118
   ],
   "paired_ci": [
    -0.045,
    0.659
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=FLUSH",
   "n": 376,
   "mean_r": -0.0463,
   "shrunk_r": -0.0928,
   "ci": [
    -0.367,
    0.193
   ],
   "paired_ci": [
    -0.229,
    -0.007
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9814,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2",
   "n": 232,
   "mean_r": -0.1658,
   "shrunk_r": -0.2013,
   "ci": [
    -0.389,
    0.049
   ],
   "paired_ci": [
    -0.145,
    0.273
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9311,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET",
   "n": 199,
   "mean_r": -0.2538,
   "shrunk_r": -0.2013,
   "ci": [
    -0.463,
    -0.039
   ],
   "paired_ci": [
    -0.238,
    0.217
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9905,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST",
   "n": 179,
   "mean_r": -0.079,
   "shrunk_r": -0.0928,
   "ci": [
    -0.196,
    0.05
   ],
   "paired_ci": [
    -0.112,
    0.183
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8961,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "quant_trend=smooth_fip_clenow",
   "n": 98,
   "mean_r": -0.3439,
   "shrunk_r": -0.315,
   "ci": [
    -0.823,
    0.24
   ],
   "paired_ci": [
    -0.857,
    0.793
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8976,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3",
   "n": 114,
   "mean_r": -0.3431,
   "shrunk_r": -0.315,
   "ci": [
    -0.803,
    0.238
   ],
   "paired_ci": [
    -0.361,
    0.728
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9018,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=FLUSH",
   "n": 134,
   "mean_r": -0.4159,
   "shrunk_r": -0.2423,
   "ci": [
    -0.689,
    -0.061
   ],
   "paired_ci": [
    -0.351,
    0.129
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9953,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=STRIKE",
   "n": 205,
   "mean_r": -0.2082,
   "shrunk_r": -0.2211,
   "ci": [
    -0.463,
    0.053
   ],
   "paired_ci": [
    -0.601,
    0.095
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9431,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=STRIKE",
   "n": 184,
   "mean_r": 0.0646,
   "shrunk_r": -0.2013,
   "ci": [
    -0.424,
    0.456
   ],
   "paired_ci": [
    -0.229,
    0.297
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=washout_lt10",
   "n": 82,
   "mean_r": -0.1276,
   "shrunk_r": -0.0953,
   "ci": [
    -0.4,
    0.147
   ],
   "paired_ci": [
    -0.313,
    0.34
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8198,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=STRIKE",
   "n": 61,
   "mean_r": 0.1365,
   "shrunk_r": -0.315,
   "ci": [
    -0.56,
    0.74
   ],
   "paired_ci": [
    -1.162,
    1.19
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4907,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=washout_lt10",
   "n": 111,
   "mean_r": 0.2219,
   "shrunk_r": 0.1111,
   "ci": [
    -0.16,
    0.408
   ],
   "paired_ci": [
    -0.045,
    0.349
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.0652,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "quant_trend=smooth_fip_clenow",
   "n": 55,
   "mean_r": -0.063,
   "shrunk_r": -0.2013,
   "ci": [
    -0.354,
    0.241
   ],
   "paired_ci": [
    -0.308,
    0.538
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.661,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3",
   "n": 47,
   "mean_r": -0.2304,
   "shrunk_r": -0.2013,
   "ci": [
    -0.549,
    0.067
   ],
   "paired_ci": [
    -0.747,
    0.188
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9287,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "rsi2_band=normal",
   "n": 49,
   "mean_r": -0.0361,
   "shrunk_r": -0.1002,
   "ci": [
    -0.256,
    0.183
   ],
   "paired_ci": [
    -0.681,
    -0.029
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9836,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "rank_tier=clean_top_tier",
   "n": 49,
   "mean_r": -0.0361,
   "shrunk_r": -0.1002,
   "ci": [
    -0.256,
    0.183
   ],
   "paired_ci": [
    -0.681,
    -0.029
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9836,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "quant_trend=other",
   "n": 47,
   "mean_r": -0.0433,
   "shrunk_r": -0.1002,
   "ci": [
    -0.279,
    0.195
   ],
   "paired_ci": [
    -0.709,
    -0.017
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9801,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=FLUSH",
   "n": 61,
   "mean_r": -0.6632,
   "shrunk_r": -0.429,
   "ci": [
    -1.058,
    -0.253
   ],
   "paired_ci": [
    -0.779,
    0.149
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "confluence=le1",
   "n": 45,
   "mean_r": -0.0084,
   "shrunk_r": -0.1002,
   "ci": [
    -0.236,
    0.223
   ],
   "paired_ci": [
    -0.784,
    -0.066
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9898,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=FLUSH",
   "n": 31,
   "mean_r": -0.3442,
   "shrunk_r": -0.315,
   "ci": [
    -1.165,
    0.741
   ],
   "paired_ci": [
    -3.212,
    0.929
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8601,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "fno=cash",
   "n": 30,
   "mean_r": 0.0056,
   "shrunk_r": -0.1002,
   "ci": [
    -0.27,
    0.278
   ],
   "paired_ci": [
    -0.69,
    -0.0
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.975,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "footprint_cls=ACCUM_ABSORB",
   "n": 25,
   "mean_r": -0.122,
   "shrunk_r": -0.1002,
   "ci": [
    -0.437,
    0.227
   ],
   "paired_ci": [
    -0.839,
    0.065
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9533,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=QUIET",
   "n": 40,
   "mean_r": -0.347,
   "shrunk_r": -0.2474,
   "ci": [
    -0.779,
    0.144
   ],
   "paired_ci": [
    -0.422,
    0.838
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9297,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "liquidity=10to50cr",
   "n": 26,
   "mean_r": 0.0986,
   "shrunk_r": -0.0204,
   "ci": [
    -0.17,
    0.365
   ],
   "paired_ci": [
    -0.65,
    0.133
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.9022,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "ddr20=resilient",
   "n": 25,
   "mean_r": 0.0253,
   "shrunk_r": -0.1002,
   "ci": [
    -0.253,
    0.309
   ],
   "paired_ci": [
    -0.805,
    -0.023
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.981,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP",
   "n": 26,
   "mean_r": 0.1314,
   "shrunk_r": 0.069,
   "ci": [
    -0.117,
    0.382
   ],
   "paired_ci": [
    -0.314,
    0.303
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5139,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "ddr20=weak",
   "n": 24,
   "mean_r": -0.1,
   "shrunk_r": -0.1002,
   "ci": [
    -0.455,
    0.248
   ],
   "paired_ci": [
    -0.91,
    0.188
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9013,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "liquidity=ge50cr",
   "n": 23,
   "mean_r": -0.1884,
   "shrunk_r": -0.1249,
   "ci": [
    -0.555,
    0.174
   ],
   "paired_ci": [
    -1.054,
    0.065
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9584,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "regime=NORMAL",
   "n": 20,
   "mean_r": -0.0984,
   "shrunk_r": -0.1002,
   "ci": [
    -0.441,
    0.223
   ],
   "paired_ci": [
    -1.229,
    -0.02
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9786,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "regime=RECOVERY",
   "n": 25,
   "mean_r": 0.0159,
   "shrunk_r": -0.1002,
   "ci": [
    -0.304,
    0.345
   ],
   "paired_ci": [
    -0.757,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.934,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "footprint_cls=CHURN_DIST",
   "n": 23,
   "mean_r": 0.0529,
   "shrunk_r": -0.1002,
   "ci": [
    -0.248,
    0.36
   ],
   "paired_ci": [
    -0.867,
    0.107
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9369,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "sector_state=leading",
   "n": 20,
   "mean_r": 0.0227,
   "shrunk_r": -0.1002,
   "ci": [
    -0.316,
    0.359
   ],
   "paired_ci": [
    -0.323,
    0.257
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.5882,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "fno=fno",
   "n": 19,
   "mean_r": -0.1019,
   "shrunk_r": -0.1002,
   "ci": [
    -0.499,
    0.298
   ],
   "paired_ci": [
    -1.117,
    0.215
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9078,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=TRENDING",
   "n": 14,
   "mean_r": -0.2754,
   "shrunk_r": -0.1844,
   "ci": [
    -0.71,
    0.176
   ],
   "paired_ci": [
    -1.86,
    -0.238
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9944,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "sector_state=lagging",
   "n": 17,
   "mean_r": -0.148,
   "shrunk_r": -0.1002,
   "ci": [
    -0.547,
    0.236
   ],
   "paired_ci": [
    -1.337,
    0.117
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.95,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "sector_state=neutral",
   "n": 7,
   "mean_r": 0.0359,
   "shrunk_r": -0.1002,
   "ci": [
    -0.595,
    0.597
   ],
   "paired_ci": [
    -1.389,
    0.292
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8996,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=QUIET",
   "n": 6,
   "mean_r": 0.1514,
   "shrunk_r": -0.0928,
   "ci": [
    -0.552,
    0.773
   ],
   "paired_ci": [
    -0.739,
    0.671
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5377,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=10to50cr & rsi2_band=normal",
   "n": 2523,
   "mean_r": -0.109,
   "shrunk_r": -0.1085,
   "ci": [
    -0.157,
    -0.057
   ],
   "paired_ci": [
    -0.048,
    0.035
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=10to50cr",
   "n": 2466,
   "mean_r": -0.1043,
   "shrunk_r": -0.0928,
   "ci": [
    -0.157,
    -0.051
   ],
   "paired_ci": [
    -0.05,
    0.034
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=10to50cr & rsi2_band=normal",
   "n": 1729,
   "mean_r": -0.12,
   "shrunk_r": -0.0963,
   "ci": [
    -0.22,
    -0.017
   ],
   "paired_ci": [
    -0.038,
    0.081
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9897,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=NORMAL & rsi2_band=normal",
   "n": 2401,
   "mean_r": -0.1336,
   "shrunk_r": -0.0928,
   "ci": [
    -0.189,
    -0.079
   ],
   "paired_ci": [
    -0.012,
    0.069
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=NORMAL",
   "n": 2310,
   "mean_r": -0.1319,
   "shrunk_r": -0.0928,
   "ci": [
    -0.188,
    -0.078
   ],
   "paired_ci": [
    -0.009,
    0.073
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=NORMAL & rsi2_band=normal",
   "n": 1482,
   "mean_r": -0.1664,
   "shrunk_r": -0.1621,
   "ci": [
    -0.256,
    -0.079
   ],
   "paired_ci": [
    -0.035,
    0.085
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=ge50cr & rsi2_band=normal",
   "n": 1440,
   "mean_r": -0.0337,
   "shrunk_r": -0.0937,
   "ci": [
    -0.143,
    0.092
   ],
   "paired_ci": [
    -0.049,
    0.101
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7133,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & rsi2_band=normal",
   "n": 1519,
   "mean_r": -0.1729,
   "shrunk_r": -0.1703,
   "ci": [
    -0.243,
    -0.11
   ],
   "paired_ci": [
    -0.078,
    0.019
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & liquidity=10to50cr",
   "n": 1706,
   "mean_r": -0.1052,
   "shrunk_r": -0.0963,
   "ci": [
    -0.17,
    -0.044
   ],
   "paired_ci": [
    -0.079,
    0.015
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=NORMAL & rsi2_band=normal",
   "n": 1765,
   "mean_r": -0.316,
   "shrunk_r": -0.3086,
   "ci": [
    -0.442,
    -0.191
   ],
   "paired_ci": [
    -0.046,
    0.259
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & footprint_cls=ACCUM_ABSORB",
   "n": 1483,
   "mean_r": -0.17,
   "shrunk_r": -0.148,
   "ci": [
    -0.24,
    -0.108
   ],
   "paired_ci": [
    -0.082,
    0.024
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=normal & sector_state=leading",
   "n": 1727,
   "mean_r": -0.1037,
   "shrunk_r": -0.0973,
   "ci": [
    -0.168,
    -0.042
   ],
   "paired_ci": [
    -0.045,
    0.065
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & rsi2_band=normal",
   "n": 1254,
   "mean_r": 0.0011,
   "shrunk_r": -0.0234,
   "ci": [
    -0.1,
    0.094
   ],
   "paired_ci": [
    -0.04,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4909,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & rsi2_band=normal",
   "n": 1818,
   "mean_r": -0.0384,
   "shrunk_r": -0.0386,
   "ci": [
    -0.118,
    0.042
   ],
   "paired_ci": [
    -0.029,
    0.082
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8263,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=ge50cr & rsi2_band=normal",
   "n": 1733,
   "mean_r": -0.0806,
   "shrunk_r": -0.0808,
   "ci": [
    -0.135,
    -0.025
   ],
   "paired_ci": [
    -0.038,
    0.057
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.998,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & liquidity=10to50cr",
   "n": 859,
   "mean_r": -0.1282,
   "shrunk_r": -0.0953,
   "ci": [
    -0.213,
    -0.039
   ],
   "paired_ci": [
    -0.063,
    0.091
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9981,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=10to50cr & rsi2_band=normal",
   "n": 1647,
   "mean_r": -0.3108,
   "shrunk_r": -0.2655,
   "ci": [
    -0.422,
    -0.195
   ],
   "paired_ci": [
    -0.084,
    0.172
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=ge50cr",
   "n": 1716,
   "mean_r": -0.0696,
   "shrunk_r": -0.0928,
   "ci": [
    -0.125,
    -0.009
   ],
   "paired_ci": [
    -0.03,
    0.062
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9907,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=leading",
   "n": 1681,
   "mean_r": -0.0971,
   "shrunk_r": -0.0928,
   "ci": [
    -0.158,
    -0.032
   ],
   "paired_ci": [
    -0.056,
    0.058
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9987,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & footprint_cls=ACCUM_ABSORB",
   "n": 1797,
   "mean_r": -0.0272,
   "shrunk_r": -0.0516,
   "ci": [
    -0.123,
    0.062
   ],
   "paired_ci": [
    -0.033,
    0.076
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7178,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & rsi2_band=normal",
   "n": 891,
   "mean_r": -0.2396,
   "shrunk_r": -0.1971,
   "ci": [
    -0.337,
    -0.139
   ],
   "paired_ci": [
    -0.07,
    0.091
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=normal & sector_state=leading",
   "n": 1161,
   "mean_r": -0.051,
   "shrunk_r": -0.0953,
   "ci": [
    -0.167,
    0.094
   ],
   "paired_ci": [
    -0.004,
    0.167
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7784,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & sector_state=leading",
   "n": 617,
   "mean_r": -0.145,
   "shrunk_r": -0.148,
   "ci": [
    -0.225,
    -0.062
   ],
   "paired_ci": [
    -0.081,
    0.093
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & regime=NORMAL",
   "n": 1451,
   "mean_r": -0.1319,
   "shrunk_r": -0.0928,
   "ci": [
    -0.188,
    -0.078
   ],
   "paired_ci": [
    -0.032,
    0.072
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=normal & sector_state=neutral",
   "n": 1022,
   "mean_r": -0.0998,
   "shrunk_r": -0.0953,
   "ci": [
    -0.19,
    -0.008
   ],
   "paired_ci": [
    -0.105,
    0.044
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9842,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & liquidity=10to50cr",
   "n": 995,
   "mean_r": -0.11,
   "shrunk_r": -0.0953,
   "ci": [
    -0.235,
    0.034
   ],
   "paired_ci": [
    -0.07,
    0.086
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9456,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=normal & sector_state=lagging",
   "n": 970,
   "mean_r": -0.0899,
   "shrunk_r": -0.0953,
   "ci": [
    -0.211,
    0.046
   ],
   "paired_ci": [
    -0.074,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9148,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=RECOVERY & rsi2_band=normal",
   "n": 1113,
   "mean_r": 0.0029,
   "shrunk_r": -0.0059,
   "ci": [
    -0.118,
    0.11
   ],
   "paired_ci": [
    -0.071,
    0.088
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4799,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=ge50cr & rsi2_band=normal",
   "n": 1312,
   "mean_r": -0.2026,
   "shrunk_r": -0.2385,
   "ci": [
    -0.349,
    -0.067
   ],
   "paired_ci": [
    -0.172,
    0.209
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9976,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & regime=NORMAL",
   "n": 725,
   "mean_r": -0.1775,
   "shrunk_r": -0.1729,
   "ci": [
    -0.279,
    -0.081
   ],
   "paired_ci": [
    -0.094,
    0.093
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=NORMAL & rsi2_band=normal",
   "n": 598,
   "mean_r": -0.4201,
   "shrunk_r": -0.315,
   "ci": [
    -0.636,
    -0.192
   ],
   "paired_ci": [
    -0.078,
    0.442
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & sector_state=leading",
   "n": 766,
   "mean_r": -0.0644,
   "shrunk_r": -0.0516,
   "ci": [
    -0.171,
    0.05
   ],
   "paired_ci": [
    -0.075,
    0.093
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8732,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & confluence=le1",
   "n": 1055,
   "mean_r": -0.1548,
   "shrunk_r": -0.148,
   "ci": [
    -0.232,
    -0.089
   ],
   "paired_ci": [
    -0.093,
    0.033
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & rsi2_band=normal",
   "n": 1196,
   "mean_r": -0.2911,
   "shrunk_r": -0.2597,
   "ci": [
    -0.461,
    -0.105
   ],
   "paired_ci": [
    -0.169,
    0.263
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9993,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & sector_state=lagging",
   "n": 461,
   "mean_r": -0.0387,
   "shrunk_r": -0.0234,
   "ci": [
    -0.162,
    0.067
   ],
   "paired_ci": [
    -0.104,
    0.129
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7462,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=10to50cr & rsi2_band=normal",
   "n": 562,
   "mean_r": -0.6621,
   "shrunk_r": -0.6416,
   "ci": [
    -0.859,
    -0.462
   ],
   "paired_ci": [
    -0.344,
    0.176
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=normal & sector_state=neutral",
   "n": 1218,
   "mean_r": -0.0834,
   "shrunk_r": -0.0973,
   "ci": [
    -0.142,
    -0.025
   ],
   "paired_ci": [
    -0.046,
    0.071
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9974,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & sector_state=leading",
   "n": 399,
   "mean_r": -0.2099,
   "shrunk_r": -0.1971,
   "ci": [
    -0.327,
    -0.07
   ],
   "paired_ci": [
    -0.092,
    0.163
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9993,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & regime=NORMAL",
   "n": 1354,
   "mean_r": -0.341,
   "shrunk_r": -0.324,
   "ci": [
    -0.49,
    -0.2
   ],
   "paired_ci": [
    -0.079,
    0.313
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "rsi2_band=normal & sector_state=leading",
   "n": 1203,
   "mean_r": -0.245,
   "shrunk_r": -0.2464,
   "ci": [
    -0.369,
    -0.107
   ],
   "paired_ci": [
    -0.116,
    0.217
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & regime=NORMAL",
   "n": 1260,
   "mean_r": -0.1343,
   "shrunk_r": -0.133,
   "ci": [
    -0.213,
    -0.061
   ],
   "paired_ci": [
    -0.038,
    0.085
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=neutral",
   "n": 1197,
   "mean_r": -0.0786,
   "shrunk_r": -0.0928,
   "ci": [
    -0.137,
    -0.015
   ],
   "paired_ci": [
    -0.056,
    0.068
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9942,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & sector_state=neutral",
   "n": 412,
   "mean_r": -0.0238,
   "shrunk_r": -0.0234,
   "ci": [
    -0.141,
    0.082
   ],
   "paired_ci": [
    -0.119,
    0.102
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6622,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & liquidity=ge50cr",
   "n": 1186,
   "mean_r": -0.0505,
   "shrunk_r": -0.0818,
   "ci": [
    -0.118,
    0.021
   ],
   "paired_ci": [
    -0.058,
    0.056
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9229,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & liquidity=ge50cr",
   "n": 662,
   "mean_r": -0.0831,
   "shrunk_r": -0.0953,
   "ci": [
    -0.18,
    0.015
   ],
   "paired_ci": [
    -0.104,
    0.124
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9526,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & liquidity=10to50cr",
   "n": 1266,
   "mean_r": -0.328,
   "shrunk_r": -0.2474,
   "ci": [
    -0.448,
    -0.203
   ],
   "paired_ci": [
    -0.116,
    0.186
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & liquidity=10to50cr",
   "n": 917,
   "mean_r": -0.1973,
   "shrunk_r": -0.17,
   "ci": [
    -0.269,
    -0.132
   ],
   "paired_ci": [
    -0.102,
    0.029
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & regime=NORMAL",
   "n": 843,
   "mean_r": -0.1709,
   "shrunk_r": -0.1653,
   "ci": [
    -0.273,
    -0.08
   ],
   "paired_ci": [
    -0.076,
    0.058
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=RECOVERY & rsi2_band=normal",
   "n": 1149,
   "mean_r": -0.043,
   "shrunk_r": -0.0928,
   "ci": [
    -0.135,
    0.048
   ],
   "paired_ci": [
    -0.099,
    0.046
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8213,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & liquidity=ge50cr",
   "n": 849,
   "mean_r": -0.0319,
   "shrunk_r": -0.0953,
   "ci": [
    -0.176,
    0.148
   ],
   "paired_ci": [
    -0.092,
    0.142
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6503,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & confluence=le1",
   "n": 1217,
   "mean_r": -0.0035,
   "shrunk_r": -0.0516,
   "ci": [
    -0.103,
    0.103
   ],
   "paired_ci": [
    -0.065,
    0.062
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5266,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & deliv_spike=no",
   "n": 683,
   "mean_r": -0.3026,
   "shrunk_r": -0.2013,
   "ci": [
    -0.482,
    -0.111
   ],
   "paired_ci": [
    -0.11,
    0.116
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9993,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & confluence=le1",
   "n": 678,
   "mean_r": -0.2904,
   "shrunk_r": -0.2013,
   "ci": [
    -0.473,
    -0.102
   ],
   "paired_ci": [
    -0.12,
    0.101
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9989,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & sector_state=leading",
   "n": 1091,
   "mean_r": -0.1186,
   "shrunk_r": -0.0928,
   "ci": [
    -0.184,
    -0.049
   ],
   "paired_ci": [
    -0.109,
    0.017
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & sector_state=neutral",
   "n": 291,
   "mean_r": -0.2021,
   "shrunk_r": -0.1971,
   "ci": [
    -0.332,
    -0.061
   ],
   "paired_ci": [
    -0.188,
    0.132
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9983,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & footprint_cls=CHURN_DIST",
   "n": 599,
   "mean_r": 0.0144,
   "shrunk_r": 0.007,
   "ci": [
    -0.083,
    0.102
   ],
   "paired_ci": [
    -0.051,
    0.15
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.3803,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & rsi2_band=normal",
   "n": 1024,
   "mean_r": -0.0429,
   "shrunk_r": -0.0811,
   "ci": [
    -0.301,
    0.228
   ],
   "paired_ci": [
    -0.086,
    0.154
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6247,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=normal & sector_state=lagging",
   "n": 989,
   "mean_r": -0.0932,
   "shrunk_r": -0.0973,
   "ci": [
    -0.162,
    -0.026
   ],
   "paired_ci": [
    -0.066,
    0.056
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9964,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & sector_state=leading",
   "n": 496,
   "mean_r": -0.3297,
   "shrunk_r": -0.3051,
   "ci": [
    -0.546,
    -0.117
   ],
   "paired_ci": [
    -0.144,
    0.448
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9987,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=RECOVERY",
   "n": 1128,
   "mean_r": -0.0445,
   "shrunk_r": -0.0928,
   "ci": [
    -0.135,
    0.046
   ],
   "paired_ci": [
    -0.1,
    0.044
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8326,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & liquidity=10to50cr",
   "n": 737,
   "mean_r": -0.2945,
   "shrunk_r": -0.2292,
   "ci": [
    -0.476,
    -0.114
   ],
   "paired_ci": [
    -0.237,
    0.067
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9993,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & liquidity=10to50cr",
   "n": 739,
   "mean_r": -0.2906,
   "shrunk_r": -0.234,
   "ci": [
    -0.465,
    -0.103
   ],
   "paired_ci": [
    -0.161,
    0.105
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9992,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & sector_state=neutral",
   "n": 549,
   "mean_r": 0.0012,
   "shrunk_r": -0.0516,
   "ci": [
    -0.088,
    0.099
   ],
   "paired_ci": [
    -0.055,
    0.121
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4902,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & footprint_cls=CHURN_DIST",
   "n": 442,
   "mean_r": -0.2465,
   "shrunk_r": -0.1971,
   "ci": [
    -0.351,
    -0.115
   ],
   "paired_ci": [
    -0.094,
    0.114
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & sector_state=neutral",
   "n": 440,
   "mean_r": -0.1748,
   "shrunk_r": -0.148,
   "ci": [
    -0.263,
    -0.094
   ],
   "paired_ci": [
    -0.131,
    0.049
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=NORMAL",
   "n": 441,
   "mean_r": -0.4591,
   "shrunk_r": -0.4341,
   "ci": [
    -0.691,
    -0.217
   ],
   "paired_ci": [
    -0.159,
    0.471
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & rsi2_band=normal",
   "n": 1043,
   "mean_r": -0.3234,
   "shrunk_r": -0.2839,
   "ci": [
    -0.43,
    -0.213
   ],
   "paired_ci": [
    -0.118,
    0.164
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & liquidity=10to50cr",
   "n": 1115,
   "mean_r": -0.0398,
   "shrunk_r": -0.0516,
   "ci": [
    -0.13,
    0.052
   ],
   "paired_ci": [
    -0.04,
    0.088
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8043,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & liquidity=10to50cr",
   "n": 1047,
   "mean_r": -0.3407,
   "shrunk_r": -0.3104,
   "ci": [
    -0.464,
    -0.2
   ],
   "paired_ci": [
    -0.107,
    0.214
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & regime=NORMAL",
   "n": 1023,
   "mean_r": -0.2673,
   "shrunk_r": -0.2474,
   "ci": [
    -0.44,
    -0.09
   ],
   "paired_ci": [
    -0.055,
    0.355
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9986,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & sector_state=leading",
   "n": 402,
   "mean_r": 0.0688,
   "shrunk_r": -0.0234,
   "ci": [
    -0.088,
    0.203
   ],
   "paired_ci": [
    -0.032,
    0.186
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.177,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & liquidity=10to50cr",
   "n": 715,
   "mean_r": -0.0911,
   "shrunk_r": -0.0816,
   "ci": [
    -0.201,
    0.015
   ],
   "paired_ci": [
    -0.107,
    0.073
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9509,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & rsi2_band=normal",
   "n": 374,
   "mean_r": -0.5554,
   "shrunk_r": -0.3177,
   "ci": [
    -0.807,
    -0.276
   ],
   "paired_ci": [
    0.05,
    0.597
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=lagging",
   "n": 978,
   "mean_r": -0.0839,
   "shrunk_r": -0.0928,
   "ci": [
    -0.153,
    -0.018
   ],
   "paired_ci": [
    -0.05,
    0.074
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9925,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & regime=NORMAL",
   "n": 750,
   "mean_r": -0.1257,
   "shrunk_r": -0.0982,
   "ci": [
    -0.239,
    -0.014
   ],
   "paired_ci": [
    -0.064,
    0.114
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9857,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=10to50cr & sector_state=leading",
   "n": 971,
   "mean_r": -0.1071,
   "shrunk_r": -0.0928,
   "ci": [
    -0.179,
    -0.039
   ],
   "paired_ci": [
    -0.067,
    0.068
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9987,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=RECOVERY & rsi2_band=normal",
   "n": 928,
   "mean_r": -0.1475,
   "shrunk_r": -0.1693,
   "ci": [
    -0.311,
    0.043
   ],
   "paired_ci": [
    -0.222,
    0.143
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9488,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & sector_state=lagging",
   "n": 381,
   "mean_r": -0.1617,
   "shrunk_r": -0.148,
   "ci": [
    -0.272,
    -0.051
   ],
   "paired_ci": [
    -0.161,
    0.047
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9979,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=10to50cr",
   "n": 401,
   "mean_r": -0.6601,
   "shrunk_r": -0.6204,
   "ci": [
    -0.881,
    -0.402
   ],
   "paired_ci": [
    -0.414,
    0.246
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=ge50cr & rsi2_band=normal",
   "n": 408,
   "mean_r": -0.0432,
   "shrunk_r": -0.0762,
   "ci": [
    -0.328,
    0.273
   ],
   "paired_ci": [
    -0.165,
    0.581
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.611,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & sector_state=leading",
   "n": 520,
   "mean_r": -0.1066,
   "shrunk_r": -0.0953,
   "ci": [
    -0.222,
    0.014
   ],
   "paired_ci": [
    -0.111,
    0.109
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9617,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & confluence=le1",
   "n": 703,
   "mean_r": 0.0006,
   "shrunk_r": -0.0234,
   "ci": [
    -0.112,
    0.103
   ],
   "paired_ci": [
    -0.073,
    0.094
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4958,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "rsi2_band=normal & sector_state=leading",
   "n": 420,
   "mean_r": -0.4882,
   "shrunk_r": -0.315,
   "ci": [
    -0.711,
    -0.234
   ],
   "paired_ci": [
    -0.543,
    0.169
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=NORMAL & sector_state=leading",
   "n": 970,
   "mean_r": -0.1228,
   "shrunk_r": -0.0928,
   "ci": [
    -0.189,
    -0.055
   ],
   "paired_ci": [
    -0.01,
    0.122
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & sector_state=neutral",
   "n": 517,
   "mean_r": -0.1269,
   "shrunk_r": -0.0953,
   "ci": [
    -0.235,
    -0.027
   ],
   "paired_ci": [
    -0.12,
    0.119
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9916,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & confluence=le1",
   "n": 527,
   "mean_r": -0.2786,
   "shrunk_r": -0.1971,
   "ci": [
    -0.394,
    -0.148
   ],
   "paired_ci": [
    -0.133,
    0.068
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & sector_state=lagging",
   "n": 476,
   "mean_r": -0.0886,
   "shrunk_r": -0.0953,
   "ci": [
    -0.203,
    0.022
   ],
   "paired_ci": [
    -0.078,
    0.178
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9387,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & liquidity=10to50cr",
   "n": 493,
   "mean_r": -0.2193,
   "shrunk_r": -0.1971,
   "ci": [
    -0.338,
    -0.09
   ],
   "paired_ci": [
    -0.019,
    0.211
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & sector_state=lagging",
   "n": 229,
   "mean_r": -0.3075,
   "shrunk_r": -0.1971,
   "ci": [
    -0.449,
    -0.141
   ],
   "paired_ci": [
    -0.155,
    0.186
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & liquidity=ge50cr",
   "n": 961,
   "mean_r": -0.2385,
   "shrunk_r": -0.2474,
   "ci": [
    -0.421,
    -0.059
   ],
   "paired_ci": [
    -0.179,
    0.284
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9951,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & liquidity=ge50cr",
   "n": 844,
   "mean_r": -0.1528,
   "shrunk_r": -0.2008,
   "ci": [
    -0.348,
    0.037
   ],
   "paired_ci": [
    -0.283,
    0.152
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9401,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & footprint_cls=CHURN_DIST",
   "n": 890,
   "mean_r": -0.3309,
   "shrunk_r": -0.2597,
   "ci": [
    -0.52,
    -0.131
   ],
   "paired_ci": [
    -0.224,
    0.279
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9996,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & regime=NORMAL",
   "n": 901,
   "mean_r": -0.4163,
   "shrunk_r": -0.3476,
   "ci": [
    -0.59,
    -0.218
   ],
   "paired_ci": [
    -0.202,
    0.299
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & regime=RECOVERY",
   "n": 538,
   "mean_r": 0.0091,
   "shrunk_r": 0.0035,
   "ci": [
    -0.104,
    0.113
   ],
   "paired_ci": [
    -0.084,
    0.14
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4344,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "rsi2_band=normal & sector_state=neutral",
   "n": 852,
   "mean_r": -0.2245,
   "shrunk_r": -0.2402,
   "ci": [
    -0.393,
    -0.059
   ],
   "paired_ci": [
    -0.155,
    0.231
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9958,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & sector_state=lagging",
   "n": 256,
   "mean_r": -0.217,
   "shrunk_r": -0.2013,
   "ci": [
    -0.429,
    0.007
   ],
   "paired_ci": [
    -0.064,
    0.27
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9745,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & sector_state=leading",
   "n": 444,
   "mean_r": -0.2879,
   "shrunk_r": -0.2839,
   "ci": [
    -0.47,
    -0.091
   ],
   "paired_ci": [
    -0.325,
    0.158
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9985,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & footprint_cls=CHURN_DIST",
   "n": 430,
   "mean_r": -0.2767,
   "shrunk_r": -0.2013,
   "ci": [
    -0.466,
    -0.084
   ],
   "paired_ci": [
    -0.063,
    0.208
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9977,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & sector_state=lagging",
   "n": 618,
   "mean_r": -0.0785,
   "shrunk_r": -0.0953,
   "ci": [
    -0.223,
    0.091
   ],
   "paired_ci": [
    -0.077,
    0.143
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8363,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & sector_state=neutral",
   "n": 832,
   "mean_r": -0.0615,
   "shrunk_r": -0.0928,
   "ci": [
    -0.133,
    0.014
   ],
   "paired_ci": [
    -0.058,
    0.081
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9494,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=10to50cr & sector_state=leading",
   "n": 640,
   "mean_r": -0.0557,
   "shrunk_r": -0.0963,
   "ci": [
    -0.165,
    0.058
   ],
   "paired_ci": [
    0.012,
    0.184
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8361,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=10to50cr & sector_state=lagging",
   "n": 559,
   "mean_r": -0.1566,
   "shrunk_r": -0.0963,
   "ci": [
    -0.277,
    -0.026
   ],
   "paired_ci": [
    -0.089,
    0.139
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9928,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & sector_state=leading",
   "n": 156,
   "mean_r": -0.66,
   "shrunk_r": -0.3177,
   "ci": [
    -1.055,
    -0.134
   ],
   "paired_ci": [
    -0.379,
    0.66
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9975,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & liquidity=10to50cr",
   "n": 457,
   "mean_r": -0.3923,
   "shrunk_r": -0.3624,
   "ci": [
    -0.538,
    -0.239
   ],
   "paired_ci": [
    -0.283,
    0.041
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & sector_state=leading",
   "n": 294,
   "mean_r": -0.3734,
   "shrunk_r": -0.2013,
   "ci": [
    -0.552,
    -0.2
   ],
   "paired_ci": [
    -0.262,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & confluence=le1",
   "n": 729,
   "mean_r": -0.2614,
   "shrunk_r": -0.2597,
   "ci": [
    -0.494,
    -0.031
   ],
   "paired_ci": [
    -0.23,
    0.279
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9866,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=10to50cr & sector_state=neutral",
   "n": 566,
   "mean_r": -0.1498,
   "shrunk_r": -0.0963,
   "ci": [
    -0.253,
    -0.047
   ],
   "paired_ci": [
    -0.177,
    0.017
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9978,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & sector_state=neutral",
   "n": 603,
   "mean_r": -0.0889,
   "shrunk_r": -0.0953,
   "ci": [
    -0.199,
    0.037
   ],
   "paired_ci": [
    -0.149,
    0.067
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9301,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & regime=RECOVERY",
   "n": 831,
   "mean_r": -0.0445,
   "shrunk_r": -0.0928,
   "ci": [
    -0.142,
    0.056
   ],
   "paired_ci": [
    -0.121,
    0.022
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9126,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & sector_state=leading",
   "n": 890,
   "mean_r": -0.2811,
   "shrunk_r": -0.2474,
   "ci": [
    -0.422,
    -0.132
   ],
   "paired_ci": [
    -0.133,
    0.246
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & sector_state=lagging",
   "n": 422,
   "mean_r": -0.0181,
   "shrunk_r": -0.0516,
   "ci": [
    -0.121,
    0.09
   ],
   "paired_ci": [
    -0.035,
    0.147
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6315,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & sector_state=leading",
   "n": 614,
   "mean_r": -0.0497,
   "shrunk_r": -0.0953,
   "ci": [
    -0.222,
    0.18
   ],
   "paired_ci": [
    -0.095,
    0.208
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.686,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & regime=RECOVERY",
   "n": 627,
   "mean_r": 0.0212,
   "shrunk_r": 0.0073,
   "ci": [
    -0.119,
    0.147
   ],
   "paired_ci": [
    -0.118,
    0.143
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4255,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & regime=NORMAL",
   "n": 353,
   "mean_r": -0.4388,
   "shrunk_r": -0.3879,
   "ci": [
    -0.716,
    -0.13
   ],
   "paired_ci": [
    -0.127,
    0.622
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9983,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & sector_state=leading",
   "n": 385,
   "mean_r": -0.0022,
   "shrunk_r": -0.0811,
   "ci": [
    -0.281,
    0.325
   ],
   "paired_ci": [
    -0.043,
    0.322
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5056,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & liquidity=10to50cr",
   "n": 473,
   "mean_r": -0.3064,
   "shrunk_r": -0.2013,
   "ci": [
    -0.472,
    -0.135
   ],
   "paired_ci": [
    -0.113,
    0.156
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & sector_state=neutral",
   "n": 362,
   "mean_r": -0.1562,
   "shrunk_r": -0.2076,
   "ci": [
    -0.449,
    0.124
   ],
   "paired_ci": [
    -0.172,
    0.391
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8574,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & footprint_cls=ACCUM_ABSORB",
   "n": 281,
   "mean_r": -0.518,
   "shrunk_r": -0.4024,
   "ci": [
    -0.799,
    -0.234
   ],
   "paired_ci": [
    0.071,
    0.691
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & rsi2_band=normal",
   "n": 919,
   "mean_r": -0.0894,
   "shrunk_r": -0.0893,
   "ci": [
    -0.183,
    -0.001
   ],
   "paired_ci": [
    -0.057,
    0.078
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.973,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & sector_state=lagging",
   "n": 733,
   "mean_r": -0.0626,
   "shrunk_r": -0.0928,
   "ci": [
    -0.143,
    0.017
   ],
   "paired_ci": [
    -0.084,
    0.064
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9375,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & liquidity=ge50cr",
   "n": 592,
   "mean_r": -0.1236,
   "shrunk_r": -0.1734,
   "ci": [
    -0.298,
    0.051
   ],
   "paired_ci": [
    -0.109,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9174,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & sector_state=neutral",
   "n": 215,
   "mean_r": -0.2437,
   "shrunk_r": -0.2013,
   "ci": [
    -0.461,
    -0.008
   ],
   "paired_ci": [
    -0.136,
    0.236
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9825,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=10to50cr & sector_state=neutral",
   "n": 743,
   "mean_r": -0.0857,
   "shrunk_r": -0.0928,
   "ci": [
    -0.154,
    -0.018
   ],
   "paired_ci": [
    -0.061,
    0.08
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9933,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & liquidity=10to50cr",
   "n": 349,
   "mean_r": -0.7297,
   "shrunk_r": -0.6978,
   "ci": [
    -0.967,
    -0.477
   ],
   "paired_ci": [
    -0.653,
    0.078
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & liquidity=ge50cr",
   "n": 577,
   "mean_r": -0.138,
   "shrunk_r": -0.1812,
   "ci": [
    -0.305,
    0.031
   ],
   "paired_ci": [
    -0.103,
    0.118
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9463,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & sector_state=leading",
   "n": 750,
   "mean_r": -0.1539,
   "shrunk_r": -0.179,
   "ci": [
    -0.329,
    0.034
   ],
   "paired_ci": [
    -0.107,
    0.313
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9517,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=ge50cr",
   "n": 322,
   "mean_r": -0.1711,
   "shrunk_r": -0.1962,
   "ci": [
    -0.439,
    0.164
   ],
   "paired_ci": [
    -0.304,
    0.458
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8669,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & footprint_cls=ACCUM_ABSORB",
   "n": 902,
   "mean_r": -0.084,
   "shrunk_r": -0.0893,
   "ci": [
    -0.177,
    0.002
   ],
   "paired_ci": [
    -0.046,
    0.096
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9671,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=NORMAL & sector_state=lagging",
   "n": 521,
   "mean_r": -0.1908,
   "shrunk_r": -0.1621,
   "ci": [
    -0.307,
    -0.06
   ],
   "paired_ci": [
    -0.147,
    0.105
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9988,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & regime=NORMAL",
   "n": 634,
   "mean_r": -0.1624,
   "shrunk_r": -0.148,
   "ci": [
    -0.257,
    -0.071
   ],
   "paired_ci": [
    -0.053,
    0.076
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=ge50cr & sector_state=leading",
   "n": 784,
   "mean_r": -0.0877,
   "shrunk_r": -0.0928,
   "ci": [
    -0.169,
    -0.005
   ],
   "paired_ci": [
    -0.065,
    0.093
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.982,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & rsi2_band=normal",
   "n": 372,
   "mean_r": -0.2388,
   "shrunk_r": -0.3143,
   "ci": [
    -0.506,
    0.065
   ],
   "paired_ci": [
    -0.56,
    0.271
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9495,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & liquidity=ge50cr",
   "n": 566,
   "mean_r": 0.1128,
   "shrunk_r": 0.0916,
   "ci": [
    0.0,
    0.221
   ],
   "paired_ci": [
    -0.009,
    0.177
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.0383,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=leading",
   "n": 308,
   "mean_r": -0.448,
   "shrunk_r": -0.315,
   "ci": [
    -0.709,
    -0.133
   ],
   "paired_ci": [
    -0.544,
    0.289
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9989,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & liquidity=10to50cr",
   "n": 487,
   "mean_r": -0.1692,
   "shrunk_r": -0.1307,
   "ci": [
    -0.269,
    -0.074
   ],
   "paired_ci": [
    -0.085,
    0.135
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & rsi2_band=normal",
   "n": 521,
   "mean_r": -0.2698,
   "shrunk_r": -0.2013,
   "ci": [
    -0.461,
    -0.092
   ],
   "paired_ci": [
    -0.139,
    0.082
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9979,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & liquidity=ge50cr",
   "n": 641,
   "mean_r": -0.1249,
   "shrunk_r": -0.1394,
   "ci": [
    -0.211,
    -0.046
   ],
   "paired_ci": [
    -0.091,
    0.071
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9985,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & footprint_cls=CHURN_DIST",
   "n": 794,
   "mean_r": -0.3229,
   "shrunk_r": -0.2839,
   "ci": [
    -0.45,
    -0.203
   ],
   "paired_ci": [
    -0.049,
    0.278
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=NORMAL & sector_state=neutral",
   "n": 704,
   "mean_r": -0.1191,
   "shrunk_r": -0.0928,
   "ci": [
    -0.19,
    -0.049
   ],
   "paired_ci": [
    -0.016,
    0.148
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & sector_state=lagging",
   "n": 308,
   "mean_r": -0.002,
   "shrunk_r": -0.0811,
   "ci": [
    -0.326,
    0.327
   ],
   "paired_ci": [
    -0.147,
    0.218
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5049,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=10to50cr & sector_state=lagging",
   "n": 646,
   "mean_r": -0.1143,
   "shrunk_r": -0.0928,
   "ci": [
    -0.189,
    -0.038
   ],
   "paired_ci": [
    -0.084,
    0.064
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9985,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & liquidity=10to50cr",
   "n": 687,
   "mean_r": -0.2623,
   "shrunk_r": -0.2597,
   "ci": [
    -0.45,
    -0.06
   ],
   "paired_ci": [
    -0.1,
    0.304
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9958,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=NORMAL & sector_state=neutral",
   "n": 497,
   "mean_r": -0.1238,
   "shrunk_r": -0.1621,
   "ci": [
    -0.226,
    -0.033
   ],
   "paired_ci": [
    -0.103,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9941,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & liquidity=ge50cr",
   "n": 432,
   "mean_r": -0.251,
   "shrunk_r": -0.1971,
   "ci": [
    -0.361,
    -0.144
   ],
   "paired_ci": [
    -0.174,
    0.027
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=NORMAL & sector_state=leading",
   "n": 730,
   "mean_r": -0.3237,
   "shrunk_r": -0.3149,
   "ci": [
    -0.487,
    -0.151
   ],
   "paired_ci": [
    -0.153,
    0.318
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & regime=RECOVERY",
   "n": 667,
   "mean_r": -0.2256,
   "shrunk_r": -0.2474,
   "ci": [
    -0.438,
    0.02
   ],
   "paired_ci": [
    -0.354,
    0.052
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9733,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & regime=NORMAL",
   "n": 447,
   "mean_r": -0.3289,
   "shrunk_r": -0.2808,
   "ci": [
    -0.514,
    -0.159
   ],
   "paired_ci": [
    -0.128,
    0.144
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & sector_state=neutral",
   "n": 348,
   "mean_r": -0.1279,
   "shrunk_r": -0.0811,
   "ci": [
    -0.34,
    0.073
   ],
   "paired_ci": [
    -0.216,
    0.061
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8876,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & footprint_cls=CHURN_DIST",
   "n": 480,
   "mean_r": -0.135,
   "shrunk_r": -0.0811,
   "ci": [
    -0.332,
    0.021
   ],
   "paired_ci": [
    -0.179,
    0.126
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9331,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=10to50cr & rsi2_band=normal",
   "n": 526,
   "mean_r": -0.2705,
   "shrunk_r": -0.2543,
   "ci": [
    -0.425,
    -0.116
   ],
   "paired_ci": [
    -0.251,
    0.062
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & confluence=le1",
   "n": 666,
   "mean_r": -0.3172,
   "shrunk_r": -0.2839,
   "ci": [
    -0.447,
    -0.186
   ],
   "paired_ci": [
    -0.143,
    0.224
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "rsi2_band=normal & sector_state=lagging",
   "n": 663,
   "mean_r": -0.3998,
   "shrunk_r": -0.311,
   "ci": [
    -0.541,
    -0.271
   ],
   "paired_ci": [
    -0.234,
    0.123
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & regime=NORMAL",
   "n": 290,
   "mean_r": -0.5925,
   "shrunk_r": -0.3177,
   "ci": [
    -0.87,
    -0.281
   ],
   "paired_ci": [
    0.051,
    0.656
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & regime=NORMAL",
   "n": 447,
   "mean_r": -0.2746,
   "shrunk_r": -0.2013,
   "ci": [
    -0.455,
    -0.083
   ],
   "paired_ci": [
    -0.097,
    0.222
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9981,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=STRIKE & rsi2_band=normal",
   "n": 448,
   "mean_r": 0.0886,
   "shrunk_r": -0.0539,
   "ci": [
    -0.325,
    0.594
   ],
   "paired_ci": [
    -0.149,
    0.291
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3528,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & liquidity=ge50cr",
   "n": 754,
   "mean_r": -0.0038,
   "shrunk_r": -0.0516,
   "ci": [
    -0.107,
    0.1
   ],
   "paired_ci": [
    -0.048,
    0.102
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5288,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=ge50cr & sector_state=leading",
   "n": 546,
   "mean_r": -0.039,
   "shrunk_r": -0.0937,
   "ci": [
    -0.188,
    0.12
   ],
   "paired_ci": [
    -0.061,
    0.172
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6903,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & confluence=le1",
   "n": 238,
   "mean_r": -0.6215,
   "shrunk_r": -0.3177,
   "ci": [
    -0.93,
    -0.251
   ],
   "paired_ci": [
    -0.154,
    0.624
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & regime=RECOVERY",
   "n": 678,
   "mean_r": -0.1804,
   "shrunk_r": -0.2018,
   "ci": [
    -0.377,
    0.045
   ],
   "paired_ci": [
    -0.255,
    0.15
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9531,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=RECOVERY & rsi2_band=normal",
   "n": 280,
   "mean_r": -0.4863,
   "shrunk_r": -0.315,
   "ci": [
    -0.753,
    -0.176
   ],
   "paired_ci": [
    -0.524,
    0.168
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & sector_state=lagging",
   "n": 448,
   "mean_r": -0.2591,
   "shrunk_r": -0.2013,
   "ci": [
    -0.413,
    -0.111
   ],
   "paired_ci": [
    -0.148,
    0.143
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9996,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=10to50cr",
   "n": 751,
   "mean_r": -0.0865,
   "shrunk_r": -0.0953,
   "ci": [
    -0.225,
    0.069
   ],
   "paired_ci": [
    -0.067,
    0.112
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8757,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=NORMAL & sector_state=leading",
   "n": 494,
   "mean_r": -0.1878,
   "shrunk_r": -0.1621,
   "ci": [
    -0.294,
    -0.064
   ],
   "paired_ci": [
    -0.014,
    0.178
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9993,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & confluence=le1",
   "n": 614,
   "mean_r": 0.0161,
   "shrunk_r": -0.0811,
   "ci": [
    -0.294,
    0.402
   ],
   "paired_ci": [
    -0.129,
    0.28
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.464,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=ge50cr & sector_state=neutral",
   "n": 485,
   "mean_r": -0.0585,
   "shrunk_r": -0.0937,
   "ci": [
    -0.167,
    0.061
   ],
   "paired_ci": [
    -0.101,
    0.119
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8425,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & regime=NORMAL",
   "n": 666,
   "mean_r": -0.1318,
   "shrunk_r": -0.0928,
   "ci": [
    -0.207,
    -0.057
   ],
   "paired_ci": [
    -0.034,
    0.106
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "rsi2_band=normal & sector_state=neutral",
   "n": 272,
   "mean_r": -0.4002,
   "shrunk_r": -0.315,
   "ci": [
    -0.689,
    -0.071
   ],
   "paired_ci": [
    -0.075,
    0.594
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9944,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & sector_state=lagging",
   "n": 434,
   "mean_r": -0.2471,
   "shrunk_r": -0.2013,
   "ci": [
    -0.417,
    -0.086
   ],
   "paired_ci": [
    -0.161,
    0.129
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9983,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=10to50cr & rsi2_band=washout_lt10",
   "n": 377,
   "mean_r": -0.331,
   "shrunk_r": -0.2543,
   "ci": [
    -0.536,
    -0.14
   ],
   "paired_ci": [
    -0.182,
    0.192
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & rsi2_band=normal",
   "n": 720,
   "mean_r": -0.128,
   "shrunk_r": -0.2235,
   "ci": [
    -0.344,
    0.077
   ],
   "paired_ci": [
    -0.217,
    0.212
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8834,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & sector_state=leading",
   "n": 166,
   "mean_r": -0.329,
   "shrunk_r": -0.3143,
   "ci": [
    -0.677,
    0.076
   ],
   "paired_ci": [
    -1.144,
    0.142
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9566,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & regime=NORMAL",
   "n": 422,
   "mean_r": -0.2164,
   "shrunk_r": -0.0953,
   "ci": [
    -0.336,
    -0.107
   ],
   "paired_ci": [
    -0.051,
    0.187
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & sector_state=leading",
   "n": 372,
   "mean_r": -0.0914,
   "shrunk_r": -0.0893,
   "ci": [
    -0.189,
    0.019
   ],
   "paired_ci": [
    -0.109,
    0.114
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9575,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & liquidity=ge50cr",
   "n": 268,
   "mean_r": -0.0804,
   "shrunk_r": -0.1152,
   "ci": [
    -0.412,
    0.313
   ],
   "paired_ci": [
    -0.117,
    0.787
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6682,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=10to50cr & sector_state=leading",
   "n": 619,
   "mean_r": -0.2709,
   "shrunk_r": -0.2684,
   "ci": [
    -0.449,
    -0.073
   ],
   "paired_ci": [
    -0.163,
    0.288
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9976,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & rsi2_band=washout_lt10",
   "n": 307,
   "mean_r": -0.3328,
   "shrunk_r": -0.2013,
   "ci": [
    -0.514,
    -0.114
   ],
   "paired_ci": [
    -0.119,
    0.214
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & sector_state=neutral",
   "n": 109,
   "mean_r": -0.5162,
   "shrunk_r": -0.3177,
   "ci": [
    -0.845,
    -0.13
   ],
   "paired_ci": [
    -0.037,
    0.696
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9977,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & sector_state=neutral",
   "n": 647,
   "mean_r": -0.2722,
   "shrunk_r": -0.2474,
   "ci": [
    -0.505,
    -0.04
   ],
   "paired_ci": [
    -0.21,
    0.275
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9891,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & liquidity=10to50cr",
   "n": 562,
   "mean_r": -0.0631,
   "shrunk_r": -0.0811,
   "ci": [
    -0.308,
    0.166
   ],
   "paired_ci": [
    -0.082,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.699,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=ge50cr",
   "n": 709,
   "mean_r": 0.0002,
   "shrunk_r": -0.0953,
   "ci": [
    -0.142,
    0.17
   ],
   "paired_ci": [
    -0.061,
    0.121
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4988,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & liquidity=10to50cr",
   "n": 604,
   "mean_r": -0.0676,
   "shrunk_r": -0.0828,
   "ci": [
    -0.145,
    0.007
   ],
   "paired_ci": [
    -0.024,
    0.138
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9594,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=ge50cr & sector_state=lagging",
   "n": 439,
   "mean_r": -0.0031,
   "shrunk_r": -0.0937,
   "ci": [
    -0.133,
    0.164
   ],
   "paired_ci": [
    -0.095,
    0.139
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5161,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=NORMAL & sector_state=lagging",
   "n": 571,
   "mean_r": -0.1355,
   "shrunk_r": -0.0928,
   "ci": [
    -0.222,
    -0.052
   ],
   "paired_ci": [
    -0.099,
    0.063
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9991,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & liquidity=ge50cr",
   "n": 509,
   "mean_r": -0.33,
   "shrunk_r": -0.2597,
   "ci": [
    -0.599,
    -0.072
   ],
   "paired_ci": [
    -0.408,
    0.328
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9929,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=ge50cr & sector_state=leading",
   "n": 584,
   "mean_r": -0.2176,
   "shrunk_r": -0.2385,
   "ci": [
    -0.381,
    -0.05
   ],
   "paired_ci": [
    -0.216,
    0.334
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.995,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & sector_state=neutral",
   "n": 279,
   "mean_r": -0.3455,
   "shrunk_r": -0.2839,
   "ci": [
    -0.591,
    -0.087
   ],
   "paired_ci": [
    -0.403,
    0.218
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9964,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & regime=NORMAL",
   "n": 371,
   "mean_r": -0.1643,
   "shrunk_r": -0.1807,
   "ci": [
    -0.315,
    0.003
   ],
   "paired_ci": [
    -0.042,
    0.145
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9786,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & liquidity=10to50cr",
   "n": 593,
   "mean_r": -0.3527,
   "shrunk_r": -0.2839,
   "ci": [
    -0.516,
    -0.176
   ],
   "paired_ci": [
    -0.153,
    0.281
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & liquidity=ge50cr",
   "n": 311,
   "mean_r": -0.1028,
   "shrunk_r": -0.126,
   "ci": [
    -0.298,
    0.116
   ],
   "paired_ci": [
    -0.075,
    0.285
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8348,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & sector_state=lagging",
   "n": 250,
   "mean_r": -0.5457,
   "shrunk_r": -0.4507,
   "ci": [
    -0.749,
    -0.322
   ],
   "paired_ci": [
    -0.639,
    -0.062
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & sector_state=neutral",
   "n": 546,
   "mean_r": -0.2538,
   "shrunk_r": -0.2517,
   "ci": [
    -0.461,
    -0.046
   ],
   "paired_ci": [
    -0.226,
    0.209
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9917,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & footprint_cls=ACCUM_ABSORB",
   "n": 269,
   "mean_r": -0.4089,
   "shrunk_r": -0.3991,
   "ci": [
    -0.657,
    -0.15
   ],
   "paired_ci": [
    -0.71,
    0.096
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9992,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & liquidity=10to50cr",
   "n": 213,
   "mean_r": -0.8857,
   "shrunk_r": -0.8388,
   "ci": [
    -1.157,
    -0.574
   ],
   "paired_ci": [
    -0.264,
    0.436
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & sector_state=leading",
   "n": 257,
   "mean_r": -0.4127,
   "shrunk_r": -0.315,
   "ci": [
    -0.743,
    -0.047
   ],
   "paired_ci": [
    -0.734,
    0.291
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9899,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=NORMAL & sector_state=leading",
   "n": 266,
   "mean_r": -0.5272,
   "shrunk_r": -0.315,
   "ci": [
    -0.78,
    -0.206
   ],
   "paired_ci": [
    -0.372,
    0.421
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & regime=RECOVERY",
   "n": 475,
   "mean_r": -0.1352,
   "shrunk_r": -0.148,
   "ci": [
    -0.271,
    -0.01
   ],
   "paired_ci": [
    -0.123,
    0.107
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9788,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & regime=NORMAL",
   "n": 276,
   "mean_r": -0.3327,
   "shrunk_r": -0.2127,
   "ci": [
    -0.527,
    -0.125
   ],
   "paired_ci": [
    -0.196,
    0.256
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & regime=RECOVERY",
   "n": 443,
   "mean_r": 0.1696,
   "shrunk_r": 0.1092,
   "ci": [
    0.041,
    0.279
   ],
   "paired_ci": [
    -0.071,
    0.127
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.2897,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=NORMAL",
   "n": 639,
   "mean_r": -0.1742,
   "shrunk_r": -0.0953,
   "ci": [
    -0.281,
    -0.065
   ],
   "paired_ci": [
    -0.067,
    0.117
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9992,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & liquidity=ge50cr",
   "n": 355,
   "mean_r": -0.2755,
   "shrunk_r": -0.2013,
   "ci": [
    -0.451,
    -0.069
   ],
   "paired_ci": [
    -0.15,
    0.102
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9976,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & sector_state=leading",
   "n": 414,
   "mean_r": -0.2348,
   "shrunk_r": -0.2013,
   "ci": [
    -0.456,
    -0.01
   ],
   "paired_ci": [
    -0.25,
    0.105
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9805,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & regime=FLUSH",
   "n": 431,
   "mean_r": -0.1994,
   "shrunk_r": -0.2013,
   "ci": [
    -0.59,
    0.197
   ],
   "paired_ci": [
    -0.163,
    0.126
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8397,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & sector_state=neutral",
   "n": 373,
   "mean_r": -0.1346,
   "shrunk_r": -0.2013,
   "ci": [
    -0.343,
    0.065
   ],
   "paired_ci": [
    -0.206,
    0.136
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.902,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & regime=NORMAL",
   "n": 401,
   "mean_r": -0.2507,
   "shrunk_r": -0.2345,
   "ci": [
    -0.469,
    -0.077
   ],
   "paired_ci": [
    -0.098,
    0.076
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9939,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & sector_state=neutral",
   "n": 368,
   "mean_r": -0.1392,
   "shrunk_r": -0.2013,
   "ci": [
    -0.341,
    0.057
   ],
   "paired_ci": [
    -0.109,
    0.222
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9148,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & regime=FLUSH",
   "n": 415,
   "mean_r": -0.212,
   "shrunk_r": -0.2038,
   "ci": [
    -0.589,
    0.177
   ],
   "paired_ci": [
    -0.135,
    0.205
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.861,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & liquidity=ge50cr",
   "n": 390,
   "mean_r": -0.0656,
   "shrunk_r": -0.0833,
   "ci": [
    -0.188,
    0.041
   ],
   "paired_ci": [
    -0.074,
    0.145
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8694,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & confluence=le1",
   "n": 620,
   "mean_r": -0.1157,
   "shrunk_r": -0.0893,
   "ci": [
    -0.218,
    -0.013
   ],
   "paired_ci": [
    -0.095,
    0.048
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9865,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=NORMAL & sector_state=neutral",
   "n": 511,
   "mean_r": -0.2318,
   "shrunk_r": -0.2863,
   "ci": [
    -0.461,
    -0.013
   ],
   "paired_ci": [
    -0.063,
    0.461
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9787,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=RECOVERY & sector_state=leading",
   "n": 455,
   "mean_r": 0.0364,
   "shrunk_r": -0.0059,
   "ci": [
    -0.116,
    0.172
   ],
   "paired_ci": [
    -0.078,
    0.126
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3223,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=RECOVERY",
   "n": 218,
   "mean_r": -0.4509,
   "shrunk_r": -0.4168,
   "ci": [
    -0.718,
    -0.103
   ],
   "paired_ci": [
    -0.602,
    0.288
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.998,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & sector_state=leading",
   "n": 380,
   "mean_r": -0.2696,
   "shrunk_r": -0.2013,
   "ci": [
    -0.496,
    -0.038
   ],
   "paired_ci": [
    -0.32,
    0.106
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9895,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=neutral",
   "n": 206,
   "mean_r": -0.5127,
   "shrunk_r": -0.315,
   "ci": [
    -0.787,
    -0.22
   ],
   "paired_ci": [
    -0.301,
    0.398
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=10to50cr & sector_state=leading",
   "n": 228,
   "mean_r": -0.5698,
   "shrunk_r": -0.6127,
   "ci": [
    -0.864,
    -0.249
   ],
   "paired_ci": [
    -0.607,
    0.344
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & confluence=eq2",
   "n": 360,
   "mean_r": -0.0426,
   "shrunk_r": -0.0234,
   "ci": [
    -0.159,
    0.084
   ],
   "paired_ci": [
    -0.064,
    0.191
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7539,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & liquidity=ge50cr",
   "n": 483,
   "mean_r": -0.0273,
   "shrunk_r": -0.0811,
   "ci": [
    -0.331,
    0.285
   ],
   "paired_ci": [
    -0.128,
    0.219
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.569,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=10to50cr & sector_state=neutral",
   "n": 499,
   "mean_r": -0.244,
   "shrunk_r": -0.2542,
   "ci": [
    -0.438,
    -0.05
   ],
   "paired_ci": [
    -0.138,
    0.316
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9932,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=ge50cr & rsi2_band=normal",
   "n": 428,
   "mean_r": -0.0911,
   "shrunk_r": -0.1533,
   "ci": [
    -0.26,
    0.081
   ],
   "paired_ci": [
    -0.133,
    0.111
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8525,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & sector_state=lagging",
   "n": 254,
   "mean_r": -0.3061,
   "shrunk_r": -0.2013,
   "ci": [
    -0.491,
    -0.116
   ],
   "paired_ci": [
    -0.279,
    0.115
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9993,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & footprint_cls=ACCUM_ABSORB",
   "n": 557,
   "mean_r": 0.0299,
   "shrunk_r": 0.0125,
   "ci": [
    -0.092,
    0.159
   ],
   "paired_ci": [
    -0.069,
    0.098
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3668,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=ge50cr & sector_state=neutral",
   "n": 508,
   "mean_r": -0.0623,
   "shrunk_r": -0.0928,
   "ci": [
    -0.141,
    0.019
   ],
   "paired_ci": [
    -0.069,
    0.116
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9365,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & sector_state=leading",
   "n": 263,
   "mean_r": -0.0129,
   "shrunk_r": -0.2235,
   "ci": [
    -0.273,
    0.267
   ],
   "paired_ci": [
    -0.263,
    0.466
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5374,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & regime=RECOVERY",
   "n": 285,
   "mean_r": -0.2038,
   "shrunk_r": -0.2001,
   "ci": [
    -0.372,
    0.006
   ],
   "paired_ci": [
    -0.111,
    0.214
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9827,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "rsi2_band=normal & sector_state=lagging",
   "n": 199,
   "mean_r": -0.3792,
   "shrunk_r": -0.315,
   "ci": [
    -0.774,
    0.04
   ],
   "paired_ci": [
    -0.424,
    0.572
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9661,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=NORMAL",
   "n": 393,
   "mean_r": -0.215,
   "shrunk_r": -0.2474,
   "ci": [
    -0.454,
    -0.003
   ],
   "paired_ci": [
    -0.215,
    0.374
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9692,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & regime=NORMAL",
   "n": 526,
   "mean_r": -0.0955,
   "shrunk_r": -0.0893,
   "ci": [
    -0.227,
    0.034
   ],
   "paired_ci": [
    -0.008,
    0.168
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9243,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & sector_state=lagging",
   "n": 493,
   "mean_r": -0.3757,
   "shrunk_r": -0.2474,
   "ci": [
    -0.516,
    -0.224
   ],
   "paired_ci": [
    -0.21,
    0.216
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & liquidity=10to50cr",
   "n": 547,
   "mean_r": -0.072,
   "shrunk_r": -0.0893,
   "ci": [
    -0.179,
    0.034
   ],
   "paired_ci": [
    -0.077,
    0.108
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9073,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & sector_state=lagging",
   "n": 230,
   "mean_r": -0.3277,
   "shrunk_r": -0.2839,
   "ci": [
    -0.549,
    -0.108
   ],
   "paired_ci": [
    -0.01,
    0.631
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9982,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & regime=NORMAL",
   "n": 488,
   "mean_r": -0.2324,
   "shrunk_r": -0.239,
   "ci": [
    -0.426,
    -0.047
   ],
   "paired_ci": [
    -0.015,
    0.418
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9919,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=STRIKE & rsi2_band=normal",
   "n": 397,
   "mean_r": -0.0142,
   "shrunk_r": -0.0928,
   "ci": [
    -0.17,
    0.141
   ],
   "paired_ci": [
    -0.082,
    0.087
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5709,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & regime=FLUSH",
   "n": 306,
   "mean_r": -0.2523,
   "shrunk_r": -0.2013,
   "ci": [
    -0.552,
    0.127
   ],
   "paired_ci": [
    -0.227,
    0.041
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9274,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & sector_state=lagging",
   "n": 445,
   "mean_r": -0.4969,
   "shrunk_r": -0.4413,
   "ci": [
    -0.649,
    -0.336
   ],
   "paired_ci": [
    -0.393,
    0.033
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & rsi2_band=normal",
   "n": 224,
   "mean_r": -0.4159,
   "shrunk_r": -0.3156,
   "ci": [
    -0.769,
    -0.045
   ],
   "paired_ci": [
    -0.55,
    0.4
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9878,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=RECOVERY & sector_state=neutral",
   "n": 360,
   "mean_r": -0.053,
   "shrunk_r": -0.0059,
   "ci": [
    -0.193,
    0.074
   ],
   "paired_ci": [
    -0.145,
    0.105
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7819,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & liquidity=ge50cr",
   "n": 450,
   "mean_r": -0.2848,
   "shrunk_r": -0.2839,
   "ci": [
    -0.427,
    -0.127
   ],
   "paired_ci": [
    -0.227,
    0.199
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & regime=NORMAL",
   "n": 488,
   "mean_r": -0.3617,
   "shrunk_r": -0.3343,
   "ci": [
    -0.546,
    -0.171
   ],
   "paired_ci": [
    -0.303,
    0.137
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=leading",
   "n": 583,
   "mean_r": 0.011,
   "shrunk_r": -0.0953,
   "ci": [
    -0.144,
    0.195
   ],
   "paired_ci": [
    0.026,
    0.264
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4492,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=10to50cr & sector_state=lagging",
   "n": 300,
   "mean_r": -0.2964,
   "shrunk_r": -0.2543,
   "ci": [
    -0.469,
    -0.116
   ],
   "paired_ci": [
    -0.206,
    0.193
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=RECOVERY & sector_state=leading",
   "n": 489,
   "mean_r": -0.0625,
   "shrunk_r": -0.0928,
   "ci": [
    -0.178,
    0.071
   ],
   "paired_ci": [
    -0.17,
    0.076
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8373,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & regime=RECOVERY",
   "n": 305,
   "mean_r": -0.2926,
   "shrunk_r": -0.2013,
   "ci": [
    -0.506,
    -0.104
   ],
   "paired_ci": [
    -0.436,
    -0.078
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9978,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=10to50cr",
   "n": 360,
   "mean_r": -0.2358,
   "shrunk_r": -0.2474,
   "ci": [
    -0.443,
    -0.015
   ],
   "paired_ci": [
    -0.18,
    0.355
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9846,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & sector_state=neutral",
   "n": 262,
   "mean_r": -0.0728,
   "shrunk_r": -0.0893,
   "ci": [
    -0.207,
    0.058
   ],
   "paired_ci": [
    -0.056,
    0.176
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8591,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & confluence=le1",
   "n": 231,
   "mean_r": -0.3446,
   "shrunk_r": -0.3143,
   "ci": [
    -0.645,
    -0.026
   ],
   "paired_ci": [
    -0.853,
    0.187
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9855,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=NORMAL & rsi2_band=normal",
   "n": 325,
   "mean_r": -0.2683,
   "shrunk_r": -0.2013,
   "ci": [
    -0.444,
    -0.109
   ],
   "paired_ci": [
    -0.204,
    0.148
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9992,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & liquidity=ge50cr",
   "n": 161,
   "mean_r": -0.1183,
   "shrunk_r": -0.1525,
   "ci": [
    -0.548,
    0.338
   ],
   "paired_ci": [
    0.171,
    1.017
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6997,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & confluence=eq2",
   "n": 262,
   "mean_r": -0.1897,
   "shrunk_r": -0.1971,
   "ci": [
    -0.346,
    -0.018
   ],
   "paired_ci": [
    -0.15,
    0.223
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9883,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=STRIKE",
   "n": 393,
   "mean_r": -0.0056,
   "shrunk_r": -0.0928,
   "ci": [
    -0.163,
    0.151
   ],
   "paired_ci": [
    -0.084,
    0.076
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.539,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & sector_state=leading",
   "n": 349,
   "mean_r": -0.1028,
   "shrunk_r": -0.0953,
   "ci": [
    -0.22,
    0.019
   ],
   "paired_ci": [
    -0.027,
    0.208
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9541,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=RECOVERY & sector_state=lagging",
   "n": 318,
   "mean_r": 0.0359,
   "shrunk_r": -0.0059,
   "ci": [
    -0.095,
    0.157
   ],
   "paired_ci": [
    -0.081,
    0.18
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.288,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & regime=RECOVERY",
   "n": 197,
   "mean_r": -0.5645,
   "shrunk_r": -0.4545,
   "ci": [
    -0.86,
    -0.255
   ],
   "paired_ci": [
    -0.597,
    0.178
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & footprint_cls=ACCUM_ABSORB",
   "n": 401,
   "mean_r": -0.2422,
   "shrunk_r": -0.1971,
   "ci": [
    -0.35,
    -0.126
   ],
   "paired_ci": [
    -0.118,
    0.102
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & liquidity=10to50cr",
   "n": 225,
   "mean_r": -0.4462,
   "shrunk_r": -0.41,
   "ci": [
    -0.76,
    -0.079
   ],
   "paired_ci": [
    -0.625,
    0.383
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9949,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & footprint_cls=CHURN_DIST",
   "n": 543,
   "mean_r": -0.1722,
   "shrunk_r": -0.2235,
   "ci": [
    -0.408,
    0.064
   ],
   "paired_ci": [
    -0.303,
    0.193
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9237,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & regime=STRIKE",
   "n": 291,
   "mean_r": 0.1182,
   "shrunk_r": -0.0582,
   "ci": [
    -0.446,
    0.739
   ],
   "paired_ci": [
    -0.178,
    0.426
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3479,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & regime=RECOVERY",
   "n": 305,
   "mean_r": -0.2505,
   "shrunk_r": -0.2277,
   "ci": [
    -0.458,
    -0.058
   ],
   "paired_ci": [
    -0.315,
    0.049
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.993,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=ge50cr & rsi2_band=washout_lt10",
   "n": 262,
   "mean_r": -0.1523,
   "shrunk_r": -0.1533,
   "ci": [
    -0.357,
    0.075
   ],
   "paired_ci": [
    -0.131,
    0.202
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9165,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & sector_state=leading",
   "n": 461,
   "mean_r": -0.0569,
   "shrunk_r": -0.0928,
   "ci": [
    -0.144,
    0.025
   ],
   "paired_ci": [
    0.01,
    0.186
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9066,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=ge50cr & sector_state=leading",
   "n": 192,
   "mean_r": -0.3912,
   "shrunk_r": -0.3103,
   "ci": [
    -0.751,
    0.032
   ],
   "paired_ci": [
    -0.893,
    0.324
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9749,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & deliv_spike=no",
   "n": 350,
   "mean_r": -0.205,
   "shrunk_r": -0.2013,
   "ci": [
    -0.533,
    0.121
   ],
   "paired_ci": [
    -0.266,
    0.141
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8905,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & sector_state=lagging",
   "n": 78,
   "mean_r": -0.7614,
   "shrunk_r": -0.3177,
   "ci": [
    -1.163,
    -0.252
   ],
   "paired_ci": [
    -0.431,
    0.868
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=NORMAL & rsi2_band=washout_lt10",
   "n": 230,
   "mean_r": -0.3417,
   "shrunk_r": -0.2013,
   "ci": [
    -0.548,
    -0.118
   ],
   "paired_ci": [
    -0.153,
    0.297
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9991,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & confluence=le1",
   "n": 352,
   "mean_r": -0.132,
   "shrunk_r": -0.1501,
   "ci": [
    -0.454,
    0.215
   ],
   "paired_ci": [
    -0.205,
    0.206
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7804,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=ge50cr",
   "n": 332,
   "mean_r": -0.1038,
   "shrunk_r": -0.2474,
   "ci": [
    -0.321,
    0.107
   ],
   "paired_ci": [
    -0.471,
    0.188
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8291,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=normal & sector_state=lagging",
   "n": 320,
   "mean_r": -0.1545,
   "shrunk_r": -0.1966,
   "ci": [
    -0.338,
    0.037
   ],
   "paired_ci": [
    -0.134,
    0.186
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9468,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & confluence=le1",
   "n": 496,
   "mean_r": -0.1691,
   "shrunk_r": -0.1893,
   "ci": [
    -0.436,
    0.093
   ],
   "paired_ci": [
    -0.329,
    0.159
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8949,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & sector_state=neutral",
   "n": 212,
   "mean_r": -0.1761,
   "shrunk_r": -0.2013,
   "ci": [
    -0.378,
    0.029
   ],
   "paired_ci": [
    -0.082,
    0.35
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9551,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & sector_state=neutral",
   "n": 182,
   "mean_r": -0.4586,
   "shrunk_r": -0.315,
   "ci": [
    -0.783,
    -0.081
   ],
   "paired_ci": [
    -0.073,
    0.66
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9948,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & liquidity=10to50cr",
   "n": 288,
   "mean_r": -0.0584,
   "shrunk_r": -0.0953,
   "ci": [
    -0.169,
    0.047
   ],
   "paired_ci": [
    -0.084,
    0.175
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8552,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & regime=FLUSH",
   "n": 260,
   "mean_r": -0.3438,
   "shrunk_r": -0.2066,
   "ci": [
    -0.625,
    -0.009
   ],
   "paired_ci": [
    -0.171,
    0.1
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9857,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & sector_state=neutral",
   "n": 106,
   "mean_r": -0.2581,
   "shrunk_r": -0.3143,
   "ci": [
    -0.744,
    0.326
   ],
   "paired_ci": [
    -0.175,
    0.985
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8279,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=neutral",
   "n": 441,
   "mean_r": -0.0705,
   "shrunk_r": -0.0953,
   "ci": [
    -0.205,
    0.076
   ],
   "paired_ci": [
    -0.173,
    0.029
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9188,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & sector_state=leading",
   "n": 237,
   "mean_r": -0.2896,
   "shrunk_r": -0.2013,
   "ci": [
    -0.487,
    -0.055
   ],
   "paired_ci": [
    -0.412,
    0.141
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9957,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & sector_state=lagging",
   "n": 146,
   "mean_r": -0.4833,
   "shrunk_r": -0.3932,
   "ci": [
    -0.742,
    -0.209
   ],
   "paired_ci": [
    -0.459,
    0.044
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9998,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & sector_state=lagging",
   "n": 223,
   "mean_r": -0.0597,
   "shrunk_r": -0.0893,
   "ci": [
    -0.188,
    0.082
   ],
   "paired_ci": [
    -0.126,
    0.155
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.807,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & confluence=eq2",
   "n": 434,
   "mean_r": -0.0624,
   "shrunk_r": -0.0516,
   "ci": [
    -0.162,
    0.039
   ],
   "paired_ci": [
    -0.015,
    0.177
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8881,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & sector_state=neutral",
   "n": 276,
   "mean_r": -0.1639,
   "shrunk_r": -0.0953,
   "ci": [
    -0.276,
    -0.045
   ],
   "paired_ci": [
    -0.166,
    0.111
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9973,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & liquidity=10to50cr",
   "n": 410,
   "mean_r": -0.2696,
   "shrunk_r": -0.2474,
   "ci": [
    -0.457,
    -0.076
   ],
   "paired_ci": [
    -0.289,
    0.249
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9972,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=RECOVERY",
   "n": 507,
   "mean_r": 0.039,
   "shrunk_r": -0.0953,
   "ci": [
    -0.097,
    0.162
   ],
   "paired_ci": [
    -0.073,
    0.107
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3556,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & sector_state=leading",
   "n": 98,
   "mean_r": -0.4843,
   "shrunk_r": -0.3156,
   "ci": [
    -0.818,
    -0.098
   ],
   "paired_ci": [
    -0.82,
    0.546
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9958,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & sector_state=lagging",
   "n": 250,
   "mean_r": -0.1011,
   "shrunk_r": -0.0953,
   "ci": [
    -0.243,
    0.039
   ],
   "paired_ci": [
    -0.144,
    0.183
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9201,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & regime=STRIKE",
   "n": 181,
   "mean_r": -0.0074,
   "shrunk_r": -0.0397,
   "ci": [
    -0.294,
    0.365
   ],
   "paired_ci": [
    -0.11,
    0.496
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5176,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=10to50cr & sector_state=lagging",
   "n": 387,
   "mean_r": -0.4985,
   "shrunk_r": -0.4083,
   "ci": [
    -0.643,
    -0.329
   ],
   "paired_ci": [
    -0.286,
    0.171
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=NORMAL & sector_state=neutral",
   "n": 150,
   "mean_r": -0.512,
   "shrunk_r": -0.315,
   "ci": [
    -0.838,
    -0.158
   ],
   "paired_ci": [
    -0.346,
    0.43
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9984,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=10to50cr & sector_state=leading",
   "n": 274,
   "mean_r": -0.2927,
   "shrunk_r": -0.2543,
   "ci": [
    -0.507,
    -0.066
   ],
   "paired_ci": [
    -0.263,
    0.206
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9954,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=NORMAL & sector_state=lagging",
   "n": 386,
   "mean_r": -0.4743,
   "shrunk_r": -0.3712,
   "ci": [
    -0.649,
    -0.312
   ],
   "paired_ci": [
    -0.249,
    0.21
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & regime=RECOVERY",
   "n": 316,
   "mean_r": -0.0171,
   "shrunk_r": -0.0953,
   "ci": [
    -0.166,
    0.119
   ],
   "paired_ci": [
    -0.101,
    0.137
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5931,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=lagging",
   "n": 430,
   "mean_r": -0.0828,
   "shrunk_r": -0.0953,
   "ci": [
    -0.252,
    0.105
   ],
   "paired_ci": [
    -0.119,
    0.064
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8183,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & regime=RECOVERY",
   "n": 406,
   "mean_r": -0.0226,
   "shrunk_r": -0.0278,
   "ci": [
    -0.283,
    0.142
   ],
   "paired_ci": [
    -0.134,
    0.172
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5827,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=RECOVERY & sector_state=leading",
   "n": 354,
   "mean_r": -0.0207,
   "shrunk_r": -0.1192,
   "ci": [
    -0.25,
    0.232
   ],
   "paired_ci": [
    -0.188,
    0.364
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.567,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=ge50cr & sector_state=lagging",
   "n": 380,
   "mean_r": -0.0229,
   "shrunk_r": -0.0928,
   "ci": [
    -0.129,
    0.08
   ],
   "paired_ci": [
    -0.08,
    0.132
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6666,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & footprint_cls=ACCUM_ABSORB",
   "n": 291,
   "mean_r": -0.1635,
   "shrunk_r": -0.2597,
   "ci": [
    -0.416,
    0.088
   ],
   "paired_ci": [
    -0.187,
    0.458
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8982,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=leading",
   "n": 303,
   "mean_r": -0.1343,
   "shrunk_r": -0.1761,
   "ci": [
    -0.382,
    0.1
   ],
   "paired_ci": [
    -0.329,
    0.353
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8626,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & confluence=eq2",
   "n": 354,
   "mean_r": -0.189,
   "shrunk_r": -0.148,
   "ci": [
    -0.292,
    -0.097
   ],
   "paired_ci": [
    -0.104,
    0.096
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9999,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & regime=STRIKE",
   "n": 190,
   "mean_r": -0.3084,
   "shrunk_r": -0.2497,
   "ci": [
    -0.493,
    -0.119
   ],
   "paired_ci": [
    -0.267,
    0.11
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=ge50cr & sector_state=neutral",
   "n": 353,
   "mean_r": -0.1969,
   "shrunk_r": -0.2385,
   "ci": [
    -0.509,
    0.083
   ],
   "paired_ci": [
    -0.371,
    0.268
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9039,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=10to50cr & sector_state=neutral",
   "n": 255,
   "mean_r": -0.2537,
   "shrunk_r": -0.2543,
   "ci": [
    -0.488,
    -0.042
   ],
   "paired_ci": [
    -0.32,
    0.152
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9871,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & regime=NORMAL",
   "n": 177,
   "mean_r": -0.21,
   "shrunk_r": -0.2013,
   "ci": [
    -0.515,
    0.123
   ],
   "paired_ci": [
    0.01,
    0.355
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9016,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & sector_state=neutral",
   "n": 211,
   "mean_r": -0.1817,
   "shrunk_r": -0.2235,
   "ci": [
    -0.54,
    0.154
   ],
   "paired_ci": [
    -0.385,
    0.475
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8476,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & regime=RECOVERY",
   "n": 433,
   "mean_r": 0.1061,
   "shrunk_r": 0.0951,
   "ci": [
    -0.062,
    0.263
   ],
   "paired_ci": [
    -0.127,
    0.132
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4849,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & liquidity=ge50cr",
   "n": 404,
   "mean_r": -0.1408,
   "shrunk_r": -0.1109,
   "ci": [
    -0.219,
    -0.057
   ],
   "paired_ci": [
    -0.05,
    0.12
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9997,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & regime=NORMAL",
   "n": 183,
   "mean_r": -0.2097,
   "shrunk_r": -0.3143,
   "ci": [
    -0.585,
    0.266
   ],
   "paired_ci": [
    -0.454,
    0.673
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.833,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & regime=STRIKE",
   "n": 315,
   "mean_r": -0.0119,
   "shrunk_r": -0.0928,
   "ci": [
    -0.181,
    0.151
   ],
   "paired_ci": [
    -0.115,
    0.073
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6693,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & regime=RECOVERY",
   "n": 249,
   "mean_r": -0.3699,
   "shrunk_r": -0.2013,
   "ci": [
    -0.673,
    -0.157
   ],
   "paired_ci": [
    -0.246,
    0.095
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9975,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=lagging",
   "n": 151,
   "mean_r": -0.4483,
   "shrunk_r": -0.315,
   "ci": [
    -0.866,
    -0.004
   ],
   "paired_ci": [
    -0.549,
    0.571
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9793,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & regime=RECOVERY",
   "n": 270,
   "mean_r": 0.0612,
   "shrunk_r": -0.1872,
   "ci": [
    -0.302,
    0.518
   ],
   "paired_ci": [
    -0.286,
    0.528
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3849,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=10to50cr & sector_state=neutral",
   "n": 167,
   "mean_r": -0.6262,
   "shrunk_r": -0.6369,
   "ci": [
    -0.978,
    -0.185
   ],
   "paired_ci": [
    -0.144,
    0.695
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.999,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & regime=RECOVERY",
   "n": 374,
   "mean_r": -0.3749,
   "shrunk_r": -0.366,
   "ci": [
    -0.526,
    -0.208
   ],
   "paired_ci": [
    -0.332,
    0.086
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & regime=NORMAL",
   "n": 263,
   "mean_r": -0.4114,
   "shrunk_r": -0.3976,
   "ci": [
    -0.614,
    -0.209
   ],
   "paired_ci": [
    -0.305,
    0.174
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & regime=NORMAL",
   "n": 376,
   "mean_r": -0.1839,
   "shrunk_r": -0.2235,
   "ci": [
    -0.448,
    0.045
   ],
   "paired_ci": [
    -0.172,
    0.417
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9282,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & regime=NORMAL",
   "n": 169,
   "mean_r": -0.3501,
   "shrunk_r": -0.315,
   "ci": [
    -0.698,
    0.036
   ],
   "paired_ci": [
    -0.502,
    0.637
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9692,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=washout_lt10 & sector_state=lagging",
   "n": 207,
   "mean_r": -0.3824,
   "shrunk_r": -0.2013,
   "ci": [
    -0.564,
    -0.183
   ],
   "paired_ci": [
    -0.237,
    0.187
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & footprint_cls=ACCUM_ABSORB",
   "n": 173,
   "mean_r": -0.3713,
   "shrunk_r": -0.3156,
   "ci": [
    -0.791,
    0.141
   ],
   "paired_ci": [
    -0.894,
    0.456
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9408,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & regime=NORMAL",
   "n": 257,
   "mean_r": -0.0793,
   "shrunk_r": -0.0917,
   "ci": [
    -0.224,
    0.07
   ],
   "paired_ci": [
    -0.082,
    0.184
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8548,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=normal & sector_state=neutral",
   "n": 269,
   "mean_r": -0.082,
   "shrunk_r": -0.1903,
   "ci": [
    -0.284,
    0.113
   ],
   "paired_ci": [
    -0.266,
    0.141
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7908,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=FLUSH & rsi2_band=washout_lt10",
   "n": 243,
   "mean_r": -0.3046,
   "shrunk_r": -0.2013,
   "ci": [
    -0.657,
    0.136
   ],
   "paired_ci": [
    -0.161,
    0.242
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9339,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=RECOVERY & rsi2_band=normal",
   "n": 276,
   "mean_r": -0.2215,
   "shrunk_r": -0.2013,
   "ci": [
    -0.471,
    -0.041
   ],
   "paired_ci": [
    -0.257,
    0.104
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9782,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & liquidity=10to50cr",
   "n": 367,
   "mean_r": -0.3338,
   "shrunk_r": -0.3144,
   "ci": [
    -0.594,
    -0.124
   ],
   "paired_ci": [
    -0.405,
    0.159
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9973,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & regime=RECOVERY",
   "n": 153,
   "mean_r": -0.2118,
   "shrunk_r": -0.2019,
   "ci": [
    -0.476,
    0.037
   ],
   "paired_ci": [
    -0.403,
    0.104
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9472,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=normal & sector_state=leading",
   "n": 293,
   "mean_r": -0.2887,
   "shrunk_r": -0.2088,
   "ci": [
    -0.482,
    -0.092
   ],
   "paired_ci": [
    -0.338,
    0.044
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9981,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & liquidity=10to50cr",
   "n": 147,
   "mean_r": -0.4945,
   "shrunk_r": -0.4049,
   "ci": [
    -0.876,
    -0.08
   ],
   "paired_ci": [
    -0.284,
    0.772
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9926,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=washout_lt10 & sector_state=leading",
   "n": 189,
   "mean_r": -0.1765,
   "shrunk_r": -0.2013,
   "ci": [
    -0.441,
    0.103
   ],
   "paired_ci": [
    -0.271,
    0.22
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8983,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & footprint_cls=CHURN_DIST",
   "n": 173,
   "mean_r": -0.5004,
   "shrunk_r": -0.455,
   "ci": [
    -0.71,
    -0.259
   ],
   "paired_ci": [
    -0.554,
    -0.021
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & liquidity=ge50cr",
   "n": 393,
   "mean_r": -0.1078,
   "shrunk_r": -0.0893,
   "ci": [
    -0.202,
    -0.016
   ],
   "paired_ci": [
    -0.04,
    0.104
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9884,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & regime=STRIKE",
   "n": 252,
   "mean_r": -0.1805,
   "shrunk_r": -0.148,
   "ci": [
    -0.332,
    -0.018
   ],
   "paired_ci": [
    -0.146,
    0.041
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9879,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=ge50cr & sector_state=lagging",
   "n": 227,
   "mean_r": -0.1747,
   "shrunk_r": -0.1538,
   "ci": [
    -0.379,
    0.03
   ],
   "paired_ci": [
    -0.154,
    0.223
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.953,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & footprint_cls=ACCUM_ABSORB",
   "n": 502,
   "mean_r": 0.0312,
   "shrunk_r": -0.0811,
   "ci": [
    -0.317,
    0.396
   ],
   "paired_ci": [
    -0.081,
    0.212
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4319,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & sector_state=lagging",
   "n": 127,
   "mean_r": -0.5327,
   "shrunk_r": -0.315,
   "ci": [
    -0.953,
    -0.041
   ],
   "paired_ci": [
    -0.693,
    0.564
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.989,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=FLUSH",
   "n": 351,
   "mean_r": -0.0561,
   "shrunk_r": -0.0928,
   "ci": [
    -0.373,
    0.206
   ],
   "paired_ci": [
    -0.215,
    0.008
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9656,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=RECOVERY & sector_state=neutral",
   "n": 318,
   "mean_r": -0.0573,
   "shrunk_r": -0.0928,
   "ci": [
    -0.172,
    0.054
   ],
   "paired_ci": [
    -0.184,
    0.067
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8397,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & sector_state=lagging",
   "n": 66,
   "mean_r": 0.0902,
   "shrunk_r": -0.3143,
   "ci": [
    -0.695,
    1.065
   ],
   "paired_ci": [
    -0.97,
    0.896
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.531,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & liquidity=10to50cr",
   "n": 237,
   "mean_r": -0.3029,
   "shrunk_r": -0.2166,
   "ci": [
    -0.711,
    0.099
   ],
   "paired_ci": [
    -0.43,
    0.218
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9287,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & confluence=eq2",
   "n": 312,
   "mean_r": -0.3959,
   "shrunk_r": -0.2597,
   "ci": [
    -0.577,
    -0.202
   ],
   "paired_ci": [
    -0.37,
    0.134
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & sector_state=neutral",
   "n": 121,
   "mean_r": 0.08,
   "shrunk_r": -0.0544,
   "ci": [
    -0.292,
    0.479
   ],
   "paired_ci": [
    -0.119,
    0.607
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3422,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=NORMAL & sector_state=lagging",
   "n": 206,
   "mean_r": -0.4184,
   "shrunk_r": -0.2653,
   "ci": [
    -0.614,
    -0.194
   ],
   "paired_ci": [
    -0.297,
    0.185
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & deliv_spike=no",
   "n": 298,
   "mean_r": -0.0316,
   "shrunk_r": -0.1201,
   "ci": [
    -0.448,
    0.343
   ],
   "paired_ci": [
    -0.222,
    0.165
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6136,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "rsi2_band=washout_lt10 & sector_state=neutral",
   "n": 182,
   "mean_r": -0.1987,
   "shrunk_r": -0.2013,
   "ci": [
    -0.446,
    0.06
   ],
   "paired_ci": [
    -0.148,
    0.366
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9382,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & sector_state=lagging",
   "n": 183,
   "mean_r": -0.2912,
   "shrunk_r": -0.2235,
   "ci": [
    -0.601,
    -0.014
   ],
   "paired_ci": [
    -0.436,
    0.195
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9741,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & regime=NORMAL",
   "n": 303,
   "mean_r": -0.1425,
   "shrunk_r": -0.0928,
   "ci": [
    -0.246,
    -0.047
   ],
   "paired_ci": [
    -0.029,
    0.18
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9975,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & footprint_cls=ACCUM_ABSORB",
   "n": 238,
   "mean_r": -0.304,
   "shrunk_r": -0.2839,
   "ci": [
    -0.541,
    -0.057
   ],
   "paired_ci": [
    -0.655,
    0.107
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9931,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & confluence=le1",
   "n": 284,
   "mean_r": -0.1877,
   "shrunk_r": -0.194,
   "ci": [
    -0.527,
    0.175
   ],
   "paired_ci": [
    -0.414,
    0.074
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.914,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & confluence=ge3",
   "n": 218,
   "mean_r": 0.0625,
   "shrunk_r": -0.0234,
   "ci": [
    -0.09,
    0.208
   ],
   "paired_ci": [
    -0.117,
    0.182
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.335,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=FLUSH & rsi2_band=normal",
   "n": 309,
   "mean_r": -0.1259,
   "shrunk_r": -0.1199,
   "ci": [
    -0.372,
    0.095
   ],
   "paired_ci": [
    -0.239,
    -0.012
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9849,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & regime=NORMAL",
   "n": 153,
   "mean_r": -0.3784,
   "shrunk_r": -0.315,
   "ci": [
    -0.799,
    0.152
   ],
   "paired_ci": [
    -0.256,
    0.834
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9406,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=NORMAL & sector_state=lagging",
   "n": 136,
   "mean_r": -0.3447,
   "shrunk_r": -0.315,
   "ci": [
    -0.861,
    0.277
   ],
   "paired_ci": [
    -0.266,
    0.968
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8824,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=RECOVERY",
   "n": 228,
   "mean_r": -0.0533,
   "shrunk_r": -0.2474,
   "ci": [
    -0.326,
    0.27
   ],
   "paired_ci": [
    -0.454,
    0.352
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6369,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & confluence=eq2",
   "n": 255,
   "mean_r": -0.1685,
   "shrunk_r": -0.0811,
   "ci": [
    -0.389,
    -0.013
   ],
   "paired_ci": [
    -0.164,
    0.131
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9606,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & liquidity=ge50cr",
   "n": 353,
   "mean_r": 0.0859,
   "shrunk_r": 0.013,
   "ci": [
    -0.176,
    0.359
   ],
   "paired_ci": [
    -0.191,
    0.453
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.2646,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & regime=RECOVERY",
   "n": 79,
   "mean_r": -0.471,
   "shrunk_r": -0.3177,
   "ci": [
    -1.005,
    0.108
   ],
   "paired_ci": [
    -0.317,
    0.954
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9514,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=10to50cr & sector_state=lagging",
   "n": 119,
   "mean_r": -0.9824,
   "shrunk_r": -0.7856,
   "ci": [
    -1.244,
    -0.665
   ],
   "paired_ci": [
    -1.085,
    -0.055
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & liquidity=ge50cr",
   "n": 242,
   "mean_r": -0.021,
   "shrunk_r": -0.0953,
   "ci": [
    -0.137,
    0.095
   ],
   "paired_ci": [
    -0.088,
    0.136
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6385,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & sector_state=leading",
   "n": 298,
   "mean_r": -0.346,
   "shrunk_r": -0.2474,
   "ci": [
    -0.562,
    -0.134
   ],
   "paired_ci": [
    -0.572,
    0.152
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9992,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & liquidity=ge50cr",
   "n": 147,
   "mean_r": 0.0786,
   "shrunk_r": -0.1009,
   "ci": [
    -0.401,
    0.7
   ],
   "paired_ci": [
    -0.804,
    0.565
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6339,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & confluence=le1",
   "n": 148,
   "mean_r": -0.3291,
   "shrunk_r": -0.3255,
   "ci": [
    -0.729,
    0.202
   ],
   "paired_ci": [
    -0.593,
    0.756
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9171,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "liquidity=ge50cr & sector_state=lagging",
   "n": 276,
   "mean_r": -0.2616,
   "shrunk_r": -0.2385,
   "ci": [
    -0.464,
    -0.053
   ],
   "paired_ci": [
    -0.392,
    0.238
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9937,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & liquidity=10to50cr",
   "n": 158,
   "mean_r": -0.6553,
   "shrunk_r": -0.6252,
   "ci": [
    -0.99,
    -0.197
   ],
   "paired_ci": [
    -0.5,
    0.531
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & regime=NORMAL",
   "n": 125,
   "mean_r": -0.328,
   "shrunk_r": -0.3156,
   "ci": [
    -0.896,
    0.242
   ],
   "paired_ci": [
    -0.863,
    0.847
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8707,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & sector_state=lagging",
   "n": 125,
   "mean_r": -0.0198,
   "shrunk_r": -0.2013,
   "ci": [
    -0.388,
    0.346
   ],
   "paired_ci": [
    -0.246,
    0.355
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5422,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=RECOVERY & sector_state=lagging",
   "n": 267,
   "mean_r": -0.0,
   "shrunk_r": -0.0928,
   "ci": [
    -0.13,
    0.142
   ],
   "paired_ci": [
    -0.026,
    0.228
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & liquidity=10to50cr",
   "n": 269,
   "mean_r": -0.165,
   "shrunk_r": -0.133,
   "ci": [
    -0.282,
    -0.05
   ],
   "paired_ci": [
    -0.088,
    0.155
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9974,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & liquidity=ge50cr",
   "n": 293,
   "mean_r": -0.2338,
   "shrunk_r": -0.2474,
   "ci": [
    -0.418,
    -0.016
   ],
   "paired_ci": [
    -0.35,
    0.237
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9887,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=RECOVERY & sector_state=neutral",
   "n": 269,
   "mean_r": -0.3448,
   "shrunk_r": -0.2124,
   "ci": [
    -0.65,
    -0.009
   ],
   "paired_ci": [
    -0.653,
    -0.068
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9921,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=le1 & regime=FLUSH",
   "n": 295,
   "mean_r": -0.0244,
   "shrunk_r": -0.0928,
   "ci": [
    -0.374,
    0.224
   ],
   "paired_ci": [
    -0.277,
    -0.027
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9914,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=RECOVERY & sector_state=leading",
   "n": 106,
   "mean_r": -0.3975,
   "shrunk_r": -0.315,
   "ci": [
    -0.897,
    0.144
   ],
   "paired_ci": [
    -1.283,
    0.26
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9328,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & footprint_cls=ACCUM_ABSORB",
   "n": 283,
   "mean_r": -0.2591,
   "shrunk_r": -0.2013,
   "ci": [
    -0.476,
    -0.07
   ],
   "paired_ci": [
    -0.218,
    0.081
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9938,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=ge50cr & sector_state=neutral",
   "n": 196,
   "mean_r": 0.0331,
   "shrunk_r": -0.1501,
   "ci": [
    -0.196,
    0.261
   ],
   "paired_ci": [
    -0.107,
    0.339
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3883,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=FLUSH & rsi2_band=normal",
   "n": 237,
   "mean_r": -0.1289,
   "shrunk_r": -0.2013,
   "ci": [
    -0.543,
    0.288
   ],
   "paired_ci": [
    -0.233,
    0.088
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.812,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & sector_state=leading",
   "n": 101,
   "mean_r": -0.0745,
   "shrunk_r": -0.1556,
   "ci": [
    -0.567,
    0.351
   ],
   "paired_ci": [
    -0.476,
    0.217
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7681,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & sector_state=neutral",
   "n": 278,
   "mean_r": -0.1163,
   "shrunk_r": -0.0928,
   "ci": [
    -0.203,
    -0.025
   ],
   "paired_ci": [
    -0.11,
    0.132
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9948,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & rsi2_band=normal",
   "n": 240,
   "mean_r": -0.1729,
   "shrunk_r": -0.2013,
   "ci": [
    -0.429,
    0.104
   ],
   "paired_ci": [
    -0.249,
    0.196
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8982,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=ge50cr & sector_state=neutral",
   "n": 105,
   "mean_r": -0.0408,
   "shrunk_r": -0.0537,
   "ci": [
    -0.531,
    0.479
   ],
   "paired_ci": [
    -0.389,
    0.756
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5629,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=NORMAL & sector_state=neutral",
   "n": 168,
   "mean_r": -0.1486,
   "shrunk_r": -0.1914,
   "ci": [
    -0.401,
    0.151
   ],
   "paired_ci": [
    -0.281,
    0.298
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8543,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & sector_state=leading",
   "n": 223,
   "mean_r": 0.0424,
   "shrunk_r": -0.0589,
   "ci": [
    -0.083,
    0.173
   ],
   "paired_ci": [
    0.003,
    0.298
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.2582,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "liquidity=ge50cr & sector_state=leading",
   "n": 208,
   "mean_r": -0.1815,
   "shrunk_r": -0.1537,
   "ci": [
    -0.431,
    0.058
   ],
   "paired_ci": [
    -0.369,
    0.012
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9669,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=STRIKE",
   "n": 261,
   "mean_r": 0.1545,
   "shrunk_r": -0.0953,
   "ci": [
    -0.413,
    0.711
   ],
   "paired_ci": [
    -0.203,
    0.263
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4004,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=STRIKE & sector_state=leading",
   "n": 189,
   "mean_r": 0.1842,
   "shrunk_r": -0.0539,
   "ci": [
    -0.273,
    0.706
   ],
   "paired_ci": [
    -0.056,
    0.548
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2304,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & rsi2_band=washout_lt10",
   "n": 168,
   "mean_r": -0.1778,
   "shrunk_r": -0.2013,
   "ci": [
    -0.601,
    0.261
   ],
   "paired_ci": [
    -0.359,
    0.298
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7906,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=10to50cr",
   "n": 308,
   "mean_r": -0.1558,
   "shrunk_r": -0.2013,
   "ci": [
    -0.437,
    0.081
   ],
   "paired_ci": [
    -0.224,
    0.196
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8808,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=neutral",
   "n": 195,
   "mean_r": -0.0702,
   "shrunk_r": -0.1667,
   "ci": [
    -0.43,
    0.281
   ],
   "paired_ci": [
    -0.326,
    0.467
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6507,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & liquidity=10to50cr",
   "n": 155,
   "mean_r": -0.3142,
   "shrunk_r": -0.2638,
   "ci": [
    -0.537,
    -0.062
   ],
   "paired_ci": [
    -0.557,
    0.164
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9952,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & sector_state=leading",
   "n": 112,
   "mean_r": -0.5945,
   "shrunk_r": -0.315,
   "ci": [
    -0.934,
    -0.154
   ],
   "paired_ci": [
    -0.771,
    0.448
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9986,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & sector_state=neutral",
   "n": 57,
   "mean_r": -0.4427,
   "shrunk_r": -0.3156,
   "ci": [
    -1.126,
    0.351
   ],
   "paired_ci": [
    -1.355,
    0.688
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.88,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=ge50cr",
   "n": 318,
   "mean_r": -0.114,
   "shrunk_r": -0.2013,
   "ci": [
    -0.336,
    0.102
   ],
   "paired_ci": [
    -0.238,
    0.059
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8813,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & liquidity=10to50cr",
   "n": 124,
   "mean_r": -0.6696,
   "shrunk_r": -0.5443,
   "ci": [
    -1.082,
    -0.245
   ],
   "paired_ci": [
    -0.757,
    0.201
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9991,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & liquidity=10to50cr",
   "n": 160,
   "mean_r": -0.21,
   "shrunk_r": -0.1019,
   "ci": [
    -0.437,
    0.012
   ],
   "paired_ci": [
    -0.216,
    0.241
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9666,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & confluence=ge3",
   "n": 136,
   "mean_r": -0.147,
   "shrunk_r": -0.1971,
   "ci": [
    -0.304,
    0.038
   ],
   "paired_ci": [
    -0.058,
    0.341
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.954,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=NORMAL & sector_state=leading",
   "n": 138,
   "mean_r": -0.3174,
   "shrunk_r": -0.2352,
   "ci": [
    -0.519,
    -0.112
   ],
   "paired_ci": [
    -0.151,
    0.34
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9989,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & sector_state=neutral",
   "n": 172,
   "mean_r": -0.0829,
   "shrunk_r": -0.0925,
   "ci": [
    -0.213,
    0.057
   ],
   "paired_ci": [
    -0.235,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8857,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & regime=FLUSH",
   "n": 197,
   "mean_r": -0.2454,
   "shrunk_r": -0.148,
   "ci": [
    -0.435,
    -0.056
   ],
   "paired_ci": [
    -0.309,
    -0.06
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9982,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=STRIKE & sector_state=neutral",
   "n": 151,
   "mean_r": -0.1143,
   "shrunk_r": -0.0539,
   "ci": [
    -0.467,
    0.283
   ],
   "paired_ci": [
    -0.369,
    0.145
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8035,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3 & regime=NORMAL",
   "n": 254,
   "mean_r": -0.424,
   "shrunk_r": -0.4046,
   "ci": [
    -0.621,
    -0.208
   ],
   "paired_ci": [
    -0.096,
    0.767
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & confluence=eq2",
   "n": 89,
   "mean_r": -0.385,
   "shrunk_r": -0.3177,
   "ci": [
    -0.865,
    0.213
   ],
   "paired_ci": [
    -0.04,
    1.215
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9192,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=RECOVERY & sector_state=lagging",
   "n": 229,
   "mean_r": -0.2012,
   "shrunk_r": -0.182,
   "ci": [
    -0.405,
    0.039
   ],
   "paired_ci": [
    -0.307,
    0.296
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9622,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & deliv_spike=yes",
   "n": 137,
   "mean_r": -0.2224,
   "shrunk_r": -0.2013,
   "ci": [
    -0.459,
    0.03
   ],
   "paired_ci": [
    -0.274,
    0.256
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9627,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & regime=RECOVERY",
   "n": 284,
   "mean_r": -0.0463,
   "shrunk_r": -0.2235,
   "ci": [
    -0.452,
    0.35
   ],
   "paired_ci": [
    -0.528,
    0.282
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7242,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & footprint_cls=CHURN_DIST",
   "n": 165,
   "mean_r": -0.0346,
   "shrunk_r": -0.2013,
   "ci": [
    -0.366,
    0.32
   ],
   "paired_ci": [
    -0.292,
    0.251
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5783,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & regime=RECOVERY",
   "n": 191,
   "mean_r": -0.0001,
   "shrunk_r": -0.0718,
   "ci": [
    -0.161,
    0.128
   ],
   "paired_ci": [
    -0.082,
    0.178
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5006,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=STRIKE & rsi2_band=normal",
   "n": 205,
   "mean_r": -0.2082,
   "shrunk_r": -0.2211,
   "ci": [
    -0.463,
    0.053
   ],
   "paired_ci": [
    -0.601,
    0.095
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9431,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & confluence=eq2",
   "n": 231,
   "mean_r": -0.32,
   "shrunk_r": -0.2839,
   "ci": [
    -0.562,
    -0.052
   ],
   "paired_ci": [
    -0.399,
    0.288
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.993,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & liquidity=ge50cr",
   "n": 92,
   "mean_r": -0.0182,
   "shrunk_r": -0.2158,
   "ci": [
    -0.616,
    0.554
   ],
   "paired_ci": [
    -0.926,
    0.772
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5705,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & regime=NORMAL",
   "n": 158,
   "mean_r": -0.0997,
   "shrunk_r": -0.0953,
   "ci": [
    -0.347,
    0.16
   ],
   "paired_ci": [
    -0.158,
    0.372
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7796,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & sector_state=lagging",
   "n": 205,
   "mean_r": -0.1205,
   "shrunk_r": -0.0928,
   "ci": [
    -0.229,
    -0.001
   ],
   "paired_ci": [
    -0.088,
    0.174
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9809,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & sector_state=neutral",
   "n": 115,
   "mean_r": -0.1348,
   "shrunk_r": -0.2013,
   "ci": [
    -0.514,
    0.256
   ],
   "paired_ci": [
    -0.675,
    -0.032
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9844,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & sector_state=lagging",
   "n": 55,
   "mean_r": -0.4007,
   "shrunk_r": -0.3156,
   "ci": [
    -1.184,
    0.62
   ],
   "paired_ci": [
    -1.077,
    1.029
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.808,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & regime=RECOVERY",
   "n": 119,
   "mean_r": -0.4486,
   "shrunk_r": -0.3143,
   "ci": [
    -0.848,
    0.014
   ],
   "paired_ci": [
    -1.091,
    -0.002
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9793,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=FLUSH & rsi2_band=normal",
   "n": 126,
   "mean_r": -0.4153,
   "shrunk_r": -0.2423,
   "ci": [
    -0.689,
    -0.057
   ],
   "paired_ci": [
    -0.365,
    0.107
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.995,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & footprint_cls=CHURN_DIST",
   "n": 91,
   "mean_r": -0.8128,
   "shrunk_r": -0.4609,
   "ci": [
    -1.158,
    -0.391
   ],
   "paired_ci": [
    -0.475,
    0.585
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & liquidity=ge50cr",
   "n": 171,
   "mean_r": 0.0025,
   "shrunk_r": -0.1395,
   "ci": [
    -0.277,
    0.309
   ],
   "paired_ci": [
    -0.157,
    0.287
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4932,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & regime=RECOVERY",
   "n": 217,
   "mean_r": -0.02,
   "shrunk_r": -0.0928,
   "ci": [
    -0.145,
    0.114
   ],
   "paired_ci": [
    -0.092,
    0.178
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6187,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=FLUSH & sector_state=lagging",
   "n": 153,
   "mean_r": -0.2044,
   "shrunk_r": -0.2013,
   "ci": [
    -0.543,
    0.204
   ],
   "paired_ci": [
    -0.157,
    0.288
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8583,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & liquidity=10to50cr",
   "n": 138,
   "mean_r": -0.2886,
   "shrunk_r": -0.2013,
   "ci": [
    -0.542,
    -0.013
   ],
   "paired_ci": [
    -0.298,
    0.324
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9838,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & sector_state=leading",
   "n": 110,
   "mean_r": -0.7155,
   "shrunk_r": -0.315,
   "ci": [
    -1.124,
    -0.226
   ],
   "paired_ci": [
    -1.234,
    0.2
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9991,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & liquidity=10to50cr",
   "n": 136,
   "mean_r": -0.2895,
   "shrunk_r": -0.251,
   "ci": [
    -0.57,
    -0.035
   ],
   "paired_ci": [
    -0.236,
    0.375
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9831,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & liquidity=ge50cr",
   "n": 100,
   "mean_r": -0.1014,
   "shrunk_r": -0.2236,
   "ci": [
    -0.644,
    0.618
   ],
   "paired_ci": [
    -0.671,
    0.969
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6235,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & confluence=eq2",
   "n": 132,
   "mean_r": -0.3273,
   "shrunk_r": -0.2013,
   "ci": [
    -0.541,
    -0.095
   ],
   "paired_ci": [
    -0.158,
    0.268
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.998,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=RECOVERY & rsi2_band=washout_lt10",
   "n": 98,
   "mean_r": -0.2693,
   "shrunk_r": -0.2013,
   "ci": [
    -0.59,
    0.066
   ],
   "paired_ci": [
    -0.617,
    -0.006
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9772,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & liquidity=10to50cr",
   "n": 111,
   "mean_r": -0.0685,
   "shrunk_r": -0.0928,
   "ci": [
    -0.217,
    0.09
   ],
   "paired_ci": [
    -0.118,
    0.255
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8091,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & sector_state=neutral",
   "n": 205,
   "mean_r": -0.1814,
   "shrunk_r": -0.2474,
   "ci": [
    -0.461,
    0.106
   ],
   "paired_ci": [
    -0.301,
    0.434
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8951,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & liquidity=10to50cr",
   "n": 193,
   "mean_r": -0.2609,
   "shrunk_r": -0.2276,
   "ci": [
    -0.606,
    0.113
   ],
   "paired_ci": [
    -0.497,
    0.1
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9226,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=RECOVERY & sector_state=lagging",
   "n": 121,
   "mean_r": -0.1235,
   "shrunk_r": -0.1404,
   "ci": [
    -0.389,
    0.085
   ],
   "paired_ci": [
    -0.232,
    0.29
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8464,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & regime=RECOVERY",
   "n": 254,
   "mean_r": -0.1034,
   "shrunk_r": -0.0893,
   "ci": [
    -0.26,
    0.053
   ],
   "paired_ci": [
    -0.242,
    0.032
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9335,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & confluence=ge3",
   "n": 218,
   "mean_r": -0.073,
   "shrunk_r": -0.0516,
   "ci": [
    -0.185,
    0.041
   ],
   "paired_ci": [
    -0.078,
    0.168
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8973,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & confluence=eq2",
   "n": 220,
   "mean_r": -0.017,
   "shrunk_r": -0.0893,
   "ci": [
    -0.178,
    0.132
   ],
   "paired_ci": [
    -0.066,
    0.207
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5852,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3 & liquidity=10to50cr",
   "n": 190,
   "mean_r": -0.2349,
   "shrunk_r": -0.2474,
   "ci": [
    -0.514,
    0.051
   ],
   "paired_ci": [
    -0.225,
    0.516
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9484,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=NORMAL",
   "n": 209,
   "mean_r": -0.25,
   "shrunk_r": -0.2013,
   "ci": [
    -0.446,
    -0.027
   ],
   "paired_ci": [
    -0.226,
    0.199
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9903,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & sector_state=lagging",
   "n": 130,
   "mean_r": -0.1163,
   "shrunk_r": -0.0988,
   "ci": [
    -0.289,
    0.047
   ],
   "paired_ci": [
    -0.214,
    0.144
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9126,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & sector_state=leading",
   "n": 87,
   "mean_r": -0.0072,
   "shrunk_r": -0.2013,
   "ci": [
    -0.631,
    0.605
   ],
   "paired_ci": [
    -0.614,
    0.493
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5848,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & footprint_cls=QUIET",
   "n": 115,
   "mean_r": -0.4386,
   "shrunk_r": -0.2013,
   "ci": [
    -0.667,
    -0.233
   ],
   "paired_ci": [
    -0.357,
    0.125
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=STRIKE & sector_state=lagging",
   "n": 120,
   "mean_r": 0.1648,
   "shrunk_r": -0.0539,
   "ci": [
    -0.396,
    0.71
   ],
   "paired_ci": [
    -0.23,
    0.324
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3697,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & sector_state=leading",
   "n": 203,
   "mean_r": -0.0843,
   "shrunk_r": -0.0928,
   "ci": [
    -0.209,
    0.052
   ],
   "paired_ci": [
    -0.062,
    0.234
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8973,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & rsi2_band=washout_lt10",
   "n": 164,
   "mean_r": -0.1992,
   "shrunk_r": -0.2013,
   "ci": [
    -0.583,
    0.232
   ],
   "paired_ci": [
    -0.239,
    0.215
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.831,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & liquidity=ge50cr",
   "n": 83,
   "mean_r": 0.3273,
   "shrunk_r": 0.1356,
   "ci": [
    -0.439,
    1.214
   ],
   "paired_ci": [
    -0.201,
    1.564
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2188,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "liquidity=ge50cr & sector_state=lagging",
   "n": 80,
   "mean_r": 0.5179,
   "shrunk_r": 0.1363,
   "ci": [
    -0.28,
    1.463
   ],
   "paired_ci": [
    0.174,
    1.735
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.122,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & confluence=eq2",
   "n": 97,
   "mean_r": -0.234,
   "shrunk_r": -0.3143,
   "ci": [
    -0.711,
    0.256
   ],
   "paired_ci": [
    -0.966,
    0.665
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8286,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=FLUSH & sector_state=leading",
   "n": 160,
   "mean_r": -0.1681,
   "shrunk_r": -0.2013,
   "ci": [
    -0.583,
    0.297
   ],
   "paired_ci": [
    -0.408,
    0.121
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8562,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=RECOVERY & sector_state=neutral",
   "n": 102,
   "mean_r": -0.5029,
   "shrunk_r": -0.315,
   "ci": [
    -0.966,
    0.038
   ],
   "paired_ci": [
    -0.351,
    0.719
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9752,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & rsi2_band=normal",
   "n": 193,
   "mean_r": 0.004,
   "shrunk_r": -0.2013,
   "ci": [
    -0.354,
    0.354
   ],
   "paired_ci": [
    -0.386,
    0.073
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9093,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & footprint_cls=ACCUM_ABSORB",
   "n": 163,
   "mean_r": 0.0036,
   "shrunk_r": -0.2235,
   "ci": [
    -0.329,
    0.292
   ],
   "paired_ci": [
    -0.365,
    0.495
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4909,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=STRIKE & sector_state=leading",
   "n": 165,
   "mean_r": -0.0588,
   "shrunk_r": -0.0928,
   "ci": [
    -0.208,
    0.13
   ],
   "paired_ci": [
    -0.18,
    0.145
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7522,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=lagging",
   "n": 151,
   "mean_r": -0.4808,
   "shrunk_r": -0.3751,
   "ci": [
    -0.752,
    -0.182
   ],
   "paired_ci": [
    -0.812,
    0.183
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9995,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=CHURN_DIST & regime=FLUSH",
   "n": 77,
   "mean_r": -0.5197,
   "shrunk_r": -0.396,
   "ci": [
    -0.743,
    -0.23
   ],
   "paired_ci": [
    -0.576,
    0.039
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & regime=STRIKE",
   "n": 162,
   "mean_r": -0.2736,
   "shrunk_r": -0.2474,
   "ci": [
    -0.591,
    0.036
   ],
   "paired_ci": [
    -0.636,
    0.048
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9564,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & regime=RECOVERY",
   "n": 172,
   "mean_r": 0.0319,
   "shrunk_r": -0.0996,
   "ci": [
    -0.254,
    0.358
   ],
   "paired_ci": [
    -0.371,
    0.532
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.419,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & regime=NORMAL",
   "n": 107,
   "mean_r": -0.1656,
   "shrunk_r": -0.2013,
   "ci": [
    -0.465,
    0.156
   ],
   "paired_ci": [
    -0.424,
    0.497
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.852,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & liquidity=ge50cr",
   "n": 164,
   "mean_r": 0.1125,
   "shrunk_r": -0.1036,
   "ci": [
    -0.343,
    0.551
   ],
   "paired_ci": [
    -0.193,
    0.284
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3542,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & confluence=ge3",
   "n": 149,
   "mean_r": -0.2063,
   "shrunk_r": -0.148,
   "ci": [
    -0.362,
    -0.046
   ],
   "paired_ci": [
    -0.227,
    0.115
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9948,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & regime=NORMAL",
   "n": 105,
   "mean_r": -0.1742,
   "shrunk_r": -0.1344,
   "ci": [
    -0.324,
    -0.017
   ],
   "paired_ci": [
    -0.192,
    0.166
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.987,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3 & regime=NORMAL",
   "n": 76,
   "mean_r": -0.4885,
   "shrunk_r": -0.315,
   "ci": [
    -1.083,
    0.295
   ],
   "paired_ci": [
    -0.355,
    0.698
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9177,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & liquidity=ge50cr",
   "n": 198,
   "mean_r": -0.0429,
   "shrunk_r": -0.0655,
   "ci": [
    -0.157,
    0.067
   ],
   "paired_ci": [
    -0.09,
    0.186
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7734,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & footprint_cls=QUIET",
   "n": 125,
   "mean_r": -0.2124,
   "shrunk_r": -0.0886,
   "ci": [
    -0.473,
    0.051
   ],
   "paired_ci": [
    -0.324,
    0.269
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.944,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & regime=STRIKE",
   "n": 69,
   "mean_r": 0.1714,
   "shrunk_r": 0.0002,
   "ci": [
    -0.354,
    0.633
   ],
   "paired_ci": [
    -0.351,
    0.458
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3977,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=FLUSH & sector_state=neutral",
   "n": 120,
   "mean_r": -0.3196,
   "shrunk_r": -0.2013,
   "ci": [
    -0.691,
    0.138
   ],
   "paired_ci": [
    -0.035,
    0.35
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9346,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=lagging",
   "n": 205,
   "mean_r": -0.0687,
   "shrunk_r": -0.2013,
   "ci": [
    -0.312,
    0.167
   ],
   "paired_ci": [
    -0.082,
    0.366
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7131,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=no & regime=STRIKE",
   "n": 164,
   "mean_r": 0.1433,
   "shrunk_r": -0.1279,
   "ci": [
    -0.355,
    0.583
   ],
   "paired_ci": [
    -0.268,
    0.342
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.406,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & regime=FLUSH",
   "n": 79,
   "mean_r": -0.4926,
   "shrunk_r": -0.253,
   "ci": [
    -0.751,
    -0.049
   ],
   "paired_ci": [
    -0.414,
    0.188
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.997,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=STRIKE & rsi2_band=normal",
   "n": 61,
   "mean_r": 0.1365,
   "shrunk_r": -0.315,
   "ci": [
    -0.56,
    0.74
   ],
   "paired_ci": [
    -1.162,
    1.19
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4907,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & regime=STRIKE",
   "n": 102,
   "mean_r": -0.0086,
   "shrunk_r": -0.0953,
   "ci": [
    -0.292,
    0.246
   ],
   "paired_ci": [
    -0.362,
    0.312
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5578,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & confluence=ge3",
   "n": 176,
   "mean_r": -0.0881,
   "shrunk_r": -0.0811,
   "ci": [
    -0.276,
    0.064
   ],
   "paired_ci": [
    -0.178,
    0.085
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8452,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & regime=STRIKE",
   "n": 138,
   "mean_r": -0.3344,
   "shrunk_r": -0.3231,
   "ci": [
    -0.588,
    -0.061
   ],
   "paired_ci": [
    -0.479,
    0.37
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9936,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & footprint_cls=CHURN_DIST",
   "n": 100,
   "mean_r": 0.2537,
   "shrunk_r": -0.0304,
   "ci": [
    -0.465,
    1.015
   ],
   "paired_ci": [
    -0.591,
    1.305
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2508,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=RECOVERY & sector_state=neutral",
   "n": 112,
   "mean_r": 0.0163,
   "shrunk_r": -0.0495,
   "ci": [
    -0.263,
    0.296
   ],
   "paired_ci": [
    -0.415,
    0.314
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.607,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & regime=NORMAL",
   "n": 86,
   "mean_r": -0.3197,
   "shrunk_r": -0.2784,
   "ci": [
    -0.599,
    -0.001
   ],
   "paired_ci": [
    -0.491,
    0.251
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9819,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3 & liquidity=ge50cr",
   "n": 175,
   "mean_r": -0.3903,
   "shrunk_r": -0.2474,
   "ci": [
    -0.642,
    -0.111
   ],
   "paired_ci": [
    -0.089,
    1.104
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.998,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & liquidity=ge50cr",
   "n": 110,
   "mean_r": -0.0266,
   "shrunk_r": -0.0924,
   "ci": [
    -0.266,
    0.252
   ],
   "paired_ci": [
    -0.15,
    0.357
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5797,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3 & liquidity=10to50cr",
   "n": 66,
   "mean_r": -0.6775,
   "shrunk_r": -0.5617,
   "ci": [
    -1.097,
    -0.182
   ],
   "paired_ci": [
    -0.645,
    0.747
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9981,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=leading",
   "n": 194,
   "mean_r": -0.1433,
   "shrunk_r": -0.2013,
   "ci": [
    -0.445,
    0.12
   ],
   "paired_ci": [
    -0.289,
    0.12
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.84,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & sector_state=neutral",
   "n": 63,
   "mean_r": -0.1952,
   "shrunk_r": -0.315,
   "ci": [
    -0.785,
    0.453
   ],
   "paired_ci": [
    -0.729,
    0.939
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7317,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3 & sector_state=leading",
   "n": 155,
   "mean_r": -0.4918,
   "shrunk_r": -0.281,
   "ci": [
    -0.719,
    -0.249
   ],
   "paired_ci": [
    -0.333,
    0.98
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=RECOVERY & sector_state=leading",
   "n": 112,
   "mean_r": -0.5009,
   "shrunk_r": -0.3785,
   "ci": [
    -0.841,
    -0.163
   ],
   "paired_ci": [
    -0.769,
    -0.013
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9981,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & sector_state=neutral",
   "n": 173,
   "mean_r": -0.1679,
   "shrunk_r": -0.2013,
   "ci": [
    -0.411,
    0.074
   ],
   "paired_ci": [
    -0.448,
    0.013
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9678,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & confluence=ge3",
   "n": 155,
   "mean_r": -0.2197,
   "shrunk_r": -0.2597,
   "ci": [
    -0.576,
    0.135
   ],
   "paired_ci": [
    -0.14,
    1.199
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8872,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=le1 & regime=STRIKE",
   "n": 131,
   "mean_r": 0.0093,
   "shrunk_r": -0.2013,
   "ci": [
    -0.432,
    0.422
   ],
   "paired_ci": [
    -0.484,
    0.488
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4968,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & liquidity=ge50cr",
   "n": 97,
   "mean_r": -0.045,
   "shrunk_r": -0.1102,
   "ci": [
    -0.275,
    0.202
   ],
   "paired_ci": [
    -0.31,
    0.367
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6443,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & sector_state=lagging",
   "n": 142,
   "mean_r": -0.2177,
   "shrunk_r": -0.2474,
   "ci": [
    -0.501,
    0.056
   ],
   "paired_ci": [
    -0.306,
    0.515
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9373,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=RECOVERY & sector_state=lagging",
   "n": 49,
   "mean_r": -0.607,
   "shrunk_r": -0.315,
   "ci": [
    -1.007,
    -0.118
   ],
   "paired_ci": [
    -1.225,
    0.428
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9963,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & regime=STRIKE",
   "n": 202,
   "mean_r": 0.4153,
   "shrunk_r": 0.046,
   "ci": [
    -0.455,
    1.258
   ],
   "paired_ci": [
    -0.099,
    0.572
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.171,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & confluence=eq2",
   "n": 160,
   "mean_r": 0.115,
   "shrunk_r": -0.0677,
   "ci": [
    -0.28,
    0.494
   ],
   "paired_ci": [
    -0.371,
    0.603
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3203,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & regime=STRIKE",
   "n": 146,
   "mean_r": -0.1963,
   "shrunk_r": -0.2187,
   "ci": [
    -0.455,
    0.078
   ],
   "paired_ci": [
    -0.709,
    0.252
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9256,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & regime=RECOVERY",
   "n": 82,
   "mean_r": -0.5559,
   "shrunk_r": -0.3156,
   "ci": [
    -0.957,
    -0.037
   ],
   "paired_ci": [
    -0.507,
    0.278
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9911,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & sector_state=lagging",
   "n": 92,
   "mean_r": -0.1208,
   "shrunk_r": -0.0953,
   "ci": [
    -0.409,
    0.161
   ],
   "paired_ci": [
    -0.256,
    0.339
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.797,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=FLUSH",
   "n": 177,
   "mean_r": -0.0118,
   "shrunk_r": -0.2013,
   "ci": [
    -0.61,
    0.541
   ],
   "paired_ci": [
    -0.225,
    0.258
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.516,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & sector_state=neutral",
   "n": 141,
   "mean_r": -0.0841,
   "shrunk_r": -0.0928,
   "ci": [
    -0.216,
    0.054
   ],
   "paired_ci": [
    -0.122,
    0.222
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8891,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=STRIKE & sector_state=neutral",
   "n": 115,
   "mean_r": 0.001,
   "shrunk_r": -0.0928,
   "ci": [
    -0.209,
    0.202
   ],
   "paired_ci": [
    -0.156,
    0.147
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5232,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=le1 & regime=FLUSH",
   "n": 83,
   "mean_r": -0.4847,
   "shrunk_r": -0.3665,
   "ci": [
    -0.696,
    -0.238
   ],
   "paired_ci": [
    -0.337,
    0.203
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=STRIKE",
   "n": 47,
   "mean_r": -0.065,
   "shrunk_r": -0.2007,
   "ci": [
    -0.658,
    0.521
   ],
   "paired_ci": [
    -1.562,
    0.87
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7115,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & regime=RECOVERY",
   "n": 53,
   "mean_r": -0.3512,
   "shrunk_r": -0.315,
   "ci": [
    -1.011,
    0.481
   ],
   "paired_ci": [
    -0.731,
    0.756
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8219,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & regime=RECOVERY",
   "n": 60,
   "mean_r": -0.5859,
   "shrunk_r": -0.315,
   "ci": [
    -1.03,
    -0.068
   ],
   "paired_ci": [
    -1.368,
    0.611
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9915,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & regime=RECOVERY",
   "n": 89,
   "mean_r": -0.1888,
   "shrunk_r": -0.0953,
   "ci": [
    -0.459,
    0.105
   ],
   "paired_ci": [
    -0.272,
    0.263
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9053,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & sector_state=lagging",
   "n": 89,
   "mean_r": -0.2449,
   "shrunk_r": -0.2013,
   "ci": [
    -0.469,
    -0.006
   ],
   "paired_ci": [
    -0.293,
    0.433
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9809,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & regime=NORMAL",
   "n": 115,
   "mean_r": -0.1776,
   "shrunk_r": -0.1799,
   "ci": [
    -0.541,
    0.121
   ],
   "paired_ci": [
    -0.351,
    0.195
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8535,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & footprint_cls=ACCUM_ABSORB",
   "n": 190,
   "mean_r": 0.0342,
   "shrunk_r": -0.0654,
   "ci": [
    -0.425,
    0.401
   ],
   "paired_ci": [
    -0.199,
    0.291
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4356,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & footprint_cls=CHURN_DIST",
   "n": 73,
   "mean_r": -0.1437,
   "shrunk_r": -0.148,
   "ci": [
    -0.319,
    0.04
   ],
   "paired_ci": [
    -0.164,
    0.209
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9417,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & footprint_cls=QUIET",
   "n": 82,
   "mean_r": -0.1278,
   "shrunk_r": -0.1971,
   "ci": [
    -0.394,
    0.154
   ],
   "paired_ci": [
    -0.198,
    0.376
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8197,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & sector_state=neutral",
   "n": 93,
   "mean_r": -0.1765,
   "shrunk_r": -0.0953,
   "ci": [
    -0.426,
    0.106
   ],
   "paired_ci": [
    -0.36,
    0.244
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9033,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & liquidity=ge50cr",
   "n": 96,
   "mean_r": 0.0095,
   "shrunk_r": -0.0949,
   "ci": [
    -0.289,
    0.289
   ],
   "paired_ci": [
    -0.293,
    0.356
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4743,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & confluence=ge3",
   "n": 146,
   "mean_r": -0.3572,
   "shrunk_r": -0.2839,
   "ci": [
    -0.604,
    -0.102
   ],
   "paired_ci": [
    -0.295,
    0.514
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9974,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=FLUSH & sector_state=leading",
   "n": 131,
   "mean_r": -0.1024,
   "shrunk_r": -0.0928,
   "ci": [
    -0.454,
    0.192
   ],
   "paired_ci": [
    -0.335,
    0.044
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9338,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & sector_state=neutral",
   "n": 65,
   "mean_r": -0.0322,
   "shrunk_r": -0.315,
   "ci": [
    -0.734,
    0.782
   ],
   "paired_ci": [
    -0.02,
    1.775
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5332,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & sector_state=leading",
   "n": 83,
   "mean_r": -0.0957,
   "shrunk_r": -0.0953,
   "ci": [
    -0.354,
    0.176
   ],
   "paired_ci": [
    -0.088,
    0.394
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7605,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & sector_state=neutral",
   "n": 79,
   "mean_r": -0.0503,
   "shrunk_r": -0.2013,
   "ci": [
    -0.413,
    0.37
   ],
   "paired_ci": [
    -0.661,
    0.381
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7008,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & regime=NORMAL",
   "n": 70,
   "mean_r": -0.3104,
   "shrunk_r": -0.2269,
   "ci": [
    -0.639,
    0.144
   ],
   "paired_ci": [
    -0.472,
    0.464
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9399,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & footprint_cls=CHURN_DIST",
   "n": 70,
   "mean_r": 0.0329,
   "shrunk_r": -0.0516,
   "ci": [
    -0.18,
    0.24
   ],
   "paired_ci": [
    -0.147,
    0.389
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.3794,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & confluence=ge3",
   "n": 47,
   "mean_r": -0.5431,
   "shrunk_r": -0.3177,
   "ci": [
    -1.076,
    0.115
   ],
   "paired_ci": [
    -0.504,
    1.033
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9631,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & sector_state=leading",
   "n": 70,
   "mean_r": -0.1592,
   "shrunk_r": -0.0928,
   "ci": [
    -0.338,
    0.021
   ],
   "paired_ci": [
    -0.109,
    0.318
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9589,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & regime=STRIKE",
   "n": 96,
   "mean_r": -0.3774,
   "shrunk_r": -0.2013,
   "ci": [
    -0.62,
    0.049
   ],
   "paired_ci": [
    -0.192,
    0.448
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9865,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & confluence=eq2",
   "n": 53,
   "mean_r": -0.3284,
   "shrunk_r": -0.3221,
   "ci": [
    -1.008,
    0.539
   ],
   "paired_ci": [
    -0.819,
    0.855
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7974,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3 & sector_state=leading",
   "n": 51,
   "mean_r": -0.635,
   "shrunk_r": -0.315,
   "ci": [
    -1.17,
    -0.015
   ],
   "paired_ci": [
    -1.285,
    0.673
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9844,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & sector_state=leading",
   "n": 87,
   "mean_r": -0.0635,
   "shrunk_r": -0.2013,
   "ci": [
    -0.408,
    0.235
   ],
   "paired_ci": [
    -0.17,
    0.412
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6507,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & regime=STRIKE",
   "n": 45,
   "mean_r": 0.0992,
   "shrunk_r": -0.2572,
   "ci": [
    -0.733,
    0.973
   ],
   "paired_ci": [
    -1.847,
    1.154
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6746,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=10to50cr & rsi2_band=washout_lt10",
   "n": 41,
   "mean_r": -0.0315,
   "shrunk_r": -0.0963,
   "ci": [
    -0.39,
    0.375
   ],
   "paired_ci": [
    -0.636,
    0.427
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.65,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & sector_state=lagging",
   "n": 68,
   "mean_r": -0.5404,
   "shrunk_r": -0.4903,
   "ci": [
    -0.768,
    -0.289
   ],
   "paired_ci": [
    -0.457,
    0.15
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=RECOVERY",
   "n": 152,
   "mean_r": -0.229,
   "shrunk_r": -0.2013,
   "ci": [
    -0.535,
    -0.022
   ],
   "paired_ci": [
    -0.459,
    0.086
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9599,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & sector_state=leading",
   "n": 66,
   "mean_r": -0.2769,
   "shrunk_r": -0.2013,
   "ci": [
    -0.537,
    0.042
   ],
   "paired_ci": [
    -0.453,
    0.093
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9696,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=STRIKE & sector_state=lagging",
   "n": 94,
   "mean_r": 0.0448,
   "shrunk_r": -0.0928,
   "ci": [
    -0.179,
    0.288
   ],
   "paired_ci": [
    -0.239,
    0.159
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6532,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=CHURN_DIST & regime=STRIKE",
   "n": 79,
   "mean_r": 0.0298,
   "shrunk_r": -0.1971,
   "ci": [
    -0.459,
    0.504
   ],
   "paired_ci": [
    -0.467,
    0.485
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4852,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & regime=RECOVERY",
   "n": 64,
   "mean_r": -0.1471,
   "shrunk_r": -0.2013,
   "ci": [
    -0.448,
    0.16
   ],
   "paired_ci": [
    -0.525,
    0.1
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9087,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=STRIKE & rsi2_band=normal",
   "n": 116,
   "mean_r": -0.0209,
   "shrunk_r": -0.2013,
   "ci": [
    -0.544,
    0.424
   ],
   "paired_ci": [
    -0.403,
    0.213
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7273,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & sector_state=lagging",
   "n": 48,
   "mean_r": -0.2209,
   "shrunk_r": -0.315,
   "ci": [
    -0.942,
    0.652
   ],
   "paired_ci": [
    -0.976,
    1.367
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7065,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3 & liquidity=ge50cr",
   "n": 48,
   "mean_r": 0.1166,
   "shrunk_r": -0.186,
   "ci": [
    -0.736,
    1.284
   ],
   "paired_ci": [
    -0.566,
    1.161
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4105,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & sector_state=lagging",
   "n": 45,
   "mean_r": -0.0825,
   "shrunk_r": -0.315,
   "ci": [
    -1.041,
    1.162
   ],
   "paired_ci": [
    -0.256,
    1.429
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5584,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3 & sector_state=neutral",
   "n": 101,
   "mean_r": -0.1535,
   "shrunk_r": -0.2417,
   "ci": [
    -0.518,
    0.259
   ],
   "paired_ci": [
    -0.253,
    0.713
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7807,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & regime=STRIKE",
   "n": 46,
   "mean_r": 0.1643,
   "shrunk_r": -0.3143,
   "ci": [
    -0.668,
    0.907
   ],
   "paired_ci": [
    -0.95,
    1.595
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3413,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & liquidity=ge50cr",
   "n": 68,
   "mean_r": -0.0962,
   "shrunk_r": -0.0928,
   "ci": [
    -0.261,
    0.071
   ],
   "paired_ci": [
    -0.239,
    0.165
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8721,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & footprint_cls=CHURN_DIST",
   "n": 50,
   "mean_r": -0.5557,
   "shrunk_r": -0.3156,
   "ci": [
    -1.102,
    0.089
   ],
   "paired_ci": [
    -0.516,
    1.138
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9663,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & sector_state=lagging",
   "n": 66,
   "mean_r": -0.2888,
   "shrunk_r": -0.2013,
   "ci": [
    -0.609,
    0.059
   ],
   "paired_ci": [
    -0.479,
    0.278
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.955,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & liquidity=ge50cr",
   "n": 61,
   "mean_r": -0.175,
   "shrunk_r": -0.2013,
   "ci": [
    -0.464,
    0.157
   ],
   "paired_ci": [
    -0.383,
    0.283
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8654,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & footprint_cls=ACCUM_ABSORB",
   "n": 153,
   "mean_r": -0.1138,
   "shrunk_r": -0.2013,
   "ci": [
    -0.54,
    0.358
   ],
   "paired_ci": [
    -0.42,
    0.157
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8142,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & regime=RECOVERY",
   "n": 114,
   "mean_r": -0.0284,
   "shrunk_r": -0.0928,
   "ci": [
    -0.226,
    0.168
   ],
   "paired_ci": [
    -0.171,
    0.295
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6114,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & regime=RECOVERY",
   "n": 69,
   "mean_r": -0.2942,
   "shrunk_r": -0.2336,
   "ci": [
    -0.64,
    -0.03
   ],
   "paired_ci": [
    -0.53,
    0.215
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9706,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & sector_state=neutral",
   "n": 64,
   "mean_r": -0.0127,
   "shrunk_r": -0.2013,
   "ci": [
    -0.363,
    0.351
   ],
   "paired_ci": [
    -0.194,
    0.705
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5278,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & deliv_spike=yes",
   "n": 57,
   "mean_r": 0.0262,
   "shrunk_r": -0.2013,
   "ci": [
    -0.433,
    0.58
   ],
   "paired_ci": [
    -0.679,
    0.796
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4596,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=FLUSH & sector_state=neutral",
   "n": 114,
   "mean_r": 0.0578,
   "shrunk_r": -0.0928,
   "ci": [
    -0.245,
    0.279
   ],
   "paired_ci": [
    -0.262,
    0.057
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8961,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=FLUSH & sector_state=leading",
   "n": 48,
   "mean_r": -0.3233,
   "shrunk_r": -0.2423,
   "ci": [
    -0.519,
    0.043
   ],
   "paired_ci": [
    -0.618,
    0.254
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9879,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & regime=STRIKE",
   "n": 68,
   "mean_r": 0.0529,
   "shrunk_r": -0.0787,
   "ci": [
    -0.156,
    0.277
   ],
   "paired_ci": [
    -0.106,
    0.308
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.316,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & footprint_cls=QUIET",
   "n": 63,
   "mean_r": 0.0081,
   "shrunk_r": -0.0811,
   "ci": [
    -0.435,
    0.492
   ],
   "paired_ci": [
    -0.147,
    0.424
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4864,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=FLUSH & sector_state=lagging",
   "n": 94,
   "mean_r": -0.0997,
   "shrunk_r": -0.0928,
   "ci": [
    -0.443,
    0.167
   ],
   "paired_ci": [
    -0.327,
    0.111
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8331,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & regime=RECOVERY",
   "n": 55,
   "mean_r": -0.0429,
   "shrunk_r": -0.0624,
   "ci": [
    -0.285,
    0.356
   ],
   "paired_ci": [
    -0.65,
    0.197
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8527,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & sector_state=leading",
   "n": 51,
   "mean_r": -0.4217,
   "shrunk_r": -0.3649,
   "ci": [
    -0.739,
    -0.045
   ],
   "paired_ci": [
    -0.33,
    0.444
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9914,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3 & regime=RECOVERY",
   "n": 89,
   "mean_r": 0.0915,
   "shrunk_r": -0.0466,
   "ci": [
    -0.374,
    0.651
   ],
   "paired_ci": [
    -0.033,
    1.043
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3632,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=STRIKE & sector_state=leading",
   "n": 84,
   "mean_r": -0.4751,
   "shrunk_r": -0.4502,
   "ci": [
    -0.841,
    -0.101
   ],
   "paired_ci": [
    -0.876,
    0.126
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9941,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & sector_state=lagging",
   "n": 88,
   "mean_r": -0.136,
   "shrunk_r": -0.0928,
   "ci": [
    -0.302,
    0.032
   ],
   "paired_ci": [
    -0.197,
    0.256
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9448,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & regime=FLUSH",
   "n": 88,
   "mean_r": -0.7726,
   "shrunk_r": -0.7198,
   "ci": [
    -0.957,
    -0.309
   ],
   "paired_ci": [
    -0.207,
    0.244
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & regime=FLUSH",
   "n": 62,
   "mean_r": -0.2418,
   "shrunk_r": -0.2013,
   "ci": [
    -0.611,
    0.209
   ],
   "paired_ci": [
    -0.749,
    0.2
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8762,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & confluence=ge3",
   "n": 44,
   "mean_r": 0.3057,
   "shrunk_r": -0.3143,
   "ci": [
    -0.653,
    1.703
   ],
   "paired_ci": [
    -0.071,
    1.737
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.3055,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=NORMAL & rsi2_band=washout_lt10",
   "n": 40,
   "mean_r": -0.2276,
   "shrunk_r": -0.1621,
   "ci": [
    -0.589,
    0.093
   ],
   "paired_ci": [
    -0.702,
    0.05
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9554,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & sector_state=neutral",
   "n": 66,
   "mean_r": 0.1237,
   "shrunk_r": 0.0162,
   "ci": [
    -0.276,
    0.574
   ],
   "paired_ci": [
    -0.351,
    0.751
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2842,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=STRIKE & rsi2_band=washout_lt10",
   "n": 68,
   "mean_r": 0.2106,
   "shrunk_r": -0.2013,
   "ci": [
    -0.338,
    0.688
   ],
   "paired_ci": [
    -0.116,
    0.621
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2105,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & sector_state=neutral",
   "n": 54,
   "mean_r": -0.0242,
   "shrunk_r": -0.0928,
   "ci": [
    -0.265,
    0.208
   ],
   "paired_ci": [
    -0.192,
    0.338
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5794,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & sector_state=lagging",
   "n": 46,
   "mean_r": 0.0026,
   "shrunk_r": -0.0928,
   "ci": [
    -0.188,
    0.205
   ],
   "paired_ci": [
    -0.478,
    0.222
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7633,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & confluence=eq2",
   "n": 46,
   "mean_r": -0.3483,
   "shrunk_r": -0.3008,
   "ci": [
    -0.745,
    0.112
   ],
   "paired_ci": [
    -0.622,
    0.5
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9444,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & regime=RECOVERY",
   "n": 70,
   "mean_r": 0.0994,
   "shrunk_r": 0.019,
   "ci": [
    -0.423,
    0.695
   ],
   "paired_ci": [
    -0.586,
    0.153
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8746,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & confluence=ge3",
   "n": 100,
   "mean_r": -0.0623,
   "shrunk_r": -0.0893,
   "ci": [
    -0.235,
    0.101
   ],
   "paired_ci": [
    -0.02,
    0.415
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7662,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=TRENDING & rsi2_band=washout_lt10",
   "n": 34,
   "mean_r": -0.0901,
   "shrunk_r": -0.1971,
   "ci": [
    -0.541,
    0.427
   ],
   "paired_ci": [
    -0.515,
    0.646
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6424,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=STRIKE",
   "n": 59,
   "mean_r": -0.2377,
   "shrunk_r": -0.2474,
   "ci": [
    -0.649,
    0.293
   ],
   "paired_ci": [
    -0.713,
    0.111
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9239,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & regime=STRIKE",
   "n": 109,
   "mean_r": 0.071,
   "shrunk_r": -0.0893,
   "ci": [
    -0.207,
    0.33
   ],
   "paired_ci": [
    -0.174,
    0.068
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8047,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & regime=RECOVERY",
   "n": 33,
   "mean_r": 0.1597,
   "shrunk_r": -0.0324,
   "ci": [
    -0.138,
    0.445
   ],
   "paired_ci": [
    -0.055,
    0.645
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.1415,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=FLUSH & sector_state=neutral",
   "n": 43,
   "mean_r": -0.3537,
   "shrunk_r": -0.2423,
   "ci": [
    -0.81,
    0.121
   ],
   "paired_ci": [
    -0.628,
    -0.0
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.975,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & footprint_cls=QUIET",
   "n": 45,
   "mean_r": 0.1937,
   "shrunk_r": -0.0089,
   "ci": [
    -0.263,
    0.857
   ],
   "paired_ci": [
    -0.119,
    1.259
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2489,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "liquidity=ge50cr & rsi2_band=washout_lt10",
   "n": 41,
   "mean_r": -0.2237,
   "shrunk_r": -0.0937,
   "ci": [
    -0.555,
    0.196
   ],
   "paired_ci": [
    -0.226,
    0.503
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8785,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & regime=FLUSH",
   "n": 44,
   "mean_r": -0.4731,
   "shrunk_r": -0.3369,
   "ci": [
    -0.825,
    -0.032
   ],
   "paired_ci": [
    -0.455,
    0.213
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9903,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & regime=RECOVERY",
   "n": 62,
   "mean_r": 0.027,
   "shrunk_r": -0.0664,
   "ci": [
    -0.375,
    0.333
   ],
   "paired_ci": [
    0.168,
    0.746
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4405,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & regime=FLUSH",
   "n": 128,
   "mean_r": 0.3429,
   "shrunk_r": 0.2548,
   "ci": [
    -0.427,
    0.488
   ],
   "paired_ci": [
    -0.348,
    -0.018
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9851,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & regime=STRIKE",
   "n": 48,
   "mean_r": 0.6691,
   "shrunk_r": 0.4196,
   "ci": [
    0.309,
    1.07
   ],
   "paired_ci": [
    0.082,
    0.67
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.0061,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & confluence=ge3",
   "n": 64,
   "mean_r": -0.4176,
   "shrunk_r": -0.2972,
   "ci": [
    -0.858,
    0.022
   ],
   "paired_ci": [
    -0.296,
    0.735
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9686,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=ge3 & sector_state=lagging",
   "n": 76,
   "mean_r": -0.1716,
   "shrunk_r": -0.2434,
   "ci": [
    -0.571,
    0.223
   ],
   "paired_ci": [
    -0.172,
    0.899
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8016,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=STRIKE & sector_state=leading",
   "n": 72,
   "mean_r": 0.1232,
   "shrunk_r": -0.2013,
   "ci": [
    -0.444,
    0.688
   ],
   "paired_ci": [
    -0.462,
    0.658
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3658,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & regime=STRIKE",
   "n": 63,
   "mean_r": 0.0453,
   "shrunk_r": -0.0928,
   "ci": [
    -0.141,
    0.252
   ],
   "paired_ci": [
    -0.006,
    0.384
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3258,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=FLUSH & sector_state=lagging",
   "n": 39,
   "mean_r": -0.5302,
   "shrunk_r": -0.2423,
   "ci": [
    -0.889,
    -0.049
   ],
   "paired_ci": [
    -0.146,
    0.513
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9933,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=eq2 & regime=FLUSH",
   "n": 37,
   "mean_r": -0.2818,
   "shrunk_r": -0.0953,
   "ci": [
    -0.711,
    0.273
   ],
   "paired_ci": [
    -0.364,
    0.447
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8692,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=STRIKE & sector_state=leading",
   "n": 29,
   "mean_r": -0.7117,
   "shrunk_r": -0.6727,
   "ci": [
    -1.201,
    0.132
   ],
   "paired_ci": [
    -2.229,
    0.373
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9818,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & regime=FLUSH",
   "n": 43,
   "mean_r": -0.3046,
   "shrunk_r": -0.2214,
   "ci": [
    -0.705,
    0.148
   ],
   "paired_ci": [
    -0.493,
    0.222
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9192,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & rsi2_band=washout_lt10",
   "n": 27,
   "mean_r": -0.1002,
   "shrunk_r": -0.0234,
   "ci": [
    -0.527,
    0.192
   ],
   "paired_ci": [
    -0.489,
    0.233
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7565,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=washout_lt10 & sector_state=lagging",
   "n": 28,
   "mean_r": -0.0605,
   "shrunk_r": -0.094,
   "ci": [
    -0.551,
    0.414
   ],
   "paired_ci": [
    -0.44,
    0.672
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5971,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & deliv_spike=yes",
   "n": 58,
   "mean_r": -0.4155,
   "shrunk_r": -0.3346,
   "ci": [
    -0.717,
    -0.121
   ],
   "paired_ci": [
    -1.001,
    -0.145
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9969,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3 & regime=RECOVERY",
   "n": 30,
   "mean_r": -0.2118,
   "shrunk_r": -0.315,
   "ci": [
    -0.918,
    0.68
   ],
   "paired_ci": [
    -1.828,
    1.086
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6983,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3 & sector_state=neutral",
   "n": 27,
   "mean_r": -0.485,
   "shrunk_r": -0.315,
   "ci": [
    -1.055,
    0.194
   ],
   "paired_ci": [
    -0.619,
    0.855
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.936,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & regime=STRIKE",
   "n": 84,
   "mean_r": 0.5898,
   "shrunk_r": 0.4559,
   "ci": [
    -0.386,
    1.084
   ],
   "paired_ci": [
    -0.375,
    0.305
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.5799,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & regime=FLUSH",
   "n": 86,
   "mean_r": 0.4724,
   "shrunk_r": 0.1188,
   "ci": [
    -0.906,
    0.82
   ],
   "paired_ci": [
    -0.181,
    0.435
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2095,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=washout_lt10 & sector_state=neutral",
   "n": 29,
   "mean_r": -0.3828,
   "shrunk_r": -0.1137,
   "ci": [
    -0.729,
    -0.012
   ],
   "paired_ci": [
    -0.809,
    0.383
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9818,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=STRIKE",
   "n": 88,
   "mean_r": 0.0558,
   "shrunk_r": -0.2013,
   "ci": [
    -0.499,
    0.504
   ],
   "paired_ci": [
    -0.26,
    0.184
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6314,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=STRIKE & sector_state=neutral",
   "n": 59,
   "mean_r": 0.5647,
   "shrunk_r": 0.4357,
   "ci": [
    0.099,
    1.193
   ],
   "paired_ci": [
    -0.412,
    1.097
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.1868,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=STRIKE & sector_state=lagging",
   "n": 47,
   "mean_r": 0.0813,
   "shrunk_r": -0.2013,
   "ci": [
    -0.538,
    0.722
   ],
   "paired_ci": [
    -0.383,
    0.743
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4001,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "rsi2_band=washout_lt10 & sector_state=leading",
   "n": 25,
   "mean_r": 0.0932,
   "shrunk_r": -0.0865,
   "ci": [
    -0.316,
    0.556
   ],
   "paired_ci": [
    -0.396,
    0.789
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3377,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=eq2 & regime=FLUSH",
   "n": 62,
   "mean_r": -0.1361,
   "shrunk_r": -0.0928,
   "ci": [
    -0.409,
    0.131
   ],
   "paired_ci": [
    -0.169,
    0.345
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8385,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=ge3 & sector_state=lagging",
   "n": 24,
   "mean_r": 0.1159,
   "shrunk_r": -0.315,
   "ci": [
    -1.195,
    2.399
   ],
   "paired_ci": [
    -0.444,
    1.796
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4497,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "regime=STRIKE & sector_state=neutral",
   "n": 51,
   "mean_r": 0.0642,
   "shrunk_r": -0.2013,
   "ci": [
    -0.519,
    0.448
   ],
   "paired_ci": [
    -0.591,
    0.04
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9565,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=FLUSH & rsi2_band=normal",
   "n": 61,
   "mean_r": -0.6632,
   "shrunk_r": -0.429,
   "ci": [
    -1.058,
    -0.253
   ],
   "paired_ci": [
    -0.779,
    0.149
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9994,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3 & liquidity=10to50cr",
   "n": 30,
   "mean_r": -0.3553,
   "shrunk_r": -0.2244,
   "ci": [
    -0.733,
    0.044
   ],
   "paired_ci": [
    -0.626,
    0.453
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9635,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=FLUSH & rsi2_band=washout_lt10",
   "n": 67,
   "mean_r": 0.3206,
   "shrunk_r": 0.2015,
   "ci": [
    -0.342,
    0.493
   ],
   "paired_ci": [
    -0.262,
    0.194
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.615,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=RECOVERY & rsi2_band=washout_lt10",
   "n": 21,
   "mean_r": 0.2195,
   "shrunk_r": -0.0059,
   "ci": [
    -0.431,
    0.926
   ],
   "paired_ci": [
    -0.351,
    1.188
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.263,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & footprint_cls=CHURN_DIST",
   "n": 36,
   "mean_r": -0.1655,
   "shrunk_r": -0.0893,
   "ci": [
    -0.472,
    0.136
   ],
   "paired_ci": [
    -0.337,
    0.174
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.857,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=FLUSH",
   "n": 53,
   "mean_r": -0.2569,
   "shrunk_r": -0.0953,
   "ci": [
    -0.67,
    0.3
   ],
   "paired_ci": [
    -0.386,
    0.45
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8505,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & confluence=eq2",
   "n": 54,
   "mean_r": 0.3844,
   "shrunk_r": 0.0343,
   "ci": [
    -0.172,
    0.758
   ],
   "paired_ci": [
    -0.262,
    0.616
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.2147,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & confluence=ge3",
   "n": 23,
   "mean_r": -1.1758,
   "shrunk_r": -1.1253,
   "ci": [
    -1.349,
    -0.996
   ],
   "paired_ci": [
    -2.526,
    -0.045
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=10to50cr & rsi2_band=washout_lt10",
   "n": 56,
   "mean_r": 0.1834,
   "shrunk_r": -0.0025,
   "ci": [
    -0.33,
    0.449
   ],
   "paired_ci": [
    -0.18,
    0.194
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4708,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=STRIKE & sector_state=neutral",
   "n": 14,
   "mean_r": 1.891,
   "shrunk_r": 0.6692,
   "ci": [
    -0.069,
    4.173
   ],
   "paired_ci": [
    0.606,
    5.113
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.0403,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=TRENDING & rsi2_band=washout_lt10",
   "n": 39,
   "mean_r": 0.043,
   "shrunk_r": -0.0962,
   "ci": [
    -0.317,
    0.317
   ],
   "paired_ci": [
    -0.296,
    0.399
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3952,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "liquidity=ge50cr & rsi2_band=washout_lt10",
   "n": 55,
   "mean_r": 0.261,
   "shrunk_r": 0.1914,
   "ci": [
    -0.064,
    0.424
   ],
   "paired_ci": [
    -0.103,
    0.628
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.0796,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=STRIKE & sector_state=lagging",
   "n": 43,
   "mean_r": -0.6771,
   "shrunk_r": -0.6094,
   "ci": [
    -1.097,
    -0.139
   ],
   "paired_ci": [
    -1.571,
    0.478
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9972,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & regime=FLUSH",
   "n": 36,
   "mean_r": -0.6328,
   "shrunk_r": -0.5856,
   "ci": [
    -0.882,
    -0.542
   ],
   "paired_ci": [
    -0.42,
    0.151
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=FLUSH & rsi2_band=normal",
   "n": 31,
   "mean_r": -0.3442,
   "shrunk_r": -0.315,
   "ci": [
    -1.165,
    0.741
   ],
   "paired_ci": [
    -3.212,
    0.929
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8601,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & footprint_cls=QUIET",
   "n": 39,
   "mean_r": -0.2252,
   "shrunk_r": -0.2013,
   "ci": [
    -0.771,
    0.283
   ],
   "paired_ci": [
    -1.125,
    0.22
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9064,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=CHURN_DIST & regime=FLUSH",
   "n": 49,
   "mean_r": -0.6488,
   "shrunk_r": -0.3652,
   "ci": [
    -1.052,
    -0.175
   ],
   "paired_ci": [
    -0.409,
    0.367
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9981,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3 & regime=NORMAL",
   "n": 22,
   "mean_r": -0.7074,
   "shrunk_r": -0.6337,
   "ci": [
    -0.968,
    -0.407
   ],
   "paired_ci": [
    -1.129,
    0.047
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=TRENDING & confluence=ge3",
   "n": 18,
   "mean_r": -0.1446,
   "shrunk_r": -0.2013,
   "ci": [
    -0.69,
    0.432
   ],
   "paired_ci": [
    -0.833,
    0.985
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6933,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=TRENDING & regime=FLUSH",
   "n": 43,
   "mean_r": -0.8729,
   "shrunk_r": -0.6411,
   "ci": [
    -1.162,
    -0.431
   ],
   "paired_ci": [
    -1.013,
    0.243
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "footprint_cls=QUIET & regime=STRIKE",
   "n": 19,
   "mean_r": -0.0988,
   "shrunk_r": -0.0953,
   "ci": [
    -0.654,
    0.363
   ],
   "paired_ci": [
    -0.658,
    0.155
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8874,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & regime=FLUSH",
   "n": 51,
   "mean_r": -0.2539,
   "shrunk_r": -0.0893,
   "ci": [
    -0.661,
    0.117
   ],
   "paired_ci": [
    -0.086,
    0.405
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8996,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=MIXED & rsi2_band=washout_lt10",
   "n": 21,
   "mean_r": -0.2236,
   "shrunk_r": -0.0811,
   "ci": [
    -0.739,
    0.386
   ],
   "paired_ci": [
    -0.537,
    0.92
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7821,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=eq2 & regime=STRIKE",
   "n": 40,
   "mean_r": 0.2042,
   "shrunk_r": -0.0872,
   "ci": [
    -0.532,
    0.698
   ],
   "paired_ci": [
    -0.521,
    0.522
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4993,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=CHOP & regime=STRIKE",
   "n": 2,
   "mean_r": 1.3278,
   "shrunk_r": -0.3177,
   "ci": [
    null,
    null
   ],
   "paired_ci": [
    null,
    null
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=eq2 & regime=STRIKE",
   "n": 11,
   "mean_r": -0.3692,
   "shrunk_r": -0.315,
   "ci": [
    -1.284,
    1.306
   ],
   "paired_ci": [
    -0.362,
    2.441
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7119,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "confluence=ge3 & regime=FLUSH",
   "n": 14,
   "mean_r": -0.3623,
   "shrunk_r": -0.0994,
   "ci": [
    -0.851,
    0.317
   ],
   "paired_ci": [
    -1.576,
    0.173
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9421,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3 & liquidity=ge50cr",
   "n": 17,
   "mean_r": -0.0098,
   "shrunk_r": -0.1834,
   "ci": [
    -0.503,
    0.512
   ],
   "paired_ci": [
    -1.416,
    0.209
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9273,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=CHOP & rsi2_band=washout_lt10",
   "n": 51,
   "mean_r": 0.4408,
   "shrunk_r": 0.3944,
   "ci": [
    -0.328,
    0.525
   ],
   "paired_ci": [
    -0.445,
    0.078
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9155,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=TRENDING & regime=FLUSH",
   "n": 24,
   "mean_r": -0.1935,
   "shrunk_r": -0.3143,
   "ci": [
    -1.287,
    1.314
   ],
   "paired_ci": [
    -4.748,
    1.119
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8873,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "liquidity=10to50cr & rsi2_band=normal",
   "n": 26,
   "mean_r": 0.0986,
   "shrunk_r": -0.0204,
   "ci": [
    -0.17,
    0.365
   ],
   "paired_ci": [
    -0.65,
    0.133
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.9022,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=le1 & regime=FLUSH",
   "n": 39,
   "mean_r": -0.4466,
   "shrunk_r": -0.2474,
   "ci": [
    -0.964,
    0.198
   ],
   "paired_ci": [
    -0.922,
    0.573
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9341,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=MIXED & regime=STRIKE",
   "n": 47,
   "mean_r": -0.1006,
   "shrunk_r": -0.2235,
   "ci": [
    -0.767,
    0.394
   ],
   "paired_ci": [
    -1.833,
    -0.015
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9768,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=washout_lt10 & sector_state=lagging",
   "n": 37,
   "mean_r": 0.2592,
   "shrunk_r": 0.1111,
   "ci": [
    -0.123,
    0.466
   ],
   "paired_ci": [
    -0.072,
    0.631
   ],
   "q_grid": 1.0,
   "status": "PROMISING",
   "stable_halves": true,
   "p_approx": 0.0596,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=STRIKE & sector_state=lagging",
   "n": 11,
   "mean_r": -0.0128,
   "shrunk_r": -0.1342,
   "ci": [
    -1.222,
    1.605
   ],
   "paired_ci": [
    -3.733,
    0.881
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8872,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "confluence=eq2 & regime=STRIKE",
   "n": 29,
   "mean_r": 0.1737,
   "shrunk_r": -0.1673,
   "ci": [
    -0.543,
    0.824
   ],
   "paired_ci": [
    -0.647,
    1.045
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3224,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=washout_lt10 & sector_state=leading",
   "n": 28,
   "mean_r": 0.2227,
   "shrunk_r": 0.1111,
   "ci": [
    -0.354,
    0.466
   ],
   "paired_ci": [
    -0.294,
    0.084
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8619,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & regime=FLUSH",
   "n": 25,
   "mean_r": 0.0914,
   "shrunk_r": -0.0354,
   "ci": [
    -0.138,
    0.354
   ],
   "paired_ci": [
    -0.62,
    0.033
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.961,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & regime=STRIKE",
   "n": 20,
   "mean_r": 0.4098,
   "shrunk_r": -0.2418,
   "ci": [
    -0.398,
    1.767
   ],
   "paired_ci": [
    -2.032,
    0.346
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9177,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "confluence=le1 & regime=FLUSH",
   "n": 22,
   "mean_r": -0.6629,
   "shrunk_r": -0.4205,
   "ci": [
    -1.179,
    -0.119
   ],
   "paired_ci": [
    -4.616,
    -0.258
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9929,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & regime=STRIKE",
   "n": 31,
   "mean_r": -0.1518,
   "shrunk_r": -0.0928,
   "ci": [
    -0.554,
    0.194
   ],
   "paired_ci": [
    -0.416,
    0.112
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8704,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=FLUSH",
   "n": 17,
   "mean_r": -0.9386,
   "shrunk_r": -0.5879,
   "ci": [
    -1.366,
    -0.264
   ],
   "paired_ci": [
    -5.258,
    -0.175
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9996,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "regime=FLUSH & sector_state=leading",
   "n": 35,
   "mean_r": -0.3207,
   "shrunk_r": -0.429,
   "ci": [
    -0.934,
    0.531
   ],
   "paired_ci": [
    -0.664,
    0.598
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8046,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP & rsi2_band=normal",
   "n": 26,
   "mean_r": 0.1314,
   "shrunk_r": 0.069,
   "ci": [
    -0.117,
    0.382
   ],
   "paired_ci": [
    -0.314,
    0.303
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5139,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3 & sector_state=leading",
   "n": 15,
   "mean_r": -0.6637,
   "shrunk_r": -0.633,
   "ci": [
    -0.93,
    -0.349
   ],
   "paired_ci": [
    -1.603,
    -0.22
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3 & sector_state=neutral",
   "n": 14,
   "mean_r": -0.5151,
   "shrunk_r": -0.4738,
   "ci": [
    -0.921,
    -0.063
   ],
   "paired_ci": [
    -1.188,
    0.369
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9907,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "liquidity=ge50cr & rsi2_band=normal",
   "n": 23,
   "mean_r": -0.1884,
   "shrunk_r": -0.1249,
   "ci": [
    -0.555,
    0.174
   ],
   "paired_ci": [
    -1.054,
    0.065
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9584,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & regime=STRIKE",
   "n": 14,
   "mean_r": 0.8131,
   "shrunk_r": -0.315,
   "ci": [
    -0.965,
    3.093
   ],
   "paired_ci": [
    -0.932,
    3.976
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2161,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "footprint_cls=CHURN_DIST & regime=STRIKE",
   "n": 16,
   "mean_r": -0.2128,
   "shrunk_r": -0.1054,
   "ci": [
    -0.672,
    0.243
   ],
   "paired_ci": [
    -0.278,
    0.634
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.819,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "confluence=le1 & liquidity=10to50cr",
   "n": 25,
   "mean_r": 0.1452,
   "shrunk_r": 0.048,
   "ci": [
    -0.139,
    0.398
   ],
   "paired_ci": [
    -0.647,
    0.097
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.9263,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "rsi2_band=washout_lt10 & sector_state=neutral",
   "n": 33,
   "mean_r": 0.1881,
   "shrunk_r": 0.1111,
   "ci": [
    -0.429,
    0.496
   ],
   "paired_ci": [
    -0.186,
    0.333
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.2894,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=FLUSH & rsi2_band=washout_lt10",
   "n": 8,
   "mean_r": -0.4251,
   "shrunk_r": -0.2423,
   "ci": [
    -0.878,
    0.227
   ],
   "paired_ci": [
    -0.933,
    0.985
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9342,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "regime=NORMAL & rsi2_band=normal",
   "n": 20,
   "mean_r": -0.0984,
   "shrunk_r": -0.1002,
   "ci": [
    -0.441,
    0.223
   ],
   "paired_ci": [
    -1.229,
    -0.02
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9786,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "regime=RECOVERY & rsi2_band=normal",
   "n": 25,
   "mean_r": 0.0159,
   "shrunk_r": -0.1002,
   "ci": [
    -0.304,
    0.345
   ],
   "paired_ci": [
    -0.757,
    0.099
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.934,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "regime=FLUSH & sector_state=leading",
   "n": 19,
   "mean_r": -0.1064,
   "shrunk_r": -0.315,
   "ci": [
    -1.109,
    2.1
   ],
   "paired_ci": [
    -3.366,
    2.384
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6311,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=CHOP & confluence=ge3",
   "n": 10,
   "mean_r": -0.8863,
   "shrunk_r": -0.7247,
   "ci": [
    -1.152,
    -0.526
   ],
   "paired_ci": [
    -2.044,
    -0.134
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP & confluence=le1",
   "n": 24,
   "mean_r": 0.1584,
   "shrunk_r": 0.069,
   "ci": [
    -0.096,
    0.409
   ],
   "paired_ci": [
    -0.314,
    0.299
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.5191,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "confluence=le1 & regime=RECOVERY",
   "n": 24,
   "mean_r": 0.0139,
   "shrunk_r": -0.1002,
   "ci": [
    -0.314,
    0.335
   ],
   "paired_ci": [
    -0.757,
    0.107
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9298,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "deliv_spike=yes & regime=STRIKE",
   "n": 19,
   "mean_r": -0.5759,
   "shrunk_r": -0.2013,
   "ci": [
    -0.969,
    -0.026
   ],
   "paired_ci": [
    -0.561,
    0.605
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9917,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3 & sector_state=lagging",
   "n": 13,
   "mean_r": 0.5044,
   "shrunk_r": 0.3002,
   "ci": [
    -0.19,
    1.208
   ],
   "paired_ci": [
    -0.33,
    1.656
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.0953,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP & sector_state=leading",
   "n": 11,
   "mean_r": -0.0938,
   "shrunk_r": 0.0333,
   "ci": [
    -0.546,
    0.294
   ],
   "paired_ci": [
    -0.521,
    0.487
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6693,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "confluence=le1 & liquidity=ge50cr",
   "n": 20,
   "mean_r": -0.2004,
   "shrunk_r": -0.1424,
   "ci": [
    -0.578,
    0.167
   ],
   "paired_ci": [
    -1.235,
    -0.02
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9785,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "regime=NORMAL & rsi2_band=washout_lt10",
   "n": 19,
   "mean_r": -0.0889,
   "shrunk_r": -0.0928,
   "ci": [
    -0.349,
    0.174
   ],
   "paired_ci": [
    -0.178,
    0.774
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7475,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "chop_er15=MIXED & regime=STRIKE",
   "n": 13,
   "mean_r": -0.145,
   "shrunk_r": -0.3156,
   "ci": [
    -1.129,
    0.642
   ],
   "paired_ci": [
    -5.091,
    1.262
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8813,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "chop_er15=CHOP & regime=FLUSH",
   "n": 19,
   "mean_r": 0.3143,
   "shrunk_r": 0.0796,
   "ci": [
    null,
    null
   ],
   "paired_ci": [
    null,
    null
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 1.0,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "confluence=ge3 & regime=RECOVERY",
   "n": 7,
   "mean_r": 0.0075,
   "shrunk_r": -0.1195,
   "ci": [
    -0.812,
    0.849
   ],
   "paired_ci": [
    -2.236,
    1.681
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6094,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "rsi2_band=normal & sector_state=leading",
   "n": 20,
   "mean_r": 0.0227,
   "shrunk_r": -0.1002,
   "ci": [
    -0.316,
    0.359
   ],
   "paired_ci": [
    -0.323,
    0.257
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.5882,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "chop_er15=MIXED & confluence=ge3",
   "n": 19,
   "mean_r": 0.0336,
   "shrunk_r": -0.0671,
   "ci": [
    -0.367,
    0.352
   ],
   "paired_ci": [
    -0.707,
    0.258
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8191,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=10to50cr",
   "n": 16,
   "mean_r": 0.0186,
   "shrunk_r": -0.0837,
   "ci": [
    -0.366,
    0.38
   ],
   "paired_ci": [
    -0.994,
    0.045
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9633,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "confluence=le1 & regime=NORMAL",
   "n": 18,
   "mean_r": -0.0879,
   "shrunk_r": -0.1002,
   "ci": [
    -0.431,
    0.201
   ],
   "paired_ci": [
    -1.423,
    -0.089
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9868,
   "q_approx": 1.0
  },
  {
   "family": "F1_SWEEP_RECLAIM",
   "cond": "footprint_cls=QUIET & regime=STRIKE",
   "n": 17,
   "mean_r": 0.272,
   "shrunk_r": -0.1708,
   "ci": [
    -0.808,
    0.828
   ],
   "paired_ci": [
    0.028,
    1.122
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.2573,
   "q_approx": 1.0
  },
  {
   "family": "F6_SECTOR_DIVERGENCE_LEADER",
   "cond": "regime=STRIKE & rsi2_band=washout_lt10",
   "n": 13,
   "mean_r": -0.1976,
   "shrunk_r": -0.0539,
   "ci": [
    -0.754,
    0.496
   ],
   "paired_ci": [
    -0.429,
    1.081
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.7323,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=QUIET & liquidity=10to50cr",
   "n": 21,
   "mean_r": -0.56,
   "shrunk_r": -0.2474,
   "ci": [
    -1.095,
    0.069
   ],
   "paired_ci": [
    -0.681,
    0.846
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9704,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=TRENDING & rsi2_band=normal",
   "n": 14,
   "mean_r": -0.2754,
   "shrunk_r": -0.1844,
   "ci": [
    -0.71,
    0.176
   ],
   "paired_ci": [
    -1.86,
    -0.238
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9944,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "rsi2_band=normal & sector_state=lagging",
   "n": 17,
   "mean_r": -0.148,
   "shrunk_r": -0.1002,
   "ci": [
    -0.547,
    0.236
   ],
   "paired_ci": [
    -1.337,
    0.117
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.95,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "confluence=ge3 & regime=FLUSH",
   "n": 19,
   "mean_r": -0.0929,
   "shrunk_r": -0.0928,
   "ci": [
    -0.412,
    0.213
   ],
   "paired_ci": [
    -0.62,
    0.013
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9699,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP & regime=NORMAL",
   "n": 15,
   "mean_r": 0.0087,
   "shrunk_r": 0.069,
   "ci": [
    -0.311,
    0.298
   ],
   "paired_ci": [
    -0.574,
    0.21
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8186,
   "q_approx": 1.0
  },
  {
   "family": "F4_ORDER_BLOCK_RETEST",
   "cond": "footprint_cls=CHURN_DIST & regime=FLUSH",
   "n": 14,
   "mean_r": 0.3776,
   "shrunk_r": -0.315,
   "ci": [
    -0.796,
    2.208
   ],
   "paired_ci": [
    -0.661,
    3.12
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3111,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=QUIET & regime=RECOVERY",
   "n": 22,
   "mean_r": -0.1094,
   "shrunk_r": -0.2208,
   "ci": [
    -0.706,
    0.611
   ],
   "paired_ci": [
    -0.079,
    1.492
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6277,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "confluence=le1 & sector_state=lagging",
   "n": 16,
   "mean_r": -0.1611,
   "shrunk_r": -0.113,
   "ci": [
    -0.596,
    0.228
   ],
   "paired_ci": [
    -1.479,
    0.143
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9468,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=NORMAL",
   "n": 9,
   "mean_r": 0.0313,
   "shrunk_r": -0.1002,
   "ci": [
    -0.416,
    0.444
   ],
   "paired_ci": [
    -0.66,
    0.42
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6684,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP & sector_state=lagging",
   "n": 10,
   "mean_r": 0.2447,
   "shrunk_r": 0.1164,
   "ci": [
    -0.135,
    0.593
   ],
   "paired_ci": [
    -0.404,
    0.611
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.3447,
   "q_approx": 1.0
  },
  {
   "family": "F5_SOS_BAR",
   "cond": "chop_er15=MIXED & rsi2_band=washout_lt10",
   "n": 21,
   "mean_r": 0.0224,
   "shrunk_r": -0.0893,
   "ci": [
    -0.385,
    0.528
   ],
   "paired_ci": [
    0.126,
    0.911
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.4617,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=QUIET & regime=NORMAL",
   "n": 18,
   "mean_r": -0.6374,
   "shrunk_r": -0.3373,
   "ci": [
    -1.137,
    0.075
   ],
   "paired_ci": [
    -1.494,
    0.545
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9804,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=QUIET & liquidity=ge50cr",
   "n": 19,
   "mean_r": -0.1116,
   "shrunk_r": -0.2474,
   "ci": [
    -0.781,
    0.684
   ],
   "paired_ci": [
    -1.039,
    1.296
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.6174,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP & footprint_cls=ACCUM_ABSORB",
   "n": 12,
   "mean_r": 0.0979,
   "shrunk_r": 0.069,
   "ci": [
    -0.298,
    0.47
   ],
   "paired_ci": [
    -0.477,
    0.69
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.3603,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "footprint_cls=QUIET & sector_state=lagging",
   "n": 19,
   "mean_r": -0.3828,
   "shrunk_r": -0.2474,
   "ci": [
    -1.0,
    0.412
   ],
   "paired_ci": [
    -0.935,
    1.226
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8561,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "footprint_cls=ACCUM_ABSORB & regime=RECOVERY",
   "n": 14,
   "mean_r": -0.2013,
   "shrunk_r": -0.1002,
   "ci": [
    -0.65,
    0.304
   ],
   "paired_ci": [
    -1.227,
    0.077
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9581,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "confluence=le1 & sector_state=leading",
   "n": 18,
   "mean_r": 0.153,
   "shrunk_r": -0.0249,
   "ci": [
    -0.155,
    0.447
   ],
   "paired_ci": [
    -0.358,
    0.296
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.5737,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "footprint_cls=ACCUM_ABSORB & liquidity=ge50cr",
   "n": 9,
   "mean_r": -0.3718,
   "shrunk_r": -0.1157,
   "ci": [
    -0.915,
    0.258
   ],
   "paired_ci": [
    -1.084,
    0.561
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.893,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=CHOP & liquidity=10to50cr",
   "n": 13,
   "mean_r": 0.2337,
   "shrunk_r": 0.069,
   "ci": [
    -0.006,
    0.504
   ],
   "paired_ci": [
    -0.538,
    0.403
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": true,
   "p_approx": 0.6107,
   "q_approx": 1.0
  },
  {
   "family": "F2_FVG_RETRACE",
   "cond": "chop_er15=CHOP & footprint_cls=QUIET",
   "n": 15,
   "mean_r": -0.4042,
   "shrunk_r": -0.2597,
   "ci": [
    -1.05,
    0.546
   ],
   "paired_ci": [
    -2.024,
    0.864
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8396,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "rsi2_band=normal & sector_state=neutral",
   "n": 7,
   "mean_r": 0.0359,
   "shrunk_r": -0.1002,
   "ci": [
    -0.595,
    0.597
   ],
   "paired_ci": [
    -1.389,
    0.292
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.8996,
   "q_approx": 1.0
  },
  {
   "family": "F3_UNICORN",
   "cond": "chop_er15=TRENDING & confluence=le1",
   "n": 12,
   "mean_r": -0.2377,
   "shrunk_r": -0.1844,
   "ci": [
    -0.728,
    0.225
   ],
   "paired_ci": [
    -2.142,
    -0.316
   ],
   "q_grid": 1.0,
   "status": "UNPROVEN",
   "stable_halves": false,
   "p_approx": 0.9958,
   "q_approx": 1.0
  }
 ],
 "cell_count": 833,
 "bh_bar_rank1": 0.0001,
 "status_counts": {
  "PROVEN": 0,
  "PROMISING": 16,
  "UNPROVEN": 817
 },
 "min_p_approx": 0.0061,
 "min_q_approx": 1.0,
 "q_grid_all_one": true,
 "prior_pa_dials": {
  "source": "design/PA_DIALS_STUDY_2026-11.md lines 79,84,82 (named versions, phase C, universe A)",
  "fvg_midpoint": {
   "n": 3446,
   "mean_r": -0.379
  },
  "smc_sweep": {
   "n": 2260,
   "mean_r": -0.486
  },
  "smc_zone": {
   "n": 2053,
   "mean_r": -0.321
  }
 },
 "exploratory_note": "Exploratory exits are per-cell only; no family-pooled exploratory means exist in the data.",
 "exploratory": {
  "time3": [
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=TRENDING",
    "n": 1558,
    "mean_r": -0.1463,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=CHOP",
    "n": 1290,
    "mean_r": -0.0002,
    "status": "UNPROVEN"
   },
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=CHOP",
    "n": 1888,
    "mean_r": -0.0286,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=TRENDING",
    "n": 925,
    "mean_r": -0.2255,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=TRENDING",
    "n": 828,
    "mean_r": -0.2705,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=CHOP",
    "n": 1198,
    "mean_r": -0.4001,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=MIXED",
    "n": 1045,
    "mean_r": -0.0377,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=TRENDING",
    "n": 1043,
    "mean_r": -0.3561,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=CHOP",
    "n": 374,
    "mean_r": -0.511,
    "status": "UNPROVEN"
   },
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=MIXED",
    "n": 941,
    "mean_r": -0.1041,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=TRENDING",
    "n": 372,
    "mean_r": -0.4317,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=MIXED",
    "n": 720,
    "mean_r": -0.2388,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=CHOP",
    "n": 409,
    "mean_r": -0.2205,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=MIXED",
    "n": 224,
    "mean_r": -0.2679,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=MIXED",
    "n": 357,
    "mean_r": -0.1534,
    "status": "UNPROVEN"
   },
   {
    "family": "F3_UNICORN",
    "cond": "chop_er15=CHOP",
    "n": 26,
    "mean_r": -0.0805,
    "status": "UNPROVEN"
   },
   {
    "family": "F3_UNICORN",
    "cond": "chop_er15=TRENDING",
    "n": 14,
    "mean_r": -0.1933,
    "status": "UNPROVEN"
   }
  ],
  "half_1r_trail": [
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=TRENDING",
    "n": 1557,
    "mean_r": -0.2012,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=CHOP",
    "n": 1263,
    "mean_r": 0.0035,
    "status": "UNPROVEN"
   },
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=CHOP",
    "n": 1831,
    "mean_r": -0.018,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=TRENDING",
    "n": 925,
    "mean_r": -0.2763,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=TRENDING",
    "n": 827,
    "mean_r": -0.2494,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=CHOP",
    "n": 1201,
    "mean_r": -0.0908,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=MIXED",
    "n": 1018,
    "mean_r": -0.0324,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=TRENDING",
    "n": 1043,
    "mean_r": -0.1378,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=CHOP",
    "n": 376,
    "mean_r": -0.3727,
    "status": "UNPROVEN"
   },
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=MIXED",
    "n": 925,
    "mean_r": -0.1371,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=TRENDING",
    "n": 372,
    "mean_r": -0.2075,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=MIXED",
    "n": 722,
    "mean_r": -0.1277,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=CHOP",
    "n": 407,
    "mean_r": -0.1653,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=MIXED",
    "n": 224,
    "mean_r": -0.3511,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=MIXED",
    "n": 357,
    "mean_r": -0.1655,
    "status": "UNPROVEN"
   },
   {
    "family": "F3_UNICORN",
    "cond": "chop_er15=CHOP",
    "n": 25,
    "mean_r": -0.0089,
    "status": "UNPROVEN"
   },
   {
    "family": "F3_UNICORN",
    "cond": "chop_er15=TRENDING",
    "n": 14,
    "mean_r": -0.1317,
    "status": "UNPROVEN"
   }
  ],
  "hold5": [
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=TRENDING",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=CHOP",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=CHOP",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=TRENDING",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=TRENDING",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=CHOP",
    "n": 1196,
    "mean_r": -0.4308,
    "status": "UNPROVEN"
   },
   {
    "family": "F6_SECTOR_DIVERGENCE_LEADER",
    "cond": "chop_er15=MIXED",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=TRENDING",
    "n": 1043,
    "mean_r": -0.3637,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=CHOP",
    "n": 374,
    "mean_r": -0.5473,
    "status": "UNPROVEN"
   },
   {
    "family": "F5_SOS_BAR",
    "cond": "chop_er15=MIXED",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=TRENDING",
    "n": 372,
    "mean_r": -0.4077,
    "status": "UNPROVEN"
   },
   {
    "family": "F2_FVG_RETRACE",
    "cond": "chop_er15=MIXED",
    "n": 719,
    "mean_r": -0.202,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=CHOP",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F4_ORDER_BLOCK_RETEST",
    "cond": "chop_er15=MIXED",
    "n": 224,
    "mean_r": -0.2894,
    "status": "UNPROVEN"
   },
   {
    "family": "F1_SWEEP_RECLAIM",
    "cond": "chop_er15=MIXED",
    "n": 0,
    "mean_r": null,
    "status": "UNPROVEN"
   },
   {
    "family": "F3_UNICORN",
    "cond": "chop_er15=CHOP",
    "n": 26,
    "mean_r": -0.0078,
    "status": "UNPROVEN"
   },
   {
    "family": "F3_UNICORN",
    "cond": "chop_er15=TRENDING",
    "n": 14,
    "mean_r": -0.2979,
    "status": "UNPROVEN"
   }
  ]
 },
 "gate_findings": [
  "No cell passed FDR: grid q = 1.0 for all cells; approx. min p shown with BH bar 0.10/cells.",
  "Harness defect: cvar_floor_r unset, so no cell could pass development and per-cell holdout was never opened; verdict unchanged because FDR already fails every cell.",
  "Holdout peek: family-pooled holdout means were computed and seen by the orchestrator; per-cell holdout outcomes were never computed.",
  "Random same-day twins also lose money in this window; read the paired delta, not the raw mean.",
  "Pooled negative or no-FDR = UNPROVEN, not rejected; PROMISING cells are forward-paper candidates only.",
  "Power: a cell of 100-300 trades could only detect an edge of about 0.5R; small edges are not ruled out.",
  "Not tested: long-hold/trailing exits, intraday (15-min) versions, threshold sweeps, VIX, FII/DII, owner's router and footprint sensors (wave 2)."
 ]
};
