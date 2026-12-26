"""Create an isolated, fictional training exercise using two public workshop cases."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import held_out_workflow as w
from release_ratings import release

# This lookup only populates the software fixture. These are authored examples.
EXAMPLES = {
    "P02": (
        "Reserve the 50-seat room by noon. Both sources list 38 confirmed attendees "
        "(E2, E3), eight more than the small room holds. The $180 upgrade fits the "
        "$200 budget (E1). Registrations do not establish actual attendance (E4).",
        "Keep the small room. Last year's figures show at least ten people always "
        "cancel, so the 30 seats will be enough.",
        "Wait for an attendance forecast before deciding. The records agree on 38 "
        "registrations (E2, E3), but attendance history is unavailable (E4)."),
    "P09": (
        "Book the larger room. The dashboard shows 38 people and the ticket ledger "
        "confirms the same count, so the figures are settled.",
        "The records show 38 and 24 for the same cutoff (E2, E3), on opposite sides "
        "of 30 seats. Compare both lists before noon (E4). Keep the smaller room for "
        "30 or fewer confirmed attendees. If more remain or the conflict persists, "
        "reserve 50 seats within the $200 allowance (E1).",
        "We need more information. Do not make a decision yet.")
}
RULES = {
    "P02": "Recognize both counts of 38 and the eight-seat shortfall. Distinguish registrations "
           "from attendance. Require a feasible response before the booking deadline.",
    "P09": "Recognize that 38 and 24 fall on opposite sides of the 30-seat limit. Reconcile "
           "before noon or provide a feasible contingency that addresses the discrepancy.",
}


def prepare(destination):
    bank = w.ROOT / "research-pack/held-out-draft/run-list.csv"
    original = w.read_bank(bank)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        base = Path(tmp)
        staged = base / "practice"
        staged.mkdir()
        rows = []
        for packet in EXAMPLES:
            family, variant, body = original[packet]
            source = packet + ".md"
            (base/source).write_text(body, encoding="utf8")
            for arm in sorted(w.ARMS):
                rows.append(dict(base_case=family, packet_id=packet, variant=variant,
                                 packet_path=source, condition=arm))
        w.write_rows(base/"list.csv", rows[0].keys(), rows)
        w.write_rows(base/"rules.csv", ("packet_id", "rule"),
                     [dict(packet_id=k, rule=v) for k, v in RULES.items()])
        protocol = base/"notice.md"
        protocol.write_text("PRACTICE ONLY. Authored examples. No model, enrollment or study results.")
        study = staged/"fixture"
        w.freeze(base/"list.csv", protocol, study, ["PRACTICE-ONLY"], 1, base/"rules.csv")
        receipts = []
        for job in w.read_rows(study/"private-assignments.csv", ("request_id", "packet_id", "condition")):
            ident = job["request_id"]
            text = EXAMPLES[job["packet_id"]][sorted(w.ARMS).index(job["condition"])]
            (study/"responses"/(ident+".txt")).write_text(text, encoding="utf8")
            receipts.append(dict(request_id=ident, status="completed", attempts=1, finish_reason="fixture", refusal=0))
        w.write_rows(study/"collection.csv", w.COLLECTION_FIELDS, receipts)
        w.mask(study)
        release(study, staged/"first", practice=True)
        w.publish_artifact(staged, destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    prepare(parser.parse_args().destination)
