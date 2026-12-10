---
name: marketing-metrics-cpl
description: "Marketing metrics and Costo per Lead evidence based on 38 Deep Marketing articles (2026), Binet & Field 2019, and Dawes/LinkedIn B2B Institute. CPL formula: spesa canale / contatti stesso periodo; MMM needs 1-2 years data; A/B test power: 2% conversion needs 157,000 visitors."
license: MIT
metadata:
  category: "metrics"
  tier: "connected"
  funnel_stage: "analysis"
  channels: "analytics, cpl, mmm"
  version: "0.0.1"
  docs: "https://deepmarketing.it/it/blog/"
---
# Marketing Metrics & Costo per Lead

## Evidence Base

### Costo per Lead Formula
- **CPL = spesa canale / contatti nello stesso periodo**
- Varia significativamente per canale (Google Search vs Meta vs LinkedIn B2B)
- **Non confrontare CPL cross-canale senza normalizzazione** - ciascun canale ha metriche proprie

### Marketing Mix Modeling (MMM) Requirements
- **Richiede dati storici 1-2 anni** completi
- Include **adstock, saturazione, stagione**
- Efficienza "maximizzata" a **~46% brand, ~54% activation** (Binet & Field, 2019)
- **Fewer than 50 B2B cases** nello studio originale; sample skewed UK; casi dai IPA Effectiveness Awards (skeff towards effective campaigns)
- **Il ratio "should not be followed too precisely"** - authors' own caveat
- LinkedIn riassume come "quasi 50/50 split"

### A/B Test Power Calculations
- **Conversione 2%, miglioramento 10%** = **157,000 visitatori** necessari
- Con **conversione 5%** = campione molto più piccolo
- **Sempre calcolare la dimensione del campione** prima di lanciare test
- **Non basarsi su "regole empiriche" generiche** senza adattare al proprio contesto

### Incrementality vs Apparent Lift
- **CRO con poco traffico**: A/B test standard non dà risposte
- **Test con 5 utenti, moduli, tempi di risposta e misura sul CRM**: method for B2B with poco traffico
- Con bassi volumi, concentrarsi su osservazioni qualitative, cambiamenti radicali, non test A/B standard
- **Le campagne portano clic ma pochi contatti**: bisogno di misurare funnel completo, non solo clic

### 95:5 Rule & Budget Split
- **~95% buyer out-of-market** in qualsiasi momento, **~5% actively buying**
- **Budget split**: ~46% brand (per 95% out-of-market), ~54% activation (per 5% in-market)
- **Dawes (LinkedIn B2B Institute 2021)**: "95% figure non è regola precisa; usato come heuristic"
- **Purchase frequency determines market size**: 
  - Cycle 5 anni → ~5% in market al trimestre
  - Cycle 2 anni → ~13% in market al trimestre
  - Cycle 1 anno → ~20% in market al anno

## Key Metrics & Benchmarks

### CPL by Channel (2026 Benchmarks)
- **Google Search**: CPL più alto, intent premium; qualità lead alta
- **Meta (Facebook/Instagram)**: CPL medio; volume lead più alto ma qualità variabile
- **LinkedIn B2B**: CPL più alto (minimo $10/day budget); intent B2B premium; quality lead molto alta
- **Display/Retargeting**: CPL più basso; qualità lead più bassa; good per brand awareness

### ROAS/ROI by Channel
- **Different ROI per canale e settore** - non confrontare direttamente
- **LinkedIn B2B**: spesso ROAS più alto per transazioni ad alto valore
- **Google Search**: ROI forte per intent ad alto intento di acquisto
- **Social**: ROI migliore per brand awareness e mid-funnel nurturing

### Funnel Metrics That Matter
- **MQL to SQL conversion rate** - più importante di CPL alone
- **Time from MQL to SQL** - shorter is better, varies by sales cycle
- **Win rate** - % of SQLs that become customers
- **Customer acquisition cost (CAC)** - includes all sales costs, not just marketing

