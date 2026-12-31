"""Generated reading-scene images: service, card back, queue and admin surfaces."""

import base64
import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from core.models import Deck
from core.services import images

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII="
)
STATIC = Path("static/cards")


class FakeResponse:
    def __init__(self, payload=None, error=None):
        self.payload = payload or {"data": [{"b64_json": base64.b64encode(b"PNGDATA").decode()}]}
        self.error = error

    def raise_for_status(self):
        if self.error:
            raise self.error

    def json(self):
        return self.payload


class CapturePost:
    def __init__(self, response=None):
        self.response = response or FakeResponse()
        self.calls = []

    def __call__(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return self.response


def card(slug, name, position="Pasado", reversed_=False):
    return {"id": slug, "name": name, "position": position, "reversed": reversed_}


class ImageServiceTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.tmp)
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.deck, _ = Deck.objects.get_or_create(
            slug="rws", defaults={"name": "Rider-Waite-Smith"}
        )
        self.deck.back_image.save("back.png", SimpleUploadedFile("back.png", PNG_1X1), save=True)
        self.cards = [
            card("mayor-02-sacerdotisa", "La Sacerdotisa", "Pasado"),
            card("mayor-14-templanza", "La Templanza", "Presente", reversed_=True),
        ]

    def generate(self, post, cards=None, **kwargs):
        return images.generate_scene_image(
            deck=self.deck,
            spread_name="Consulta",
            cards=cards if cards is not None else self.cards,
            situation="¿Sigo en este trabajo?",
            questions=["¿Sigo en este trabajo?"],
            post=post,
        )

    def test_payload_sends_fronts_reversed_and_back(self):
        post = CapturePost()
        result = self.generate(post)
        self.assertEqual(result, b"PNGDATA")
        self.assertEqual(len(post.calls), 1)
        payload = post.calls[0]["json"]
        self.assertEqual(payload["model"], "black-forest-labs/flux-3-1-image")
        self.assertEqual(payload["aspect_ratio"], "4:5")
        self.assertEqual(payload["resolution"], "1K")
        self.assertEqual(payload["quality"], "low")
        refs = payload["input_references"]
        self.assertEqual(len(refs), 3)
        decoded = [
            base64.b64decode(ref["image_url"]["url"].split(",", 1)[1]) for ref in refs
        ]
        self.assertEqual(decoded[0], (STATIC / "rws/mayor-02-sacerdotisa.webp").read_bytes())
        self.assertEqual(
            decoded[1], (STATIC / "rws-inv/mayor-14-templanza.webp").read_bytes()
        )
        self.assertEqual(decoded[2], PNG_1X1)

    def test_prompt_carries_spread_cards_situation_and_questions(self):
        post = CapturePost()
        self.generate(post)
        prompt = post.calls[0]["json"]["prompt"]
        self.assertIn("Consulta", prompt)
        self.assertIn("La Sacerdotisa", prompt)
        self.assertIn("La Templanza", prompt)
        self.assertIn("invertida", prompt)
        self.assertIn("¿Sigo en este trabajo?", prompt)

    def test_more_than_ten_references_rejected_before_call(self):
        post = CapturePost()
        many = [card("mayor-02-sacerdotisa", f"Carta {i}") for i in range(10)]
        with self.assertRaises(images.ImageError):
            self.generate(post, cards=many)
        self.assertEqual(post.calls, [])

    def test_missing_back_rejected_before_call(self):
        post = CapturePost()
        self.deck.back_image.delete()
        with self.assertRaises(images.ImageError):
            self.generate(post)
        self.assertEqual(post.calls, [])

    def test_http_failure_becomes_image_error(self):
        import requests

        post = CapturePost(FakeResponse(error=requests.ConnectionError("down")))
        with self.assertRaises(images.ImageError):
            self.generate(post)


class CardBackTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.tmp)
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.deck, _ = Deck.objects.get_or_create(
            slug="rws", defaults={"name": "Rider-Waite-Smith"}
        )

    def test_command_generates_missing_back(self):
        from unittest.mock import patch

        from django.core.management import call_command

        with patch(
            "core.management.commands.generate_card_back.images.generate",
            return_value=PNG_1X1,
        ) as generate:
            call_command("generate_card_back", deck="rws")
        generate.assert_called_once()
        self.deck.refresh_from_db()
        self.assertTrue(self.deck.back_image)
        with self.deck.back_image.open("rb") as handle:
            self.assertEqual(handle.read(), PNG_1X1)

    def test_command_skips_existing_unless_forced(self):
        from unittest.mock import patch

        from django.core.management import call_command

        self.deck.back_image.save(
            "back.png", SimpleUploadedFile("back.png", PNG_1X1), save=True
        )
        with patch(
            "core.management.commands.generate_card_back.images.generate",
            return_value=PNG_1X1,
        ) as generate:
            call_command("generate_card_back", deck="rws")
            generate.assert_not_called()
            call_command("generate_card_back", deck="rws", force=True)
            generate.assert_called_once()

    def test_deck_admin_preview(self):
        from django.contrib import admin

        from core.admin import DeckAdmin

        deck_admin = DeckAdmin(Deck, admin.site)
        self.assertIn("Sin dorso", str(deck_admin.back_preview(self.deck)))
        self.deck.back_image.save(
            "back.png", SimpleUploadedFile("back.png", PNG_1X1), save=True
        )
        self.assertIn("<img", str(deck_admin.back_preview(self.deck)))


class LabImageQueueTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.tmp)
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.deck = Deck.objects.get(slug="rws")

    def test_enqueue_dedupes_by_batch(self):
        import uuid

        from core.models import Job
        from core.services.queue import enqueue_image

        batch = uuid.uuid4()
        first = enqueue_image(batch=batch, reading_ids=[1], spread_name="Consulta", cards=[])
        again = enqueue_image(batch=batch, reading_ids=[1], spread_name="Consulta", cards=[])
        other = enqueue_image(
            batch=uuid.uuid4(), reading_ids=[2], spread_name="Consulta", cards=[]
        )
        self.assertEqual(first.pk, again.pk)
        self.assertNotEqual(first.pk, other.pk)
        self.assertEqual(Job.objects.filter(kind=Job.Kind.IMAGE).count(), 2)

    def test_worker_generates_one_shared_scene_for_the_batch(self):
        import uuid
        from unittest.mock import patch

        from django.core.management import call_command

        from core.models import Job, Reading
        from core.services.queue import enqueue_image

        batch = uuid.uuid4()
        readings = [
            Reading.objects.create(deck=self.deck, image_batch=batch, cards=[], question_index=i)
            for i in (0, 1)
        ]
        enqueue_image(
            batch=batch,
            reading_ids=[r.pk for r in readings],
            spread_name="Consulta",
            cards=[{"id": "x", "name": "X", "position": "Pasado", "reversed": False}],
        )
        with patch(
            "core.management.commands.worker.images.generate_scene_image",
            return_value=PNG_1X1,
        ):
            call_command("worker", "--once")
        for reading in readings:
            reading.refresh_from_db()
            self.assertTrue(reading.image)
        self.assertEqual(readings[0].image.name, readings[1].image.name)
        with readings[0].image.open("rb") as handle:
            self.assertEqual(handle.read(), PNG_1X1)
        self.assertEqual(Job.objects.get().status, Job.Status.DONE)

    def test_worker_failure_keeps_readings_and_records_error(self):
        import uuid
        from unittest.mock import patch

        from django.core.management import call_command

        from core.models import Job, Reading
        from core.services.queue import enqueue_image

        reading = Reading.objects.create(
            deck=self.deck, image_batch=uuid.uuid4(), cards=[], question_index=1
        )
        enqueue_image(
            batch=reading.image_batch,
            reading_ids=[reading.pk],
            spread_name="Consulta",
            cards=[],
        )
        with patch(
            "core.management.commands.worker.images.generate_scene_image",
            side_effect=images.ImageError("blocked"),
        ):
            call_command("worker", "--once")
        reading.refresh_from_db()
        self.assertFalse(reading.image)
        job = Job.objects.get()
        self.assertEqual(job.status, Job.Status.PENDING)
        self.assertEqual(job.attempts, 1)
        self.assertIn("blocked", job.last_error)

    def test_lab_real_reading_enqueues_once_fake_never(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        from core import lab
        from core.models import Agent, Job, Reading, Spread

        agent = Agent.objects.create(
            deck=self.deck, slug="lab-img", name="Lab", persona_prompt="p", reading_prompt="r"
        )
        spread = Spread.objects.get(slug="consulta")
        cards = lab._draw(spread, self.deck)
        questions = {"question_1": "¿Sigo?", "question_2": "¿Hay dinero?", "question_3": "¿Salud?"}
        fake_result = SimpleNamespace(verdict="", bubbles=["ok"])
        with patch("core.lab.reading.read", return_value=fake_result):
            lab._read(agent, self.deck, spread, cards, questions, "situación", fake=True)
        self.assertEqual(Reading.objects.count(), 0)
        self.assertEqual(Job.objects.count(), 0)

        with patch("core.lab.reading.read", return_value=fake_result):
            lab._read(agent, self.deck, spread, cards, questions, "situación", fake=False)
        readings = list(Reading.objects.order_by("question_index"))
        self.assertEqual(len(readings), 4)
        self.assertEqual(len({str(r.image_batch) for r in readings}), 1)
        job = Job.objects.get(kind=Job.Kind.IMAGE)
        self.assertEqual(job.payload["reading_ids"], [r.pk for r in readings])
        self.assertEqual(job.payload["batch"], str(readings[0].image_batch))
        self.assertEqual(len(job.payload["cards"]), len(cards))


class ReadingImageAdminTests(TestCase):
    def setUp(self):
        import tempfile as _t

        self.tmp = _t.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.tmp)
        self._override.enable()
        self.addCleanup(self._override.disable)
        from django.contrib.auth.models import User

        from core.models import Agent, Deck

        self.user = User.objects.create_superuser("img", "img@example.com", "pw")
        self.client.force_login(self.user)
        self.deck = Deck.objects.get(slug="rws")
        self.agent = Agent.objects.create(
            deck=self.deck, slug="lab-img-admin", name="Lab", persona_prompt="p", reading_prompt="r"
        )

    def _lab_read(self, fake=False):
        from unittest.mock import patch

        from django.urls import reverse

        from core.services import reading as reading_svc

        questions = {"question_1": "a", "question_2": "b", "question_3": "c"}
        with patch(
            "core.lab.reading.read", return_value=reading_svc.Reading(["b"])
        ):
            self.client.post(
                reverse("admin:core_lab"),
                {"action": "draw", "spread": "consulta", **questions},
            )
            data = {"action": "read", "spread": "consulta"}
            if fake:
                data["fake"] = "on"
            return self.client.post(reverse("admin:core_lab"), data)

    def test_lab_shows_pending_then_scene_and_regenerate_dedupes(self):
        import uuid
        from unittest.mock import patch

        from django.core.management import call_command
        from django.urls import reverse

        from core.models import Job, Reading

        self._lab_read()
        readings = list(Reading.objects.order_by("question_index"))
        self.assertEqual(len(readings), 4)
        page = self.client.get(reverse("admin:core_lab"), {"spread": "consulta"})
        self.assertContains(page, "se está generando")
        with patch(
            "core.management.commands.worker.images.generate_scene_image",
            return_value=PNG_1X1,
        ):
            call_command("worker", "--once")
        batch = readings[0].image_batch
        page = self.client.get(reverse("admin:core_lab"), {"spread": "consulta"})
        self.assertContains(page, f"/media/readings/scenes/{batch}.png")
        self.assertContains(page, "Regenerar escena")
        self.client.post(
            reverse("admin:core_lab"),
            {"action": "regenerate_image", "spread": "consulta"},
        )
        self.assertEqual(
            Job.objects.filter(kind=Job.Kind.IMAGE, status=Job.Status.PENDING).count(), 1
        )
        self.client.post(
            reverse("admin:core_lab"),
            {"action": "regenerate_image", "spread": "consulta"},
        )
        self.assertEqual(
            Job.objects.filter(kind=Job.Kind.IMAGE, status=Job.Status.PENDING).count(), 1
        )

    def test_lab_fake_never_shows_scene_controls(self):
        from django.urls import reverse

        self._lab_read(fake=True)
        page = self.client.get(reverse("admin:core_lab"), {"spread": "consulta"})
        self.assertNotContains(page, "Regenerar escena")
        self.assertNotContains(page, "Escena de la lectura")

    def test_reading_admin_preview_and_regenerate_action(self):
        import uuid
        from unittest.mock import patch

        from django.contrib import admin
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import RequestFactory

        from core.admin import ReadingAdmin
        from core.models import Job, Reading

        batch_a, batch_b = uuid.uuid4(), uuid.uuid4()
        a1 = Reading.objects.create(
            deck=self.deck, image_batch=batch_a, cards=[], question_index=0
        )
        Reading.objects.create(deck=self.deck, image_batch=batch_a, cards=[], question_index=1)
        Reading.objects.create(deck=self.deck, image_batch=batch_b, cards=[], question_index=1)
        model_admin = ReadingAdmin(Reading, admin.site)
        self.assertIn("Sin escena", str(model_admin.scene_preview(a1)))
        a1.image.save("scene.png", SimpleUploadedFile("scene.png", PNG_1X1), save=True)
        self.assertIn("<img", str(model_admin.scene_preview(a1)))
        self.assertIn("<img", str(model_admin.scene_thumb(a1)))
        request = RequestFactory().get("/admin/")
        with patch.object(ReadingAdmin, "message_user", lambda self, *a, **k: None):
            model_admin.regenerate_scene(request, Reading.objects.all())
            model_admin.regenerate_scene(request, Reading.objects.all())
        jobs = Job.objects.filter(kind=Job.Kind.IMAGE)
        self.assertEqual(jobs.count(), 2)
        self.assertEqual(
            {j.payload["batch"] for j in jobs}, {str(batch_a), str(batch_b)}
        )
        self.assertEqual(len(jobs.get(payload__batch=str(batch_a)).payload["reading_ids"]), 2)


