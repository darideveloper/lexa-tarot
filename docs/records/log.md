# Log

## tarot-deck — 2026-12-05
Shipped: 78 RWS cards in `data/deck.json`, the five draw shapes and `manage.py deck`/`draw`; 69 tests, review pass (self-reviewed, local).
Decided: docs/decisions/0001-rws-deck-reversals.md
Follow-up: #16411

## reading-core-terminal — 2026-12-05
Shipped: terminal reading core: OpenRouter client, three-kind reading engine and `manage.py chat`; 81 tests.
Follow-up: #16484

## reading-service-flows — 2026-12-05
Shipped: five service flows in `manage.py chat`: code catalog, per-question draw with exclusion, session history, Marseille lean/voice/lengths, reasoning-off transport and tolerant parser; 98 tests.

## deck-admin — 2026-12-06
Shipped: deck and five spreads editable in the admin: `DeckCard`/`Spread`/`SpreadPosition` and `Product.spread` from the data migration, `catalog.py`/`SHAPES` retired, `data/deck.json` seed-only; 150 tests green (admin + DB deck).
Decided: docs/decisions/0004-deck-admin.md

## deck-marseille-2 — 2026-12-06
Shipped: Marseille deck corrections (`bastos-08`, `espadas-05`, `copas-04`, XIII, 7 of Swords), third-person `other_meaning`/`other_reversed_meaning` in `DeckCard`, the seed, migration 0012 and `reading.py`, and the lean polarity; merged into main (`5ccd969`), 153 tests OK.
Decided: docs/decisions/0002-marseille-deck.md, docs/decisions/0003-reading-voice-contract.md

## reading-lab — 2026-12-06
Shipped: admin reading lab (draw/chat/saved Reading), Alexa seed, card previews and Posiciones; 203 tests OK, review pass (local — prod unproven).
Decided: docs/decisions/0006-reading-lab.md

## lab-time-block — 2026-12-06
Shipped: consulta/larga read past/present/future as a no-question block and one card per question (6/8 cards); lab and terminal share the order; 204 tests OK, review pass (local — prod unproven).
Decided: docs/decisions/0007-lab-time-block.md

## core-packages — 2026-12-06
Shipped: core split into packages (`core/tests/`, `core/models/`, `core/channels/`), one deck load per reading session, `handle_inbound` as the inbound door; 207 tests OK, review pass (local — prod unproven).
Decided: docs/decisions/0008-single-app-modular-core.md

## agent-persona-crisis — 2026-12-08
Shipped: Prompt/PromptVersion platform, admin validation/versions/restore, engine reads Prompt, dump/sync, Agent shortcut; 248 tests, 8/8 dangerous.
Decided: docs/decisions/0009-prompt-catalog.md
Follow-up: #16503, #16524, reading-eval

## lecturas-calidad — 2026-12-25
Shipped: guard GLM por servicio (lenguaje de veredicto fuera del binario, inclinaciones, «depende de ti», descargos, eco, coloquialismos, repetición contra el historial, género asumido) y fidelidad visual heurística con la imagen real de la carta al generador; etiquetas limpias sin «derecha» ni «Tendencia», ejemplos, voces y glosas RWS limpios; repuntuación GLM-5.3 3,8/5, suite 329 tests verde, review pass (local — prod unproven, self-reviewed).

## lexa-prompt-guard — 2026-12-25
Shipped: test_prompt_pack_never_names_alexa (pack, reglas, defaults y seed sin «Alexa») y skip de la evidencia local ausente en checkouts frescos; suite 330 OK en worktree fresco, review pass (local — prod unproven, self-reviewed); merge 57866e1 pusheado a daridev.
Decided: docs/decisions/0013-prompt-pack-lexa-guard.md

## lecturas-amor — 2026-12-25
Shipped: la última posición de amor pondera el conjunto (instrucción narrativa y voz «Hacia dónde va» con anti-eco sin citar); lote de 10 repuntuado GLM-5.3 17,2/25, meta alcanzada y síntesis no restaurada; suite 331 OK, review pass (local — prod unproven); commit 7101b96 en daridev.

## articulo-cartas — 2026-12-25
Shipped: las cartas se nombran con su artículo (cláusula «con su artículo» en el prompt de lectura, tope 340, y marca del guard con reparación automática); suite 332 OK, comprobado por el dueño en el laboratorio con lectura de amor nueva; evidencia temp p4; commit d94239e en daridev.

## precios-terminados-en-5 — 2026-12-25
Shipped: escalera 45/125/195/295/395 terminada en 5 sembrada por seed_products desde PRODUCT_CATALOG; muestra gratis eliminada (una-pregunta $45 repetible, sin is_sample/sample_used_at); prompts blindados sin montos; docs, investigación y copy de WhatsApp actualizados; suite 338 OK, review pass (local — prod unproven, self-reviewed).
Decided: docs/decisions/0014-pricing-ends-in-5.md

## lectura-vinculo-quality — 2026-12-30
Shipped: quality pass on vínculo readings from the GLM-5.3 review — Lo visible told in own words (never the deck phrase), guard flags 5-word visual copies, third-party feeling verbs and the «destino fijo» echo, and stops reading ages as plazos, the bond closing weighs both threads and answers the concrete doubt, the situación reaches the prompt once and chat takes `--birthdate`; fresh 10-reading batch re-scored 18,95/25; review pass (local — prod unproven, self-reviewed); commit 7efe16c en daridev.
Follow-up: fidelidad visual Marsella (figuras inventadas en cartas de naipe)

## medical-allergy-reading-rule — 2026-12-30
Shipped: ban on medical/allergy advice in readings — agent.reading allergy clause inside the 340-word cap (all three copies validate), guard families for medicine directives, allergen food and allergy/health claims plus disclaimer referral synonyms dropped by _soften; 185 tests OK, review pass (local — prod unproven, self-reviewed); commit 37a0481 en daridev; prod DB prompt sync pending deploy (sync_prompts --apply).
Decided: docs/decisions/0015-drop-disclaimer-sentences.md

## sync-prompts-target-env — 2026-12-30
Shipped: prod DB prompt sync applied via tunnel (sync_prompts --apply on postgresql-lexa); second dry-run Sin cambios and independent prod read show agent.reading carrying the allergy clause at 340 words; review skipped — proof prod sync verified.

## lab-reading-feedback — 2026-12-31
Shipped: Lab reading feedback editor — original bubbles immutable beside the latest per-bubble edited copy (`edited_bubbles`, no history) in the Lecturas detail and the live lab chat; WhatsApp readings and Sin coste runs excluded, question/cards/verdict unchanged by an edit save; suite 64 OK, review pass (local — prod unproven, self-reviewed).

## reading-images — 2026-12-31
Shipped: Lab reading scenes via queued FLUX image jobs with generated deck backs and Spaces-ready storage (filesystem fallback until the follow-up); commit bd3184e pushed, review pass (local — prod unproven, self-reviewed), evidence 2/2 attached.
Follow-up: #17788

## lab-reading-feedback — re-shipped 2026-12-31
Shipped: Lab shows only the edit fields on both lab surfaces (original bubbles stored immutable, not displayed); suite 66 OK, review pass (local — prod unproven, self-reviewed).
