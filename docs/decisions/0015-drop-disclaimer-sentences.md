# Drop disclaimer sentences in readings

Decided: 2026-12-30

Because: the p5 lab check showed the model ending health readings with a referral («consultarlo con un médico») through every retry — flag-and-retry alone cannot stop a sentence the persona prompt keeps regenerating, and «preguntarle a un médico» evaded the old disclaimer regex.

Alternatives: prompt-only ban (paraphrases slip); accept in-reading referrals (contradicts ADR 0010); input Porter gate (not built, never sees generated text).

Consequence: `_soften` drops disclaimer-matching sentences (referral synonyms included) before any return path in `reading.read`; the guard still flags them standalone for eval and lab traces.
