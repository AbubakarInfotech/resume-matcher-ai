def evaluate_fairness(records, threshold):
    """Evaluate group selection rates using the Four-Fifths Rule."""

    counts = {}

    for record in records:
        group = record["group"]
        score = record["score"]

        if group not in counts:
            counts[group] = {
                "total": 0,
                "passed": 0,
            }

        counts[group]["total"] += 1

        if score >= threshold:
            counts[group]["passed"] += 1

    selection_rates = {}

    for group, stats in counts.items():
        rate = round(stats["passed"] / stats["total"], 3)
        selection_rates[group] = rate

    if not selection_rates:
        impact_ratio = 1.0
    else:
        max_rate = max(selection_rates.values())
        min_rate = min(selection_rates.values())

        impact_ratio = (
            round(min_rate / max_rate, 3)
            if max_rate > 0
            else 1.0
        )

    return {
        "selection_rates": selection_rates,
        "impact_ratio": impact_ratio,
        "passes_four_fifths": impact_ratio >= 0.8,
    }