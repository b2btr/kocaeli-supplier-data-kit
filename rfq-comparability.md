# RFQ quote comparability: an auditable seven-offer exercise

A buyer should establish that two quotations answer the same request before comparing prices. This exercise separates six commercial and technical checks from the calculation of the delivered total. It extends the supplier capability data kit with a different unit of observation: an **offer against a specified request and revision**, rather than a supplier capability.

Every record, price, identifier and delivery point in this exercise is independently constructed. No record represents an actual supplier, customer, transaction or market price. The method runs offline with Python's standard library and does not require a commercial platform.

## The decision rule

Freeze the request at quantity 500 finished pieces, drawing revision R3, currency TRY, and the fictional receiving point SIM-GATE. Evaluate it on 25 December 2026. In this classroom example, all offers separately exclude taxes and include exactly the same acceptance and delivery scope. A quote's validity date is inclusive. In a real procurement file, expiry may also include a time and time zone.

For an offer to be comparable, check that revision, quantity, currency and delivery point match the frozen request; that the quote has not expired; and that the technical reviewer has explicitly accepted the offer's stated scope. Then require the three disclosed monetary fields: unit price, one-time setup cost, and total freight to the agreed point. An unknown fee is not zero.

The following model calculates a narrow delivered total, not landed cost, total cost of ownership, or a binding quotation:

    delivered total = ordered quantity × unit price + setup + freight

All money fields have the same currency. This fixture assumes no separate tax, insurance, duty, packaging, inspection, exchange-rate conversion or other cost. A real comparison needs a documented allocation of any additional required expenses, without counting freight or setup twice. Delivery point here describes the agreed destination of the cost comparison; it is not by itself an Incoterms® rule or a statement of risk allocation.

## Reproducible fixture

Save this UTF-8 text as `rfq-quotes.csv`, with one header row. Money uses a decimal point and no thousands separator. A blank value indicates an unknown monetary amount. The identifier must be unique.

```csv
quote_id,revision,qty,currency,delivery_point,valid_until,technical_acceptance,unit_price,setup,freight
SIM-Q01,R3,500,TRY,SIM-GATE,2027-01-05,accepted,42.50,2000,1200
SIM-Q02,R3,500,TRY,SIM-GATE,2027-01-05,accepted,43.80,500,800
SIM-Q03,R3,500,TRY,SIM-GATE,2027-01-05,accepted,39.50,500,
SIM-Q04,R2,500,TRY,SIM-GATE,2027-01-05,accepted,37.00,800,700
SIM-Q05,R3,500,TRY,SIM-GATE,2026-12-20,accepted,37.50,500,200
SIM-Q06,R3,1000,TRY,SIM-GATE,2027-01-05,accepted,35.00,500,600
SIM-Q07,R3,500,TRY,SIM-GATE,2027-01-05,pending,38.00,500,600
```

For each offer, the validator either reports the subtotal on a common basis or holds the row, explaining why. A held row remains part of the record; it is not deleted, ranked last, or repaired using a guessed amount. The constants are deliberately fixed for reproducibility. Re-evaluate at a new date or request only after explicitly revising those constants and recording the new assumptions.

## An offline reference implementation

Save this as `compare-rfq.py` beside the CSV file. Use Python 3. No libraries, network connection or account credentials are needed.

