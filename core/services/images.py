"""OpenRouter image generation: one realistic scene per lab reading.

The HTTP shape stays here, like `llm.complete`: callers pass the deck, the
drawn cards and the lab situation/questions; the reading bubbles never enter
the prompt. Retries belong to the worker job, so a single attempt is made.
"""

import base64
from pathlib import Path

import requests
from django.conf import settings

URL = "https://openrouter.ai/api/v1/images"
TIMEOUT = 120
ASPECT_RATIO = "4:5"
RESOLUTION = "1K"
QUALITY = "low"
OUTPUT_FORMAT = "png"
MAX_REFERENCES = 10
MIMES = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


class ImageError(Exception):
    """The image call failed or the references cannot be sent."""


def _data_url(raw, suffix):
    mime = MIMES.get(suffix.lower(), "image/png")
    return f"data:{mime};base64," + base64.b64encode(raw).decode()


def _front_bytes(deck, drawn):
    folder = f"{deck.slug}-inv" if drawn.get("reversed") else deck.slug
    path = Path(settings.BASE_DIR) / "static" / "cards" / folder / f"{drawn['id']}.webp"
    try:
        return path.read_bytes(), path.suffix
    except OSError as exc:
        raise ImageError(f"card image not found: {path.name}") from exc


def _back_bytes(deck):
    if not deck.back_image:
        raise ImageError(f"deck {deck.slug} has no card back")
    with deck.back_image.open("rb") as handle:
        return handle.read(), Path(deck.back_image.name).suffix


def scene_prompt(spread_name, cards, situation="", questions=()):
    lines = [
        "Realistic candid smartphone photo of a tarot reading in progress: "
        "the reference card fronts laid face up on a polished dark "
        "reddish-brown wooden table in a bright ordinary room, natural "
        "daylight, cards placed slightly crooked with uneven spacing, subtle "
        "reflections on the wood. Imperfect everyday snapshot, not styled. "
        "The last reference is the deck's card-back design: the face-down "
        "deck beside the cards shows that back. Keep every card's artwork "
        "faithful to its reference. No people, no hands, no props, no candles, "
        "no text beyond the cards' own artwork.",
        f"Tirada: {spread_name}",
        "Cartas:",
    ]
    for drawn in cards:
        suffix = ", invertida" if drawn.get("reversed") else ""
        lines.append(f"- {drawn.get('position', '')} ({drawn['name']}){suffix}")
    if situation:
        lines.append(f"Situación: {situation}")
    for index, question in enumerate(questions, start=1):
        if question:
            lines.append(f"Pregunta {index}: {question}")
    return "\n".join(lines)


def generate(prompt, references, *, model=None, post=None):
    """Return the generated image bytes for `prompt` + reference images.

    `references` is a list of `(bytes, suffix)` pairs. More than
    MAX_REFERENCES is rejected before any provider call.
    """
    if len(references) > MAX_REFERENCES:
        raise ImageError(
            f"{len(references)} references exceed the image model cap of {MAX_REFERENCES}"
        )
    api_key = settings.OPENROUTER_API_KEY
    if not api_key:
        raise ImageError("OPENROUTER_API_KEY is not set")
    payload = {
        "model": model or settings.IMAGE_MODEL,
        "prompt": prompt,
        "n": 1,
        "aspect_ratio": ASPECT_RATIO,
        "resolution": RESOLUTION,
        "quality": QUALITY,
        "output_format": OUTPUT_FORMAT,
        "input_references": [
            {"type": "image_url", "image_url": {"url": _data_url(raw, suffix)}}
            for raw, suffix in references
        ],
    }
    poster = post or requests.post
    try:
        response = poster(
            URL,
            json=payload,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        raw = base64.b64decode(response.json()["data"][0]["b64_json"], validate=True)
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ImageError(f"image generation failed: {exc}") from exc
    if not raw:
        raise ImageError("image generation returned no image")
    return raw


def scene_payload(readings, situation="", questions=None):
    """Queue payload shared by every Reading of one lab batch: all drawn
    cards once (by position), the spread name, and the situation/questions
    the lab already had. Used to (re)enqueue a batch from the lab or admin.
    """
    readings = sorted(readings, key=lambda r: (r.question_index, r.pk))
    cards, seen = [], set()
    for reading in readings:
        for drawn in reading.cards or []:
            key = (drawn.get("id"), drawn.get("position"), drawn.get("reversed"))
            if key not in seen:
                seen.add(key)
                cards.append(drawn)
    spread = readings[0].spread if readings else None
    if questions is None:
        questions = [r.question for r in readings if r.question_index > 0]
    if not situation and spread is not None and spread.kind in ("narrative", "bond"):
        situation = next((r.question for r in readings if r.question_index == 0), "")
    return {
        "batch": readings[0].image_batch,
        "reading_ids": [r.pk for r in readings],
        "spread_name": spread.name if spread else "",
        "cards": cards,
        "situation": situation,
        "questions": list(questions),
    }


def generate_scene_image(
    *, deck, spread_name, cards, situation="", questions=(), model=None, post=None
):
    """Compose the lab scene: every drawn front, then the deck back."""
    references = [_front_bytes(deck, drawn) for drawn in cards]
    references.append(_back_bytes(deck))
    prompt = scene_prompt(spread_name, cards, situation, questions)
    return generate(prompt, references, model=model, post=post)
