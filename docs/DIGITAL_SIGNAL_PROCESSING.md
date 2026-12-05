# Digital signal processing

A waveform shows amplitude against time. The DFT gives the complex amplitude of discrete frequency bins for a sample window. The FFT computes the same transform efficiently. Spectral leakage occurs when finite sample windows cut through oscillations. A Hann window reduces sidelobes while broadening main peaks. More samples give finer frequency spacing, with reduced sensitivity to rapid temporal changes.

Speech is non-stationary. The STFT repeats a short window every hop, then arranges spectra across time. Squared magnitudes produce a power spectrogram. Applying a Mel filter bank pools frequency bins on a perceptual scale. A logarithm compresses dynamic range. An MFCC uses a cosine transform over log-Mel energies. Whisper uses log-Mel energies directly.

RMS measures signal energy, zero-crossing rate counts sign changes, spectral centroid measures the frequency-weighted center, and spectral bandwidth measures spread around the centroid. Pitch is a perceptual quantity related to the fundamental repetition rate. The loudest spectral peak may be a harmonic.

Run `python -m experiments.dsp`. The experiment recovered 440 Hz and 1,200 Hz peaks, observed a 2,500 Hz alias from 5,500 Hz sampled at 8 kHz, found the energy-active chirp from 0.2 s to 1.6 s, and produced a 40 by 201 log-Mel grid. VoiceMind also supports resampling, mono conversion, peak normalization, silence trim, high-pass filtering, and spectral denoising on preserved copies. View the resulting plots in `data/experiments/dsp.png`.
