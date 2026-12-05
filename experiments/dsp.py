"""Generate reproducible plots for sampling, spectra, log-Mel, and energy VAD."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import stft

from backend.audio import energy_vad, write_wav


def mel_filterbank(frequencies, bands=40):
    mel = 2595 * np.log10(1 + frequencies / 700)
    edges = np.linspace(mel[0], mel[-1], bands + 2)
    rising = (mel - edges[:-2, None]) / (edges[1:-1, None] - edges[:-2, None])
    falling = (edges[2:, None] - mel) / (edges[2:, None] - edges[1:-1, None])
    return np.maximum(0, np.minimum(rising, falling))


def main():
    rate = 16000
    t = np.arange(rate * 2) / rate
    phrase = (t >= .2) & (t < 1.6)
    signal = .45 * np.sin(2 * np.pi * (440 * t + 160 * t**2)) * phrase
    signal += .22 * np.sin(2 * np.pi * 1200 * t) * phrase
    probe = np.sin(2 * np.pi * 440 * t[:rate]) + .6 * np.sin(2 * np.pi * 1200 * t[:rate])
    frequencies = np.fft.rfftfreq(len(probe), 1 / rate)
    spectrum = np.abs(np.fft.rfft(probe))
    fft_peaks = sorted(frequencies[np.argsort(spectrum)[-2:]].astype(int).tolist())
    undersampled_t = np.arange(8000) / 8000
    alias = np.sin(2 * np.pi * 5500 * undersampled_t)
    alias_peak = np.fft.rfftfreq(len(alias), 1 / 8000)[np.argmax(np.abs(np.fft.rfft(alias)))]
    f, frames, coefficients = stft(signal, fs=rate, nperseg=400, noverlap=240, window="hann")
    power = np.abs(coefficients)**2
    mel = mel_filterbank(f) @ power
    spans = energy_vad(signal, rate)
    output = Path("data/experiments")
    output.mkdir(parents=True, exist_ok=True)
    write_wav(output / "chirp.wav", signal)
    fig, axes = plt.subplots(2, 2, figsize=(11, 6), layout="constrained")
    axes[0, 0].plot(t, signal, lw=.6)
    for span in spans:
        axes[0, 0].axvspan(span["start"], span["end"], alpha=.15, color="orange")
    axes[0, 0].set(title="Waveform and energy VAD", xlabel="Time (s)", ylabel="Amplitude")
    axes[0, 1].plot(frequencies, spectrum)
    axes[0, 1].set(title="Two-tone FFT", xlabel="Frequency (Hz)", xlim=(0, 2000))
    axes[1, 0].pcolormesh(frames, f, 10 * np.log10(power + 1e-9))
    axes[1, 0].set(title="Power spectrogram (dB)", xlabel="Time (s)", ylabel="Frequency (Hz)", ylim=(0, 2200))
    axes[1, 1].pcolormesh(frames, np.arange(len(mel)), 10 * np.log10(mel + 1e-9))
    axes[1, 1].set(title="Log-Mel spectrogram", xlabel="Time (s)", ylabel="Mel band")
    fig.savefig(output / "dsp.png", dpi=130)
    print(f"FFT peaks: {fft_peaks} Hz. 5,500 Hz sampled at 8 kHz aliases to {alias_peak:.0f} Hz.")
    print(f"Energy VAD regions: {spans}. Log-Mel feature shape: {mel.shape}.")


if __name__ == "__main__":
    main()
