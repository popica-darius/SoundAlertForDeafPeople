import json
import re
import secrets
import ssl
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import truststore


def phone_topic():
    """Păstrează canalul ntfy existent pe calculator."""
    folder = Path.home() / ".soundalert"
    folder.mkdir(exist_ok=True)

    path = folder / "topic.txt"

    try:
        with path.open("x", encoding="ascii") as file:
            file.write("soundalert-" + secrets.token_hex(16))
    except FileExistsError:
        pass

    topic = path.read_text(encoding="ascii").strip()

    if not re.fullmatch(r"soundalert-[0-9a-f]{32}", topic):
        raise ValueError("Canalul salvat este invalid.")

    return topic


def send_push(topic, message, priority=4):
    """Trimite notificarea cu verificarea HTTPS prin Windows."""
    try:
        context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

        request = Request(
            url="https://ntfy.sh/" + topic,
            data=message.encode("utf-8"),
            headers={
                "Title": "SoundAlert",
                "Priority": str(priority),
                "Content-Type": "text/plain; charset=utf-8",
            },
            method="POST",
        )

        with urlopen(
            request,
            timeout=15,
            context=context,
        ) as response:
            if 200 <= response.status < 300:
                return "Acceptată de ntfy"

            return f"HTTP {response.status}"

    except HTTPError as error:
        details = str(error.reason)

        try:
            body = json.loads(error.read(4096))
            if isinstance(body, dict):
                details = str(body.get("error") or details)
        except (ValueError, OSError):
            pass

        return (
            f"ntfy a răspuns cu HTTP {error.code}: {details}"
        ).replace(topic, "[canal]")

    except TimeoutError:
        return (
            "Nu am primit confirmarea de la ntfy în 15 secunde. "
            "Verifică și telefonul înainte să retrimiți."
        )

    except URLError as error:
        return (
            f"Conexiunea la ntfy.sh a eșuat: {error.reason}"
        ).replace(topic, "[canal]")

    except (OSError, ValueError) as error:
        return (
            f"Trimiterea notificării a eșuat: {error}"
        ).replace(topic, "[canal]")