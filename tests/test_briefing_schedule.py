"""The daily briefing job is scheduled only when an LLM provider can be built (the VM runs without an API key)."""
from osint_monitor.core import scheduler


def _job_ids(monkeypatch, ready):
    monkeypatch.setattr(scheduler, "_active_scheduler", scheduler._active_scheduler)   # restored after the test
    monkeypatch.setattr(scheduler, "_intervals", dict(scheduler._intervals))
    monkeypatch.setattr(scheduler, "_briefing_llm_ready", lambda: ready)
    return {j.id for j in scheduler.create_scheduler().get_jobs()}


def test_no_llm_no_daily_briefing_job(monkeypatch):
    assert "daily_briefing" not in _job_ids(monkeypatch, False)


def test_llm_configured_schedules_daily_briefing(monkeypatch):
    assert "daily_briefing" in _job_ids(monkeypatch, True)


def test_missing_key_means_not_ready(monkeypatch):
    from osint_monitor.analysis import llm

    def no_key():
        raise llm.LLMConfigurationError("OpenAI API key not found")
    monkeypatch.setattr(llm, "get_llm", no_key)
    assert scheduler._briefing_llm_ready() is False
