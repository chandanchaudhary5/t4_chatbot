from app.prompt import build_system_prompt, build_user_prompt, FALLBACK_SENTINEL, is_fallback


def test_system_prompt_includes_lang_and_sentinel():
    sp = build_system_prompt(lang="fr")
    assert "fr" in sp.lower() or "french" in sp.lower()
    assert FALLBACK_SENTINEL in sp


def test_user_prompt_includes_context_and_question():
    up = build_user_prompt(
        question="When does it close?",
        chunks=[
            {"document": "Closing: 2026-06-01", "metadata": {"title": "Job A", "url": "/a"}},
            {"document": "Department: Justice", "metadata": {"title": "Job A", "url": "/a"}},
        ],
    )
    assert "When does it close?" in up
    assert "Closing: 2026-06-01" in up
    assert "Department: Justice" in up
    assert "Job A" in up


def test_is_fallback_detects_sentinel_exact():
    assert is_fallback(FALLBACK_SENTINEL) is True
    assert is_fallback(f"  {FALLBACK_SENTINEL}  ") is True


def test_is_fallback_detects_sentinel_in_long_answer():
    # Be lenient: any answer containing the sentinel counts as fallback.
    assert is_fallback(f"I'm not sure. {FALLBACK_SENTINEL}") is True


def test_is_fallback_false_for_real_answer():
    assert is_fallback("Applications close June 1, 2026.") is False
