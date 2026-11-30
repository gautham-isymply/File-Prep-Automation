"""Manual-based synthetic GBR output contract; not destination certification."""
import csv
from datetime import date, datetime
from hashlib import sha256

import pytest
import yaml
from openpyxl import load_workbook

from factoryprep.config import ConfigError, load_profile
from factoryprep.detect import detect_profile
from factoryprep.engine import run

HEADERS = ['EMPLOYEE', '<DEPARTMENT>', '<DATEIN>', '<TIMEIN>', '<DATEOUT>',
           '<TIMEOUT>', '<JOBCODE>', '<JOBCODEDESC>', '<REGHOURS>', '<O1HOURS>',
           '<O2HOURS>', '<EXPORTSTART>', 'COMMENT']
WEEK = date(2026, 3, 14)


def records():
    # Independently expected selected REG = 8 + 7h19m; OT = 1m + 33m + 15m.
    result = []
    for employee, day, dept, job, reg, ot1, ot2 in [
        ('001', '08/03/2026', '1000', 'WORK', '8:00', '0:01', '0:00'),
        ('002', '14/03/2026', '1350', 'WORK', '7:19', '0:33', '0:15'),
        ('003', '09/03/2026', '1000', 'PTO', '8:00', '0:00', '0:00'),
        ('004', '10/03/2026', '9999', 'WORK', '8:00', '0:00', '0:00'),
        ('005', '07/03/2026', '1000', 'WORK', '8:00', '0:00', '0:00'),
        ('006', '15/03/2026', '1000', 'WORK', '8:00', '0:00', '0:00'),
    ]:
        result.append([employee, dept, day, '06:00', day, '14:00', 'REG', job,
                       reg, ot1, ot2, '08/03/2026', 'synthetic, unchanged'])
    return result


@pytest.mark.parametrize('kind', ['csv', 'xlsx'])
def test_exact_gbr_cells_and_weekly_totals(tmp_path, workbook_factory, kind):
    data = records()
    if kind == 'csv':
        source = tmp_path / 'WorkSegments.csv'
        with source.open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerows([HEADERS, *data])
    else:
        source = workbook_factory('WorkSegments', HEADERS, data)
        wb = load_workbook(source)
        for row in range(2, len(data) + 2):
            for col in (9, 10, 11):
                h, m = map(int, wb.active.cell(row, col).value.split(':'))
                wb.active.cell(row, col).value = (h * 60 + m) / 1440
                wb.active.cell(row, col).number_format = '[h]:mm'
        wb.save(source)
        wb.close()
    before = sha256(source.read_bytes()).hexdigest()
    assert detect_profile(source) == 'gbr'
    target = tmp_path / 'prepared.xlsx'
    report = run('gbr', source, target, week_ending=WEEK, strict=True)
    assert report.status == 'PREPARED', report.as_dict()
    assert report.rows_in == report.rows_out == 6
    assert report.columns_out == HEADERS
    assert sha256(source.read_bytes()).hexdigest() == before
    assert report.diagnostics['source_sha256'] == before
    metrics = report.diagnostics['filtered_reconciliation_metrics']
    assert metrics['paid_hours_filtered'] == {'total': 15.316667, 'rows': 2}
    assert metrics['ot1_hours_filtered'] == {'total': 0.566667, 'rows': 2}
    assert metrics['ot2_hours_filtered'] == {'total': 0.25, 'rows': 2}
    assert sum(metrics[k]['total'] for k in ('ot1_hours_filtered', 'ot2_hours_filtered')) == pytest.approx(49 / 60, abs=1e-6)
    wb = load_workbook(target, data_only=False)
    sh = wb.active
    assert wb.sheetnames == ['GBR']
    assert sh.max_column == len(HEADERS) and sh.max_row == 7
    assert list(next(sh.values)) == HEADERS
    for row_index, original in enumerate(data, 2):
        for col, value in enumerate(original, 1):
            cell = sh.cell(row_index, col)
            if col in (3, 5):
                assert cell.value == datetime.strptime(value, '%d/%m/%Y')
                assert cell.data_type == 'd' and cell.number_format == 'yyyymmdd'
            elif col in (9, 10, 11):
                h, m = map(int, value.split(':'))
                assert cell.value == pytest.approx(h + m / 60, abs=1e-8)
                assert cell.data_type == 'n' and cell.number_format == '0.00'
            else:
                assert cell.value == value
            assert cell.data_type not in ('f', 'e')
    assert sh['I3'].value != 7.32  # Display rounding must not change stored hours.
    first_values = list(sh.values)
    wb.close()
    # Fractional decimal exports require an explicit reviewed units contract.
    again = tmp_path / 'again.xlsx'
    result = run('gbr', target, again, week_ending=WEEK, strict=True)
    assert result.status == 'FAILED'
    assert 'AMBIGUOUS_TIME_FRACTION' in {issue.code for issue in result.issues}
    assert not again.exists()
    spec = load_profile('gbr')
    spec['hours_encoding'] = {key: 'decimal_hours' for key in ('REGHOURS', 'O1HOURS', 'O2HOURS')}
    (tmp_path / 'gbr.yaml').write_text(yaml.safe_dump(spec), encoding='utf-8')
    result = run('gbr', target, again, week_ending=WEEK, strict=True, config_dir=tmp_path)
    assert result.status == 'PREPARED', result.as_dict()
    wb = load_workbook(again)
    assert list(wb.active.values) == first_values
    wb.close()


@pytest.mark.parametrize('bad', [0.5, '#VALUE!', -1, None, 'invalid'])
def test_invalid_gbr_hours_block_without_replacing_prior_output(workbook_factory, tmp_path, bad):
    row = records()[0]
    row[8] = bad
    source = workbook_factory('bad_gbr', HEADERS, [row])
    original = source.read_bytes()
    target = tmp_path / 'prior.xlsx'
    target.write_bytes(b'previous successful output sentinel')
    report = run('gbr', source, target, week_ending=WEEK)
    assert report.status == 'FAILED'
    assert target.read_bytes() == b'previous successful output sentinel'
    assert source.read_bytes() == original
    assert report.output_path is None


def test_gbr_requires_sheet_selection_when_two_match(workbook_factory, tmp_path):
    source = workbook_factory('two_gbr', HEADERS, records())
    wb = load_workbook(source)
    wb.copy_worksheet(wb.active).title = 'Other'
    wb.save(source)
    wb.close()
    target = tmp_path / 'candidate.xlsx'
    assert run('gbr', source, target, week_ending=WEEK).status == 'FAILED'
    assert not target.exists()
    assert run('gbr', source, target, sheet='Other', week_ending=WEEK).status == 'PREPARED'


def test_gbr_header_preservation_setting_requires_boolean(tmp_path):
    spec = load_profile('gbr')
    spec['output']['preserve_source_headers'] = 'yes'
    (tmp_path / 'gbr.yaml').write_text(yaml.safe_dump(spec), encoding='utf-8')
    with pytest.raises(ConfigError, match='preserve_source_headers must be boolean'):
        load_profile('gbr', tmp_path)
