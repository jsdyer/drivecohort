"""Build a separate public model inventory from one complete Backblaze daily archive."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile
from refresh import bounds


def daily(handle, day):
    header = next(csv.reader([handle.readline().decode('utf-8-sig')]))
    fields = ['date', 'serial_number', 'model', 'capacity_bytes', 'failure']
    indices = [header.index(key) for key in fields]
    last = max(indices)
    counts, failed, capacities, seen = Counter(), Counter(), Counter(), set()
    for raw in handle:
        # Avoid decoding hundreds of unused SMART columns. Respect quoted CSV fields.
        parts = raw.rstrip(b'\r\n').split(b',', last + 1)
        if any(b'"' in field for field in parts[:last+1]):
            row = next(csv.reader([raw.decode()]))
            values = [row[i].strip() for i in indices]
        else:
            values = [parts[i].decode().strip() for i in indices]
        stamp, serial, model, capacity, failure = values
        identity = (model, serial)
        if stamp != day or not model or not serial or failure not in ('0','1') or identity in seen:
            raise ValueError(f'{day}: inconsistent or duplicate observation')
        seen.add(identity)
        counts[model] += 1
        failed[model] += int(failure)
        if capacity and int(capacity)>0:
            capacities[model, int(capacity)] += 1
    if not seen:
        raise ValueError(f'{day}: empty daily file')
    return counts, failed, capacities


def summarize(days, period):
    start,end = map(date.fromisoformat,bounds(period))
    expected = {(start+timedelta(days=i)).isoformat() for i in range((end-start).days+1)}
    if set(days)!=expected:
        raise ValueError('Expected exactly one observation file per day of the quarter')
    counts, failed, capacities = Counter(), Counter(), Counter()
    for daily_counts, daily_failed, daily_capacities in days.values():
        counts.update(daily_counts)
        failed.update(daily_failed)
        capacities.update(daily_capacities)
    rows = []
    for model in sorted(counts):
        sizes = [(n,size) for (name,size),n in capacities.items() if name==model]
        rows.append(dict(model=model, days=counts[model], failures=failed[model],
                         drives=days[end.isoformat()][0][model],
                         bytes=max(sizes)[1] if sizes else None))
    return rows


def read_day(args):
    path,name,day=args
    with zipfile.ZipFile(path) as archive, archive.open(name) as handle:
        return day,daily(handle,day)


def read_archive(archive, period, jobs=1):
    days = {}
    for item in archive.infolist():
        path = PurePosixPath(item.filename)
        if '__MACOSX' in path.parts or not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.csv',path.name):
            continue
        if path.stem in days:
            raise ValueError('Duplicate daily file')
        days[path.stem] = item.filename
    if jobs>1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            days=dict(pool.map(read_day,[(archive.filename,name,day) for day,name in days.items()]))
    else:
        for day,name in days.items():
            with archive.open(name) as handle:
                days[day]=daily(handle,day)
    return summarize(days,period)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('period',help='Example 2026-Q2')
    p.add_argument('zip',type=Path)
    p.add_argument('--retrieved',type=date.fromisoformat,required=True)
    p.add_argument('--jobs',type=int,default=1)
    args=p.parse_args()
    if not re.fullmatch(r'20\d\d-Q[1-4]',args.period):
        p.error('Invalid quarter')
    year,q=args.period.split('-')
    with args.zip.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    with zipfile.ZipFile(args.zip) as archive:
        rows=read_archive(archive,args.period,args.jobs)
    url=f'https://f001.backblazeb2.com/file/Backblaze-Hard-Drive-Data/data_{q}_{year}.zip'
    print(json.dumps(dict(period=args.period,retrieved=str(args.retrieved),source=url,
                          sha256=digest,rows=rows),indent=2))


if __name__=='__main__':
    main()
