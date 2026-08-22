from edgar import Company, set_identity
import os
import time

set_identity("FinSight Research doitwitharjun@email.com")
os.makedirs("data/raw", exist_ok=True)

TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "JPM", "TSLA"]

for ticker in TICKERS:
    print(f"\n{'='*40}")
    print(f"Downloading {ticker}...")

    try:
        company = Company(ticker)
    except Exception as e:
        print(f"  ❌ Could not find company: {e}")
        continue

    for form, limit in [("10-K", 3), ("10-Q", 6)]:
        try:
            results = company.get_filings(form=form).latest(limit)

            # edgartools returns different types depending on version
            # normalize to a list safely
            if hasattr(results, '__iter__') and not hasattr(results, 'filing_date'):
                filing_list = list(results)
            else:
                filing_list = [results]

        except Exception as e:
            print(f"  ❌ {form} fetch failed: {e}")
            continue

        for filing in filing_list:
            try:
                date = str(filing.filing_date)
                filename = f"data/raw/{ticker}_{form}_{date}.html"

                # ✅ call .html() on the filing directly, NOT on filing.document
                html = filing.html()

                if not html or len(str(html).strip()) < 200:
                    print(f"  ⚠️  {form} {date} — empty, skipping")
                    continue

                with open(filename, "w", encoding="utf-8") as f:
                    f.write(str(html))

                size_kb = os.path.getsize(filename) // 1024
                print(f"  ✅ {form} {date} → {size_kb} KB")
                time.sleep(0.3)  # be polite to SEC servers

            except Exception as e:
                print(f"  ❌ {form} {getattr(filing, 'filing_date', '?')}: {e}")

print("\n✅ Done. Checking results...")
files = [f for f in os.listdir("data/raw") if f.endswith(".html")]
print(f"   {len(files)} HTML files downloaded")
for f in sorted(files)[:5]:
    size = os.path.getsize(f"data/raw/{f}") // 1024
    print(f"   {f} — {size} KB")