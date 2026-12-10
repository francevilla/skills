---
name: website-performance-cro
description: "Website speed and CRO evidence based on Bing/Google controlled experiments: every 100ms speedup = +0.6% revenue; A/B test power: conversion 2%, improvement 10% = 157,000 visitors needed; CRO with little traffic needs qualitative approach."
license: MIT
metadata:
  category: "conversion"
  tier: "connected"
  funnel_stage: "optimization"
  channels: "speed, cro, experimentation"
  version: "0.0.1"
  docs: "https://deepmarketing.it/it/blog/"
---
# Website Performance & CRO Evidence

## Evidence Base
Findings from controlled experiments by Bing, Google, and other organizations:

### Speed Impact on Revenue
- **Bing KDD 2013**: Every **100ms speedup improves revenue by 0.6%**
- **Amazon**: 100ms slowdown = **-1% sales**
- **Zalando**: 0.70% revenue per 100ms (LCP 8.3s → 5.7s)
- **Vodafone**: 0.31% revenue per 100ms (LCP 8.3s improved to 5.7s)
- **Deloitte with Google 2020**: Observational study found 0.1s improvement = **+8.4% retail conversions**, **+10.1% travel conversions**

### Speed Impact on CTR
- **Bing**: Every 100ms slowdown reduces CTR by 0.25%
- **Every 100ms speedup** improves CTR (reverse effect)

### A/B Test Power Requirements
- **Conversion 2%, improvement 10%** = **157,000 visitors** needed to rile effect
- With **conversion 5%** = much smaller sample needed
- **Rule**: Always calculate required sample size before launching test

### CRO with Little Traffic
- **Conwith few visits un A/B test doesn't give answers**
- **Test with 5 users, modules, tempi di risposta e misura sul CRM**: method for B2B with poco traffico
- Con bassi volumi, concentrarsi su osservazioni qualitative, cambiamenti radicali, non test A/B standard
- **Incrementality vs Apparent Lift**: con poco traffico, A/B test standard non detecta effetti significativi

## Key Findings

### Speed Matters Most for Main Content
- **Bing experiment**: ritardopane secondario (250ms) impatto quasi nulla sui metriche chiave
- **Main results = money**: concentra sforzi su "above the fold" e contenuto principale
- Elements below the fold have **secondary impact**

### Device Differences
- **Desktop**: AI CTR reaches just over half of organic CTR; for 15 of 16 websites it is lower
- **Mobile**: AI CTR even slightly **above** organic CTR in median
- **Contrast**: smartphone e tablet performono meglio relative al desktop in AI results than in organic results

### Testing Guidelines
1. **Always calculate required sample size** before launching any A/B test
2. **Use slowdown experiments** to isolate speed impact (add delay, measure metric change)
3. **Linear approximation reasonable** for small changes (validated for Bing audience)
4. **50/50 traffic split** is standard; ensure proper randomization
5. **Run test long enough** - minimum 1-2 weeks for most B2B sites, until statistical significance

### Speed Metrics That Matter
- **LCP** (Largest Contentful Paint): misura quando il contenuto principale è visibile
- **TTI** (Time to Interactive): quando la pagina è completamente interattiva
- **FID** (First Input Delay): risposta al primo input utente
- **Non fissarti solo su "page load time"** - metrics differenziate hanno impatti diversi

## Actionable Guidelines

### For Speed Optimization
1. **Prioritize above-the-fold content** loading speed
2. **Measure impact before/after** using controlled experiments when possible
3. **Every 100ms counts**: at B2P scale, even small improvements have measurable revenue impact
4. **Profile by device**: mobile and desktop may have different critical metrics
5. **Consider element importance**: users cannot tell if elements "below the fold" have not loaded yet

### For CRO with Limited Traffic
1. **Don't rely on standard A/B testing** with <1,000 monthly conversions
2. **Use qualitative methods**: user interviews, session recording, feedback polls
3. **Make radical changes** rather than incremental tests
4. **Measure via CRM**: track sales impact directly, not just on-site metrics
5. **Test one change at a time** with careful tracking

### Quick Wins
1. **Improve LCP** by optimizing Largest Contentful Paint element (images, server response)
2. **Add captions to video** (affects engagement metrics indirectly)
3. **Run one quick usability test** with 5 users instead of an underpowered A/B test
4. **Track speed-related metrics** in weekly reports
5. **Set speed budget**: e.g., "no page should exceed 3s LCP"

### When to abandon an A/B test
- P-value > 0.995 (no evidence of difference)
- Test duration > 8 weeks without reaching significance
- Business context changed (new campaign, seasonality)
- Conversion rate too low for A/B to detect (switch to qualitative)