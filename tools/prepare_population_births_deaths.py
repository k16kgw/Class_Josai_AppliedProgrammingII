"""総務省の公表PDFから第12回用の出生数・死亡数を抽出する．

実行例：python tools/prepare_population_births_deaths.py /path/to/2024gaiyou.pdf
PDF省略時はSOURCE_URLから取得する．PDFの抽出にはpdftotext（Poppler）が必要．
"""

import csv
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.request import urlopen


SOURCE_URL = "https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf"
ROOT = Path(__file__).resolve().parents[1]


def extract(pdf_path):
    # 印刷ページ2，第2表．後続の第3表は対象外とする．
    text = subprocess.run(
        ["pdftotext", "-layout", "-f", "2", "-l", "2", str(pdf_path), "-"],
        check=True, capture_output=True, text=True,
    ).stdout.split("注1)")[0]
    with (ROOT / "data/population_japan.csv").open() as stream:
        population = {int(row["year"]): int(row["total_population_thousand"])
                      for row in csv.DictReader(stream)}
    rows = []
    for line in text.splitlines():
        fields = re.sub(r"5\)", "", line).replace(",", "").split()
        if not fields or not re.fullmatch(r"20\d{2}", fields[0]):
            continue
        year = int(fields[0])
        if 2001 <= year <= 2020:
            assert int(fields[1]) == population[year], (year, fields)
            rows.append([year, int(fields[4]), int(fields[5])])
    assert [row[0] for row in rows] == list(range(2001, 2021))
    assert all(births > 0 and deaths > 0 for _, births, deaths in rows)
    target = ROOT / "data/population_japan_births_deaths.csv"
    with target.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["year", "births_thousand", "deaths_thousand"])
        writer.writerows(rows)
    print(target.name, len(rows), "行（前年10月〜当年9月，千人）")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        extract(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "2024gaiyou.pdf"
            with urlopen(SOURCE_URL, timeout=60) as response:
                pdf.write_bytes(response.read())
            extract(pdf)
