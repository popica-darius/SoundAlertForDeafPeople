from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import numpy as np
import streamlit as st

from notifications import send_push
from recognition import classify_audio, detect_alerts
from ui import alert_card


def live_demo(topic):
    st.subheader("🎙️ Ascultare live")

    st.caption(
        "Microfonul calculatorului pe care rulează Python. "
        "Analizăm 15 blocuri de câte o secundă. "
        "Procesarea poate prelungi durata sesiunii."
    )

    st.session_state.setdefault("journal", [])

    start = st.button(
        "Pornește ascultarea",
        type="primary",
    )

    status = st.empty()
    banner = st.empty()

    if start:
        last_active = {}
        pending = []

        try:
            import sounddevice as sd

            device = sd.query_devices(kind="input")
            sample_rate = int(device["default_samplerate"])

            status.info("Pregătesc modelul...")

            # Inițializăm modelul înainte de pornirea microfonului.
            classify_audio(
                np.zeros(16000, dtype=np.float32),
                16000,
            )

            with ThreadPoolExecutor(max_workers=2) as sender:
                try:
                    with sd.InputStream(
                        channels=1,
                        samplerate=sample_rate,
                        dtype="float32",
                    ) as stream:
                        for block_number in range(1, 16):
                            status.info(
                                f"Ascult acum — blocul {block_number}/15."
                            )

                            block, overflow = stream.read(sample_rate)

                            if overflow:
                                st.warning(
                                    "S-au pierdut eșantioane audio. "
                                    "Procesarea nu a ținut pasul cu microfonul."
                                )

                            scores = classify_audio(
                                block[:, 0],
                                sample_rate,
                            )

                            alerts = detect_alerts(scores)

                            for name, score in alerts:
                                previous = last_active.get(name, -10)
                                last_active[name] = block_number

                                # Evităm repetarea imediată a aceleiași alerte.
                                if block_number - previous <= 2:
                                    continue

                                stamp = datetime.now().strftime("%H:%M:%S")

                                event = {
                                    "Ora": stamp,
                                    "Alertă": name,
                                    "Scor": round(score, 3),
                                    "Notificare": "Dezactivată",
                                }

                                st.session_state.journal.append(event)

                                banner.markdown(
                                    alert_card(
                                        name,
                                        f"{stamp} · scor {score:.3f}",
                                    ),
                                    unsafe_allow_html=True,
                                )

                                if topic:
                                    event["Notificare"] = "În curs"

                                    job = sender.submit(
                                        send_push,
                                        topic,
                                        f"{name} · {stamp}",
                                    )

                                    pending.append((event, job))

                finally:
                    # Actualizăm istoricul după finalizarea trimiterilor.
                    for event, job in pending:
                        try:
                            event["Notificare"] = job.result()
                        except Exception as error:
                            event["Notificare"] = (
                                f"Trimiterea a eșuat: {error}"
                            )

            status.success(
                "Sesiune încheiată. Microfonul este oprit."
            )

            if not last_active:
                banner.info(
                    "Nicio alertă detectată în această sesiune."
                )

        except Exception as error:
            status.error(
                f"Ascultarea s-a oprit: {error}"
            )

    if st.session_state.journal:
        st.subheader("Istoricul alertelor live")

        st.dataframe(
            st.session_state.journal[::-1],
            hide_index=True,
        )

        st.caption(
            "Istoricul este păstrat în sesiunea curentă a aplicației. "
            "«Acceptată de ntfy» confirmă acceptarea mesajului de server, "
            "nu primirea lui pe telefon."
        )