class StorageConfigTests(TestCase):
    """Canonical STORAGE_AWS toggle: settings are import-time, so probe them
    in a subprocess with a dedicated ENV selector file."""

    def _probe(self, lines):
        import os
        import subprocess
        import sys
        from pathlib import Path

        base = Path(__file__).resolve().parents[2]
        env_file = base / ".env.teststorage"
        env_file.write_text("SECRET_KEY=test-storage-config\n" + "\n".join(lines) + "\n")
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("AWS_", "DO_SPACES_")) and k != "STORAGE_AWS"
        }
        env["ENV"] = "teststorage"
        code = (
            "from django.core.files.storage import storages;"
            "d = storages['default']; s = storages['staticfiles'];"
            "print(type(d).__name__, getattr(d, 'location', ''));"
            "print(type(s).__name__, getattr(s, 'location', ''))"
        )
        try:
            out = subprocess.run(
                [sys.executable, "manage.py", "shell", "-c", code],
                cwd=base,
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
        finally:
            env_file.unlink(missing_ok=True)
        self.assertEqual(out.returncode, 0, out.stderr[-1500:])
        return out.stdout.strip().splitlines()[-2:]

    def test_aws_toggle_selects_s3_backends_with_folder_prefix(self):
        lines = self._probe(
            [
                "STORAGE_AWS=True",
                "AWS_ACCESS_KEY_ID=dummy-key",
                "AWS_SECRET_ACCESS_KEY=dummy-secret",
                "AWS_STORAGE_BUCKET_NAME=dummy-bucket",
                "AWS_PROJECT_FOLDER=lexa-tarot-test",
                "AWS_S3_REGION_NAME=fra1",
                "AWS_S3_ENDPOINT_URL=https://fra1.digitaloceanspaces.com",
                "AWS_S3_CUSTOM_DOMAIN=dummy.example.com",
            ]
        )
        self.assertEqual(lines[0], "PublicMediaStorage lexa-tarot-test/media")
        self.assertEqual(lines[1], "StaticStorage lexa-tarot-test/static")

    def test_without_toggle_falls_back_to_filesystem(self):
        lines = self._probe(["STORAGE_AWS=False"])
        self.assertTrue(lines[0].startswith("FileSystemStorage"))