```python
import csv, re
from datetime import date
from decimal import Decimal
from io import StringIO

HEADER = ["quote_id", "revision", "qty", "currency", "delivery_point",
          "valid_until", "technical_acceptance", "unit_price", "setup", "freight"]
AS_OF = date(2026, 12, 25)
REV, QTY, CUR, DEST = "R3", 500, "TRY", "SIM-GATE"

def report(csv_text):
    reader = csv.DictReader(StringIO(csv_text, newline=""))
    if reader.fieldnames != HEADER:
        raise ValueError("unexpected header")
    seen, ready, held = set(), [], []
    for row in reader:
        if None in row or any(row[key] is None for key in HEADER):
            raise ValueError("invalid field count")
        qid = row["quote_id"]
        if not re.fullmatch(r"SIM-Q[0-9]{2}", qid) or qid in seen:
            raise ValueError("invalid or duplicate quote ID")
        seen.add(qid)
        qty = row["qty"]
        if not re.fullmatch(r"[1-9][0-9]*", qty):
            raise ValueError("invalid quantity")
        until = row["valid_until"]
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", until):
            raise ValueError("invalid date format")
        valid_until = date.fromisoformat(until)
        status = row["technical_acceptance"]
        if status not in {"accepted", "pending", "rejected"}:
            raise ValueError("invalid acceptance")
        costs = {}
        for field in ("unit_price", "setup", "freight"):
            value = row[field]
            if value and not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", value):
                raise ValueError("invalid price field: " + field)
            costs[field] = Decimal(value) if value else None
        reasons = []
        if row["revision"] != REV: reasons.append("revision")
        if int(qty) != QTY: reasons.append("quantity")
        if row["currency"] != CUR: reasons.append("currency")
        if row["delivery_point"] != DEST: reasons.append("delivery point")
        if valid_until < AS_OF: reasons.append("expired")
        if status != "accepted": reasons.append("technical acceptance")
        for field in ("unit_price", "setup", "freight"):
            if costs[field] is None: reasons.append("unknown " + field)
        if reasons:
            held.append((qid, reasons))
        else:
            total = Decimal(QTY) * costs["unit_price"] + costs["setup"] + costs["freight"]
            ready.append((qid, total))
    ready.sort(key=lambda entry:(entry[1], entry[0]))
    return ready, held

if __name__ == "__main__":
    from pathlib import Path
    ready, held = report(Path("rfq-quotes.csv").read_text(encoding="utf-8"))
    print("Comparable:")
    for qid, total in ready:
        print(qid, format(total, ".2f"), CUR)
    print("Needs clarification:")
    for qid, reasons in held:
        print(qid + ": " + ", ".join(reasons))
```

Expected output:

```text
Comparable:
SIM-Q02 23200.00 TRY
SIM-Q01 24450.00 TRY
Needs clarification:
SIM-Q03: unknown freight
SIM-Q04: revision
SIM-Q05: expired
SIM-Q06: quantity
SIM-Q07: technical acceptance
```

Of seven observations, two are comparable and five require clarification. The lower unit price does not win: SIM-Q02's unit price is 1.30 TRY higher, but its setup and freight total is 1,900 TRY lower. At 500 pieces the net difference is 1,250 TRY. Dividing the fixed costs by the unit-price difference gives the mathematical crossover at approximately 1,461.54 pieces, **only if** both pricing structures remain valid at that volume. The fixture supplies no evidence of that; requesting revised quotes is preferable to reusing the 500-piece offer.

Try negative tests: repeat an ID, make a price negative, supply a nonexistent date, or omit a CSV field. These inputs should fail validation. Give SIM-Q03 an explicit freight amount of zero instead of an empty cell: the quote becomes comparable with a total of 20,250 TRY. This tests the difference between a disclosed zero and an absent value. It is not a recommendation to enter zero on real offers.

## Turkish purchasing team's checklist / Satın alma ekibi için kısa kontrol

- Çizim revizyonu, miktar, para birimi ve teslim noktasını aynılaştırın.
- Teklif geçerlilik tarihini ve teknik kabulü fiyat karşılaştırmasından önce kontrol edin.
- Kalıp veya hazırlık bedelini, nakliyeyi ve birim fiyatı ayrı yazın. Bilinmeyen maliyeti sıfır kabul etmeyin.
- Geçersiz veya eksik kayıtları silmeyin; hangi bilgiyle tekrar değerlendirmeye alınacağını belirtin.
- Teklifler aynı koşullara getirilse bile fiyatın dışında kalite, teslim süresi, ticari şartlar ve tedarik risklerini ayrıca inceleyin. Bu örnek ticari karar veya sipariş önerisi değildir.

A real export price may require distinguishing the transfer of risk from allocation of costs. See the [ICC's official Incoterms® overview](https://iccwbo.org/business-solutions/incoterms-rules/). For related practical tools in Türkiye, [KOCAELİT's trade tools](https://kocaelit.org.tr/araclar/) and [TÜRKİYELİT's request-for-quotation form](https://turkiyelit.com/teklif-iste) offer local context. Neither platform is a source for this synthetic exercise; neither is needed to reproduce it.
