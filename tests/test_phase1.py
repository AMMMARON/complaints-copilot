from types import SimpleNamespace

import app.llm.client as client
from app.carriers import find_airports_in_text, find_carrier_in_text, resolve_carrier
from app.config import settings, taxonomy, valid_pairs
from app.llm.prompts import FEW_SHOTS, classify_messages
from app.llm.schemas import Classification
from app.pipeline.normalize import light_normalize, normalize_ar


def test_settings_and_taxonomy_load():
    s = settings()
    assert s["llm"]["temperature"] == 0
    assert set(taxonomy()) == {"flight", "baggage", "ticket", "passenger_service", "accessibility", "out_of_scope"}
    assert ("flight", "delay") in valid_pairs()


def test_few_shots_match_schema_and_taxonomy():
    for _, out in FEW_SHOTS:
        obj = Classification.model_validate(out)
        assert (obj.category, obj.subcategory) in valid_pairs()
    assert 6 <= len(FEW_SHOTS) <= 10
    msgs = classify_messages("تأخرت الرحلة")
    assert msgs[0]["role"] == "system" and msgs[-1]["role"] == "user"


def test_normalize():
    assert light_normalize("تأخرت ٧ ساعـــات") == "تأخرت 7 ساعات"
    assert normalize_ar("أبها إلى جدة") == "ابها الي جده"


def test_carrier_and_airport_lookup():
    assert find_carrier_in_text("سافرت على طيران الواحه امس") == "oasis"
    assert resolve_carrier("Sky Falcon") == "skyfalcon"
    assert resolve_carrier("NQ") == "desert"
    assert find_airports_in_text("رحلتي من جدة للرياض") == ["JED", "RUH"]


def test_extract_json_handles_fences_and_think():
    raw = "<think>hmm</think>\n```json\n{\"a\": 1}\n```"
    assert client.extract_json(raw) == '{"a": 1}'


def test_call_json_server_down_returns_none(monkeypatch):
    monkeypatch.setattr(client, "active_model", lambda: "")
    obj, meta = client.call_json([{"role": "user", "content": "x"}], Classification)
    assert obj is None and meta.error


class _FakeCompletions:
    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), 0

    def create(self, **kw):
        self.calls += 1
        content = self.outputs.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def _fake_client(outputs):
    comp = _FakeCompletions(outputs)
    return SimpleNamespace(chat=SimpleNamespace(completions=comp)), comp


GOOD = ('{"category":"flight","subcategory":"delay","what_happened":"تأخير","confidence":0.9}')


def test_call_json_retries_once_then_succeeds(monkeypatch):
    fake, comp = _fake_client(["not json at all", GOOD])
    monkeypatch.setattr(client, "_client", lambda timeout=None: fake)
    obj, meta = client.call_json([{"role": "user", "content": "x"}], Classification, model="m")
    assert obj is not None and obj.subcategory == "delay"
    assert comp.calls == 2 and meta.attempts == 2


def test_call_json_garbage_twice_returns_none(monkeypatch):
    fake, comp = _fake_client(["garbage", '{"category":"spaceship"}'])
    monkeypatch.setattr(client, "_client", lambda timeout=None: fake)
    obj, meta = client.call_json([{"role": "user", "content": "x"}], Classification, model="m")
    assert obj is None and comp.calls == 2 and "invalid JSON" in meta.error
