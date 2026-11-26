from html import escape

import streamlit as st

from notifications import phone_topic, send_push
from recognition import THRESHOLD, detect_alerts


def header():
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1100px;
            padding-top: 3rem;
        }

        .sa-header {
            background: #112c35;
            color: white;
            border-radius: 18px;
            padding: 28px 32px;
            margin-bottom: 1.5rem;
        }

        .sa-header h1 {
            color: white;
            font-size: clamp(32px, 5vw, 52px);
            padding: 0;
            margin: 0;
        }

        .sa-header p {
            color: #c2ddd7;
            margin: 10px 0 0;
        }

        .event-card {
            border-left: 6px solid #187457;
            background: #ddf7ed;
            color: #103c31;
            border-radius: 12px;
            padding: 20px 24px;
            margin: 12px 0;
        }

        .event-card strong {
            font-size: 1.5rem;
        }

        .event-card div {
            margin-top: 6px;
        }

        button[kind="primary"] {
            background: #11614f;
            border-color: #11614f;
            color: white;
        }
        </style>

        <div class="sa-header">
            <h1>🔔 SoundAlert</h1>
            <p>Recunoașterea sunetelor ambientale și alerte pe telefon</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def alert_card(name, detail):
    return (
        '<div class="event-card" role="status">'
        f"<strong>{escape(name)}</strong>"
        f"<div>{escape(detail)}</div>"
        "</div>"
    )


def phone_settings():
    with st.sidebar:
        st.header("📱 Telefon")

        enabled = st.checkbox(
            "Trimite alertele live pe telefon"
        )

        if not enabled:
            st.caption(
                "Activează opțiunea pentru configurarea ntfy."
            )
            return None

        try:
            topic = phone_topic()
        except (OSError, ValueError) as error:
            st.error(f"Nu pot citi canalul: {error}")
            return None

        with st.expander(
            "Conectează telefonul",
            expanded=True,
        ):
            st.write(
                "În aplicația ntfy, adaugă un abonament "
                "pe serverul https://ntfy.sh cu acest nume:"
            )

            st.code(topic, language=None)

            st.caption(
                "Păstrează numele canalului pentru tine. "
                "Oricine îl cunoaște poate primi sau publica mesaje."
            )

            st.write(
                "Permite notificările și activează vibrațiile "
                "pentru ntfy în setările telefonului."
            )

            if st.button("Trimite o notificare de test"):
                with st.spinner("Trimit notificarea..."):
                    result = send_push(
                        topic,
                        "Test SoundAlert. Verifică vibrația telefonului.",
                    )

                if result == "Acceptată de ntfy":
                    st.success(
                        "ntfy a acceptat mesajul. Verifică telefonul."
                    )
                else:
                    st.error(result)

        st.caption(
            "Notificările automate sunt trimise din modul Live. "
            "Vibrația depinde de setările telefonului."
        )

        return topic


def show_results(scores):
    st.subheader("🔔 Alerte detectate")

    alerts = detect_alerts(scores)

    for name, score in alerts:
        st.markdown(
            alert_card(
                name,
                f"Scor model: {score:.3f}",
            ),
            unsafe_allow_html=True,
        )

    if not alerts:
        st.info(
            "Niciuna dintre categoriile urmărite "
            "nu a atins pragul de alertare."
        )

    st.caption(
        f"Prag experimental: {THRESHOLD:.2f}. "
        "Scorurile nu reprezintă procente de certitudine."
    )

    with st.expander("Rezultate tehnice", expanded=True):
        top = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True,
        )[:5]

        st.dataframe(
            [
                {
                    "Categorie": label,
                    "Scor maxim": round(score, 3),
                }
                for label, score in top
            ],
            hide_index=True,
        )

        st.caption(
            "Mai multe categorii pot descrie același sunet. "
            "Scorul maxim este calculat pe ferestrele analizate."
        )