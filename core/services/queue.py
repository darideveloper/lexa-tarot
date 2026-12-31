"""Enqueue rules: debounce + business hours (plan §8)."""

import random
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from core.models import Job


def next_run_at(agent, last_inbound):
    """One reply per burst, and never at 3 AM."""
    now = timezone.now()
    base = max(now, last_inbound)
    # The wall clock must come from the moment the job will run, not from the
    # message timestamp: a backlog processed at night must not wake "this
    # morning" (already in the past).
    local = timezone.localtime(base)

    if agent.hours_start <= local.hour < agent.hours_end:
        return base + timedelta(seconds=random.randint(10, 18))

    wake = local.replace(
        hour=agent.hours_start, minute=random.randint(0, 20), second=0, microsecond=0
    )
    if local.hour >= agent.hours_end:
        wake += timedelta(days=1)
    return wake


def enqueue_image(*, batch, reading_ids, spread_name, cards, situation="", questions=()):
    """Queue one scene generation per lab batch; a pending job for the same
    batch wins, so regenerate clicks never pile up duplicate work. Lab jobs
    carry no conversation, so the pending-per-kind index cannot dedupe them.
    """
    for pending in Job.objects.filter(kind=Job.Kind.IMAGE, status=Job.Status.PENDING):
        if pending.payload.get("batch") == str(batch):
            return pending
    return Job.objects.create(
        kind=Job.Kind.IMAGE,
        conversation=None,
        payload={
            "batch": str(batch),
            "reading_ids": list(reading_ids),
            "spread_name": spread_name,
            "cards": cards,
            "situation": situation,
            "questions": list(questions),
        },
    )


def enqueue_respond(conversation, run_at):
    """Upsert the pending `respond` job: the last message wins the burst."""
    pending = Job.objects.filter(
        conversation=conversation, kind=Job.Kind.RESPOND, status=Job.Status.PENDING
    )
    if pending.update(run_at=run_at):
        return
    try:
        with transaction.atomic():
            Job.objects.create(
                kind=Job.Kind.RESPOND, conversation=conversation, run_at=run_at
            )
    except IntegrityError:
        # Another request won the race and inserted it first.
        pending.update(run_at=run_at)
