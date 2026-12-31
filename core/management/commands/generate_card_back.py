"""Generate the one card-back image each deck must store.

Safe by default: a deck that already has a back is skipped, so an approved
back is never replaced accidentally. `--force` is the deliberate reset.
Generation goes through `core.services.images` with the configured image
model; the result lands on `Deck.back_image` (Spaces in prod, local
filesystem in dev). Never run on deploy: backs are generated once by hand.
"""

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from core.models import Deck
from core.services import images


def back_prompt(deck):
    return (
        f"Tarot card back design for the {deck.name} deck, vertical portrait "
        "orientation, full-bleed ornate pattern filling the entire frame edge "
        "to edge: deep midnight-blue background, vintage golden celestial "
        "motifs (stars, crescents, sun rays), fine engraved linework, "
        "symmetrical, aged paper texture, antique illustrated style. "
        "No text, no words, no letters, no numbers, no people, no table."
    )


class Command(BaseCommand):
    help = "Genera el dorso de cada baraja con el modelo de imagen si falta (o con --force)."

    def add_arguments(self, parser):
        parser.add_argument("--deck", help="Generar solo la baraja con este slug.")
        parser.add_argument(
            "--force", action="store_true", help="Regenerar aunque la baraja ya tenga dorso."
        )

    def handle(self, *args, **options):
        decks = Deck.objects.order_by("slug")
        if options["deck"]:
            decks = decks.filter(slug=options["deck"])
            if not decks.exists():
                raise CommandError(f"no existe la baraja {options['deck']}")
        for deck in decks:
            if deck.back_image and not options["force"]:
                self.stdout.write(f"{deck.slug}: ya tiene dorso; se omite")
                continue
            raw = images.generate(back_prompt(deck), [])
            deck.back_image.save(f"{deck.slug}-back.png", ContentFile(raw), save=True)
            self.stdout.write(f"{deck.slug}: dorso generado")
