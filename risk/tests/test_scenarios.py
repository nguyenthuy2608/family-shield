from app.scenarios import by_code, load_scenarios

FRAUD = ["A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "X1"]
NEG = ["N1", "N2", "N3", "N4", "N5", "N6"]


def test_all_codes_present():
    assert sorted(s.code for s in load_scenarios()) == sorted(FRAUD + NEG)


def test_fraud_scenarios_have_sources_and_three_questions():
    for code in FRAUD:
        s = by_code(code)
        assert s.sources, code
        assert len(s.guide.call_script) == 3, code
        assert s.guide.signs and s.guide.advice, code


def test_params_ranges_valid():
    for s in load_scenarios():
        for key, value in s.params.items():
            if isinstance(value, list) and len(value) == 2:
                assert value[0] <= value[1], (s.code, key)
