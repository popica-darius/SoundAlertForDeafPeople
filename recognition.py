import csv
import math

import numpy as np
import streamlit as st
from scipy import signal


THRESHOLD = 0.50

ALERT_GROUPS = {
    "🐕 Lătrat": [
        "Bark",
        "Bow-wow",
        "Yip",
    ],
    "🚪 Sonerie": [
        "Doorbell",
        "Ding-dong",
    ],
    "✊ Bătăi / ciocănit": [
        "Knock",
    ],
    "📞 Telefon care sună": [
        "Telephone bell ringing",
        "Ringtone",
    ],
    "⏰ Ceas deșteptător": [
        "Alarm clock",
    ],
    "🚨 Alarmă de fum / incendiu": [
        "Smoke detector, smoke alarm",
        "Fire alarm",
    ],
    "👶 Plâns de bebeluș": [
        "Baby cry, infant cry",
    ],
    "🚑 Sirenă": [
        "Siren",
        "Civil defense siren",
        "Police car (siren)",
        "Ambulance (siren)",
        "Fire engine, fire truck (siren)",
    ],
}


@st.cache_resource
def load_yamnet():
    import tensorflow as tf
    import tensorflow_hub as hub

    model = hub.load("https://tfhub.dev/google/yamnet/1")

    labels_path = model.class_map_path().numpy().decode("utf-8")

    with tf.io.gfile.GFile(labels_path, "r") as file:
        labels = [
            row["display_name"]
            for row in csv.DictReader(file)
        ]

    return model, labels


def classify_audio(samples, sample_rate):
    """Întoarce scorul maxim pentru fiecare categorie YAMNet."""
    model, labels = load_yamnet()

    sample_rate = int(sample_rate)
    waveform = np.asarray(samples, dtype=np.float32)

    if waveform.ndim != 1 or waveform.size == 0:
        raise ValueError("Semnalul trebuie să fie mono și să conțină date.")

    if sample_rate <= 0 or not np.isfinite(waveform).all():
        raise ValueError("Semnalul sau frecvența de eșantionare este invalidă.")

    if sample_rate != 16000:
        divisor = math.gcd(sample_rate, 16000)

        waveform = signal.resample_poly(
            waveform,
            up=16000 // divisor,
            down=sample_rate // divisor,
        )

    waveform = np.clip(waveform, -1.0, 1.0).astype(np.float32)

    if len(waveform) < 15600:
        waveform = np.pad(
            waveform,
            (0, 15600 - len(waveform)),
        )

    scores, _, _ = model(waveform)
    peak_scores = scores.numpy().max(axis=0)

    return {
        label: float(score)
        for label, score in zip(labels, peak_scores)
    }


def detect_alerts(scores, threshold=THRESHOLD):
    """Selectează grupurile care ating pragul de alertare."""
    alerts = []

    for name, labels in ALERT_GROUPS.items():
        group_score = max(
            scores.get(label, 0.0)
            for label in labels
        )

        if group_score >= threshold:
            alerts.append((name, group_score))

    return sorted(
        alerts,
        key=lambda item: item[1],
        reverse=True,
    )