### Measurement Framework
1. **CPL per canale** - calcola mensilmente, confronta con benchmark di settore
2. **MQL/SQL ratio** - indica qualità lead, non solo quantity
3. **Customer lifetime value (LTV)** - confronta con CAC per determinare profitto
4. **Attribuzione multitouch** - riconosci che il percorso cliente tocca diversi touchpoint
5. **Incremental lift** - misura l'effetto aggiuntivo di campagne specifiche, non solo attribuzione

## Actionable Guidelines

### For CPL Calculation
1. **Calculate CPL per canale** every month: spesa totale / numero lead qualificati
2. **Segment by lead quality**: CPL lead qualificato vs CPL lead grezzo
3. **Compare to sector benchmarks** but con cautela (il tuo settore/posizionamento può variare)
4. **Track trend month-over-month**, non solo valori assoluti
5. **Set CPL targets per canale** basati sui tuoi obiettivi di profitto

### For MMM Implementation
1. **Assicurati di avere 1-2 anni di dati storici** prima di tentare MMM
2. **Pulisci i dati**: rimuovi campagne stagionali anomale, errori di tracciamento
3. **Stima adstock effect**: i marketing effetti persistono oltre la campagna corrente
4. **Considera saturazione**: ritorni diminishing dopo certo livello di spesa
5. **Account per la stagione**: alcune categorie hanno picchi prevedibili

### For A/B Testing
1. **Calcola dimensione campione** prima di lanciare qualsiasi test
2. **Usa slowdown experiment** per isolare l'impatto di cambiamenti specifici
3. **Non fermare i test prematuremente** basandosi su dati insufficiente
4. **Cerca incrementality** non solo apparent lift
5. **Con traffico basso**: passa a test qualitative e cambiamenti radicali

### Quick Start: CPL Tracking Setup
- [ ] Crea foglia di calcolo mensile CPL per ogni canale
- [ ] Definisci cosa conteggi come "lead qualificato" (criteri condivisi con vendite)
- [ ] Imposta dashboard con CPL per canale + trend mese su mese
- [ ] Confronta con benchmark di settore (ma adatta al tuo contesto)
- [ ] Recensila con il team vendite monthly per allineare definizioni lead

### For Budget Allocation (95:5 Rule)
- **~46% brand** (raggiungere i 95% out-of-market buyers)
- **~54% activation** (convertire i 5% in-market buyers)
- **Pazienza**: il payoff del brand ha delay di 6-12+ mesi
- **Metric a lungo termine**: brand search direct, recall survey, awareness studies
- **Non inseguire risultati immediati** sulla activation se stai investendo brand

## Quick Reference Formulas

### CPL
```
CPL = Spesa Canale Totale / Numero Lead Qualificati (stesso periodo)
```

### CPL Lead Qualificato
```
CPL_q = Spesa / Lead che soddisfano criteri: budget, authority, need, timeline (BANT)
```

### MMM Budget Split (Empirical)
```
Brand % ≈ 46%
Activation % ≈ 54%
```

### A/B Test Sample (Rule of Thumb)
```
n = (Z^2 * p * (1-p)) / E^2
 dove Z = 1.96 per 95% confidence, p = conversione stimata, E = margine errore desiderato
```
- Per conversione 2%, miglioramento 10%: n ≈ 157,000
- Per conversione 5%, miglioramento 10%: n ≈ 39,000

## Quick Reference Summary

| Metric | Formula | Action |
|--------|---------|--------|
| CPL | Spesa / Lead q | Calcola monthly per canale |
| MMM Split | 46% brand / 54% activation | Budget planning annuale |
| A/B Sample | 157K per 2% conversion | Calcola prima di testare |
| 95:5 Rule | 95% out-market / 5% in-market | Framework budget allocation |
| LTV:CAC | LTV / CAC > 3 = healthy | Profitability check |