# Reconstructing a 640 MHz continuous-time ΣΔ ADC

Can an independent implementation recover the behavior of the half-cycle feedback loop in [Mitteregger et al., IEEE JSSC 41(12), 2641–2649 (2006)](https://doi.org/10.1109/JSSC.2006.884332)? Which measured results can the published information actually predict?

**Status** — Research brief prepared. Behavioral reproduction and independent review are pending.

## Run the study

Open the [reproduction prompt](prompts/reproduce.md) in a coding environment with repository access. Run it with GPT-6.3 Astra at xHigh and sub-agents enabled. If you have a lawful copy of the journal article, provide it as a private attachment outside the public repository.

The first experiment compares two independent simulations of the same loop. A second experiment changes the delay compensation while holding the other model choices fixed. The goal is to explain what the design achieves and where the evidence runs out.

## A check before simulation

The [published abstract](https://www.researchgate.net/publication/2983311_A_20-mW_640-MHz_CMOS_Continuous-Time_SigmaDelta_ADC_With_20-MHz_Signal_Bandwidth_80-dB_Dynamic_Range_and_12-bit_ENOB) gives 76 dB SNR and −78 dB THD. Assuming the same tone and bandwidth, with disjoint noise and harmonic power, the combined ratio is

```text
SNDR = −10 log10(10^(−76/10) + 10^(−78/10)) = 73.876 dB
```

This agrees with the rounded 74 dB result. It checks the arithmetic only. Predicting the measured noise and distortion from circuit parameters is a separate question.
