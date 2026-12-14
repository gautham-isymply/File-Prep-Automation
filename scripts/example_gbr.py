"""Reproduce a clearly synthetic GBR CSV -> prepared XLSX using the real engine."""
import csv
from datetime import date
from pathlib import Path

from factoryprep.engine import run


def main():
    folder = Path('data/gbr-review/synthetic')
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / 'SYNTHETIC_WorkSegments.csv'
    with source.open('w', encoding='utf-8-sig', newline='') as handle:
        csv.writer(handle).writerows([
            ['EMPLOYEE', '<DEPARTMENT>', '<DATEIN>', '<DATEOUT>', '<JOBCODEDESC>',
             '<REGHOURS>', '<O1HOURS>', '<O2HOURS>'],
            ['SYNTHETIC-001', '1000', '08/03/2026', '08/03/2026', 'WORK', '8:00', '0:01', '0:00'],
            ['SYNTHETIC-002', '1350', '14/03/2026', '14/03/2026', 'WORK', '7:19', '0:33', '0:15'],
            ['SYNTHETIC-003', '1000', '09/03/2026', '09/03/2026', 'PTO', '8:00', '0:00', '0:00'],
        ])
    target = folder / 'SYNTHETIC_GBR_PREPARED.xlsx'
    report = run('gbr', source, target, week_ending=date(2026, 3, 14), strict=True, overwrite=True)
    if report.status != 'PREPARED':
        raise RuntimeError(report.as_dict())
    print(f'{report.status}: {target.resolve()} ({report.rows_out} rows; synthetic only)')


if __name__ == '__main__':
    main()
