---
template: doc
theme: blueprint
lang: en
title: 04 Dashboard sensors and never going broke
subtitle: Spec sections 4 and 11. Four sensors, three sizing profiles, one model tier-list
---
Sensors tell you the road conditions. Sizing rules keep you alive on a bad road. This page covers both.

## Four dashboard sensors

Think of the sensors on a car dashboard. Each one watches one thing. None of them drives the car.

| Sensor | What it watches | Status |
| :-- | :-- | :-- |
| Kalman (trend line) | The true direction of a share, with less lag | warn PARTLY BUILT |
| Hurst (trend memory) | Do trends stick, or do prices snap back? | warn PARTLY BUILT |
| PCA herd check | Are all stocks moving as one herd? | no PLANNED |
| GARCH coiling spring | Are daily swings calming before a jump? | no PLANNED |

## Kalman: the smart trend line

**What it is:** a trend line that updates by how surprised it is. A normal day nudges it. A shock moves it fast.

**What it protects:** you from whipsaws around a flat average, and from buying an extended candle.

**Analogy:** a satnav that re-plans quickly when you miss a turn.

**Known trap, the gap trap:** an earnings gap or a company filing can jump the price overnight. An ordinary Kalman line then lags the true price for days. That causes early exits. The spec resets the line when the gap is unusually large for that share.

On screen: a position ruler shows the trail level in part. The holdings card will show the reset count.

## Hurst: do trends stick?

**What it is:** a score for whether recent moves tend to continue (trend) or reverse (chop).

**What it protects:** you from using breakout rules in a market that snaps back.

**Analogy:** a river. A strong current keeps carrying a boat. A tidal pool sloshes back.

**Known trap, the linear-drift paradox:** a smooth, steady uptrend can look like a snap-back market to this measure. So the spec never uses Hurst as a stand-alone veto. It reads Hurst next to the market router and the share's own average-line behaviour.

On screen: planned as one word on a three-word scale on the market screen. Today it appears as a single word beside the router, in part.

## PCA herd check

**What it is:** it measures how much of all stocks' movement comes from one shared force. PCA means principal component analysis, a way to find the biggest common move.

**What it protects:** you from a panic where every stock falls together. In a herd, good stock-picking stops helping.

**Analogy:** a flock of birds. If every bird turns at once, you cannot pick the best one.

**Known trap:** the spec names none for this sensor. The audit notes that the data feed does not reach the screen yet, so the screen shows a placeholder.

## GARCH: the coiling spring

**What it is:** it estimates how big a share's swings are right now, and whether they are shrinking. GARCH is a volatility model.

**What it protects:** it spots a calm squeeze before a jump. It also tells you how much extra room to give a stop on a wild day.

**Analogy:** a spring you press down. Quiet swings often come before a sudden release.

**Known trap (from the audit):** looking ahead. If the model uses tomorrow's data to explain today, the result looks great and fails live. The audit says the author must fix that look-ahead first.

## Never going broke while pressing winners

The spec says a plain Sharpe ratio is a trap for a small account. A good method loses small on most trades and wins big on a few. That pattern looks "bumpy" to a Sharpe score.

The real danger is ruin. One account lives one path. Losses cost more than equal gains give back: lose half, then gain half, and you are still down a quarter. So size matters more than score.

**Analogy:** you can bet big on a good coin, but not so big that two bad flips end your night.

```callout ok Size follows the streak
A losing streak shrinks your size automatically (the "Cold" state). Profits grow it (the "Hot" state). A hard cap stops any one share from taking too much of the account.
```

## The three sizing profiles and the 25% cap

SatMaps runs three profiles side by side. The first is your main one.

| Profile | Risk per trade | Total open risk | Positions |
| :-- | :-- | :-- | :-- |
| `ULTRA_HIGH` (your main profile) | 2% of the account | 12% | up to 8 |
| `STANDARD_1PCT` (comparison) | 1% of the account | 6% | up to 6 |
| `SHADOW_0_5PCT` (comparison) | 0.5% of the account | 5% | up to 10 |

Two caps apply on top. No single position may exceed 25% of the account in value. And your order may not exceed 5% of that share's daily volume. The smaller of the three answers wins: the risk-based size, the 25% cap, and the volume cap.

| Item | Status |
| :-- | :-- |
| `ULTRA_HIGH` as the main profile | warn PARTLY BUILT |
| The two comparison profiles | warn PARTLY BUILT |
| 25% cap in the sizing math | warn PARTLY BUILT |
| One sizing line on each stock card with a heat bar | no PLANNED |
| Safety stop at the broker (GTT, a standing stop order) | no PLANNED |

## Model tier-list: keep, lab, or reject

The author graded common maths models for use here. This table says what each verdict means in plain words.

| Model | Plain meaning | Verdict | Status |
| :-- | :-- | :-- | :-- |
| Linear regression | Did a result beat simply riding the market? | Keep | warn PARTLY BUILT |
| Observable Markov chains | How long do market moods usually last? | Keep | no PLANNED |
| Local language model | Reads exchange filings only. Never predicts prices | Keep, narrow use | warn PARTLY BUILT |
| PCA | Herd check | Keep | no PLANNED |
| GARCH | Calm-before-jump check | Keep | no PLANNED |
| Kalman and stationarity checks | Smarter trend line | Keep (lower priority) | warn PARTLY BUILT |
| Tree models (LightGBM, XGBoost) | Pattern finders | Lab: wait for enough live trades | no PLANNED |
| Bachelier, Black-Scholes, Heston | Options pricing | Reject: wrong tool for stocks with price limits | no DROPPED |
| Hidden Markov models | Hidden mood guesser | Reject: rewrites history and lags | no DROPPED |
| VAEs and GANs | Generative neural nets | Reject: overfits small samples | no DROPPED |

The audit confirms the three rejections and the reasons.
