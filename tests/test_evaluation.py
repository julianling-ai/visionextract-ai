from evaluation.evaluate import categories, summarize


def test_normalize_before_matching():
    assert categories(["Cup", " mug ", "coffee cup"]) == {"mug"}


def test_micro_average_includes_failures():
    def row(image, status, labels, cost):
        return dict(image=image, status=status, predictions=labels, cost_usd=cost, latency_ms=20)

    result = summarize([
        row("01-desk.png", 200, ["Laptop", "coffee cup", "cup", "desk"], "0.001"),
        row("02-desk.jpg", 504, [], "N/A"),
    ])
    assert result["schema_success"] == 0.5
    assert result["precision"] == 2 / 3
    assert result["recall"] == 2 / 5
    assert result["mean_cost_usd"] == "N/A"


def test_missing_predictions():
    row = dict(image="01-desk.png", status=200, predictions=[], cost_usd="0", latency_ms=20)
    result = summarize([row])
    assert result["precision"] is None
    assert result["recall"] == 0
