import io
import math

import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
import streamlit as st
from scipy import signal


MAX_SECONDS = 30


def read_audio(data):
    """Citește maximum 30 de secunde și convertește în mono."""
    with sf.SoundFile(io.BytesIO(data)) as file:
        sample_rate = file.samplerate
        channels = file.channels
        duration = len(file) / sample_rate

        audio = file.read(
            frames=MAX_SECONDS * sample_rate,
            dtype="float32",
            always_2d=True,
        )

    if len(audio) < 32:
        raise ValueError("Înregistrarea este prea scurtă.")

    if not np.isfinite(audio).all():
        raise ValueError("Înregistrarea conține valori invalide.")

    mono = audio.mean(axis=1)

    return mono, sample_rate, channels, duration


def show_plots(samples, sample_rate):
    st.subheader("Forma semnalului")

    # Reducem doar punctele desenate, nu semnalul analizat.
    step = max(1, math.ceil(len(samples) / 50000))
    indices = np.arange(0, len(samples), step)

    fig, ax = plt.subplots(figsize=(12, 3))

    ax.plot(
        indices / sample_rate,
        samples[indices],
        color="#2563eb",
        linewidth=0.7,
    )

    ax.set_xlabel("Timp [s]")
    ax.set_ylabel("Amplitudine")
    ax.grid(alpha=0.25)

    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.subheader("Spectrogramă")

    window_size = min(1024, len(samples))

    frequencies, times, power = signal.spectrogram(
        samples,
        fs=sample_rate,
        window="hann",
        nperseg=window_size,
        noverlap=window_size // 2,
        scaling="density",
        mode="psd",
    )

    peak = float(power.max())
    power_db = np.full_like(power, -80.0)

    if peak > 0:
        power_db = 10 * np.log10(
            np.maximum(power / peak, 1e-8)
        )

    fig, ax = plt.subplots(figsize=(12, 4))

    mesh = ax.pcolormesh(
        times,
        frequencies,
        power_db,
        shading="auto",
        cmap="magma",
        vmin=-80,
        vmax=0,
    )

    ax.set_xlabel("Timp [s]")
    ax.set_ylabel("Frecvență [Hz]")

    fig.colorbar(
        mesh,
        ax=ax,
        label="Putere relativă [dB]",
    )

    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.caption(
        "Zonele mai luminoase indică o putere mai mare "
        "la frecvențele și momentele respective."
    )