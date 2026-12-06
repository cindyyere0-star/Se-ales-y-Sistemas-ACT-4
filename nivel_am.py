"""Transmisión AM del nivel simulado de un depósito de agua."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FS, FC, DURATION = 16000, 1200, 2
MU, GAIN, SNR, BETA = 0.65, 0.35, 14, 0.22
OUT = Path(__file__).resolve().parent / "resultados"
COLORS = ("#006b76", "#9e4500", "#534c9b", "#a32648")
plt.rcParams.update({"font.size": 12, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": 0.25, "axes.axisbelow": True})


def rms(x):
    return np.sqrt(np.mean(x**2))


def spectrum(x):
    # Espectro unilateral de amplitud, con DC y Nyquist sin duplicar.
    a = np.abs(np.fft.rfft(x)) / x.size
    a[1:-1] *= 2
    return np.fft.rfftfreq(x.size, 1 / FS), a


def save(fig, name):
    fig.savefig(OUT / (name + ".png"), dpi=170)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    t = np.arange(FS * DURATION) / FS

    # Sensor sintético: oscilación de 5 Hz con ondulación de 15 Hz.
    message = 0.8 * np.sin(2 * np.pi * 5 * t) + 0.2 * np.sin(2 * np.pi * 15 * t)
    level = 120 + 30 * message
    carrier = np.cos(2 * np.pi * FC * t)
    envelope = 1 + MU * message
    clean = envelope * carrier

    # Canales independientes. El ajuste de escala fija la SNR del ruido blanco.
    rng = np.random.default_rng(2468)
    noise = rng.normal(size=t.size)
    noise *= rms(clean) / (rms(noise) * 10**(SNR / 20))
    noisy = clean + noise
    attenuated = GAIN * clean
    asymmetric = clean + BETA * clean**2
    cases = dict(zip(("Limpia", "Ruido", "Atenuación", "Distorsión"), 
                     (clean, noisy, attenuated, asymmetric)))

    # Medir el segundo armónico relativo a la portadora en la misma salida.
    rows = []
    for name, signal in cases.items():
        f, a = spectrum(signal)
        carrier_bin = np.argmin(abs(f - FC))
        harmonic_bin = np.argmin(abs(f - 2 * FC))
        relative = 20 * np.log10(rms(signal) / rms(clean))
        harmonic = 100 * a[harmonic_bin] / a[carrier_bin]
        rows.append((name, round(relative, 2), round(harmonic, 2)))
    with (OUT / "metricas.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["escenario", "nivel_rms_db", "segundo_armonico_pct"])
        writer.writerows(rows)

    fig, ax = plt.subplots(figsize=(10, 3.8), layout="constrained")
    ax.plot(t, level, color=COLORS[0], lw=2)
    ax.axhline(120, color="#69747c", ls="--", lw=1)
    ax.set(xlim=(0, 0.6), xlabel="Tiempo (s)", ylabel="Nivel simulado (cm)")
    save(fig, "nivel")

    fig, (ax, sx) = plt.subplots(2, 1, figsize=(10, 5.4), layout="constrained")
    window = t < .2
    ax.plot(1000 * t[window], clean[window], color=COLORS[0], lw=.65)
    for sign in (1, -1):
        ax.plot(1000 * t[window], sign * envelope[window], color="#b85a19", lw=1.6)
    ax.set(xlabel="Tiempo (ms)", ylabel="Amplitud AM")
    f, a = spectrum(clean)
    peaks = np.array([1185, 1195, 1200, 1205, 1215])
    bins = np.searchsorted(f, peaks)
    sx.vlines(peaks, 0, a[bins], color=COLORS[0], lw=2.5)
    sx.scatter(peaks, a[bins], color=COLORS[0], s=17)
    sx.set(xticks=peaks, xlim=(1178, 1222), ylim=(0, 1.10),
           xlabel="Frecuencia (Hz)", ylabel="Amplitud FFT")
    save(fig, "am")

    # Trazar referencia en gris y cada canal en color, con escalas compartidas.
    zoom = (t >= 0.035) & (t < 0.042)
    fig, axes = plt.subplots(3, 1, figsize=(10, 5.55), sharex=True,
                             sharey=True, layout="constrained")
    for ax, (name, signal), color in zip(axes, list(cases.items())[1:], COLORS[1:]):
        ax.plot(t[zoom] * 1000, clean[zoom], color="#9aa9ac", ls="--", lw=1.1)
        ax.plot(t[zoom] * 1000, signal[zoom], color=color, lw=1.25)
        ax.set_title(name, loc="left", color=color, fontsize=11)
        ax.set_ylim(-2.25, 2.25)
    fig.supxlabel("Tiempo (ms)")
    fig.supylabel("Amplitud normalizada")
    save(fig, "tiempo_canales")

    fig, axes = plt.subplots(3, 1, figsize=(10, 5.55), sharex=True,
                             sharey=True, layout="constrained")
    ref_freq, ref = spectrum(clean)
    for ax, (name, signal), color in zip(axes, list(cases.items())[1:], COLORS[1:]):
        f, a = spectrum(signal)
        ax.plot(ref_freq, 20 * np.log10(np.maximum(ref, 1e-7)), color="#9aa9ac", lw=1.1)
        ax.plot(f, 20 * np.log10(np.maximum(a, 1e-7)), color=color, lw=.7)
        ax.axvline(2400, color="#525965", ls=":", lw=1)
        ax.set_title(name, loc="left", color=color, fontsize=11)
        ax.set(xlim=(0, 3100), ylim=(-95, 4), xticks=[0, 600, 1200, 1800, 2400, 3000])
    fig.supxlabel("Frecuencia (Hz)")
    fig.supylabel("Amplitud (dB re 1)")
    save(fig, "frecuencia_canales")

    assert np.all(envelope > 0)
    assert np.allclose(spectrum(clean)[1][bins], [.065, .26, 1, .26, .065])
    assert np.isclose(20 * np.log10(rms(clean) / rms(noise)), SNR)
    assert np.isclose(rms(attenuated) / rms(clean), GAIN)
    expected_harmonic = BETA / 2 * np.mean(envelope**2)
    assert np.isclose(spectrum(asymmetric)[1][np.searchsorted(f, 2 * FC)], expected_harmonic)
    print(f"Resultados generados en {OUT}")


if __name__ == "__main__":
    main()
