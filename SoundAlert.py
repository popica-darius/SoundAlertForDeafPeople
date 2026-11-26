import streamlit as st

from audio_processing import MAX_SECONDS, read_audio, show_plots
from live import live_demo
from recognition import classify_audio
from ui import header, phone_settings, show_results


def main():
    st.set_page_config(
        page_title="SoundAlert",
        page_icon="🔔",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    header()
    topic = phone_settings()

    source = st.radio(
        "Sursă audio",
        ["Live", "Fișier audio", "Microfon"],
        horizontal=True,
    )

    if source == "Live":
        live_demo(topic)
        return

    if source == "Microfon":
        upload = st.audio_input(
            "Înregistrează câteva secunde, apoi apasă Stop."
        )
    else:
        upload = st.file_uploader(
            "Încarcă o înregistrare audio",
            type=["wav", "flac", "ogg"],
        )

    if upload is None:
        st.info(
            "Adaugă o înregistrare pentru a începe analiza."
        )
        return

    data = upload.getvalue()

    try:
        samples, sample_rate, channels, duration = read_audio(data)
    except Exception as error:
        st.error(
            f"Înregistrarea nu a putut fi citită: {error}"
        )
        return

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Durată",
        f"{duration:.2f} secunde",
    )

    col2.metric(
        "Frecvență de eșantionare",
        f"{sample_rate} Hz",
    )

    col3.metric(
        "Canale",
        channels,
    )

    st.subheader("Ascultă înregistrarea")

    if source == "Microfon":
        extension = "wav"
    else:
        extension = upload.name.rsplit(".", 1)[-1].lower()

    st.audio(
        data,
        format=f"audio/{extension}",
    )

    if duration > MAX_SECONDS:
        st.info(
            f"Graficele și clasificarea folosesc "
            f"primele {MAX_SECONDS} de secunde."
        )

    show_plots(samples, sample_rate)

    st.subheader("🔎 Recunoașterea sunetelor")

    st.caption(
        "Model preantrenat Google YAMNet."
    )

    if st.button(
        "Analizează sunetul",
        type="primary",
    ):
        try:
            with st.spinner("Analizez înregistrarea..."):
                scores = classify_audio(
                    samples,
                    sample_rate,
                )

            show_results(scores)

        except Exception as error:
            st.error(
                f"Analiza nu a reușit: {error}"
            )


if __name__ == "__main__":
    main()