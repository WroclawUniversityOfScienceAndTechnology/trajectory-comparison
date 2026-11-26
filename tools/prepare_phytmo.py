#!/usr/bin/env python3
"""Download or import the exact PHYTMO selection needed for path comparison.

Uses only Python's standard library. Original CSV bytes are checked against the
retained SHA-256 manifest and stored in a local subset ZIP, without extraction.
Small metadata travel with this script; the large dataset need not be attached.
"""
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile, ZipInfo, ZIP_DEFLATED
import argparse
import csv
import hashlib
import json
import re
import shutil
import struct
import sys
import time
import urllib.error
import urllib.request
import zlib

METADATA = Path(__file__).resolve().parent / 'phytmo'
PROJECT = Path(__file__).resolve().parents[1]
ARCHIVE = 'optical_selected.zip'


def digest_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_metadata(directory):
    directory = Path(directory)
    source = json.loads((directory / 'source.json').read_text())
    with (directory / 'download_manifest.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 356 or len({r['member'] for r in rows}) != 356:
        raise ValueError('The fixed analysis selection requires 356 distinct original files')
    index = {r['name']:r for r in json.loads((directory / 'selected_zip_inventory.json').read_text())}
    for row in rows:
        name = PurePosixPath(row['member'])
        if name.is_absolute() or '..' in name.parts or '\\' in row['member']:
            raise ValueError(f'Invalid member path: {row["member"]}')
        if not re.fullmatch(r'[ABCDE]\d\d(?:EFE|EAH|SQT)[01]_[12]_interp.csv',name.name):
            raise ValueError(f'Unexpected protocol member: {name}')
        if not re.fullmatch(r'[0-9a-f]{64}',row['sha256']):
            raise ValueError(f'Invalid checksum for {name}')
        item = index[row['member']]
        if int(row['bytes']) != item['size'] or int(row['zip_crc']) != item['crc']:
            raise ValueError(f'ZIP index and original member manifest disagree: {name}')
        if item['offset'] < 0 or item['compressed'] <= 0 or item['offset'] >= source['archive_size']:
            raise ValueError(f'Invalid source ZIP location: {name}')
    return source,rows,index


def validate_member(raw,row):
    if len(raw) != int(row['bytes']):
        raise ValueError(f'Original file size mismatch: {row["member"]}')
    if (zlib.crc32(raw) & 0xffffffff) != int(row['zip_crc']):
        raise ValueError(f'ZIP CRC mismatch: {row["member"]}')
    if hashlib.sha256(raw).hexdigest() != row['sha256']:
        raise ValueError(f'Original SHA-256 mismatch: {row["member"]}')


class RemoteArchive:
    def __init__(self,source,timeout=45,retries=5):
        self.url = source['url']
        self.size = int(source['archive_size'])
        self.timeout = timeout
        self.retries = retries

    def read_range(self,start,length):
        end = min(start+length,self.size)-1
        if start<0 or end<start:
            raise ValueError('Invalid source byte range')
        request = urllib.request.Request(self.url,headers={
            'Range':f'bytes={start}-{end}', 'Accept-Encoding':'identity',
            'User-Agent':'MedBand-path-comparison-dataset-preparation',
        })
        for attempt in range(self.retries+1):
            try:
                with urllib.request.urlopen(request,timeout=self.timeout) as response:
                    if response.status != 206:
                        raise ValueError('The server did not honour HTTP byte ranges. '
                                         'Download PHYTMO.zip from Zenodo manually and use --source-zip.')
                    expected = f'bytes {start}-{end}/{self.size}'
                    if response.headers.get('Content-Range') != expected:
                        raise ValueError('Unexpected Content-Range from the server; source archive or cached response differs. '
                                         'Use a manual download with --source-zip.')
                    raw = response.read(end-start+2)
                if len(raw) != end-start+1:
                    raise OSError('Incomplete byte-range download')
                return raw
            except (OSError,urllib.error.URLError) as error:
                code = getattr(error,'code',None)
                if code is not None and code not in {408,429,500,502,503,504}:
                    raise
                if attempt == self.retries:
                    raise OSError('Download interrupted. Rerun to resume, or download PHYTMO.zip '
                                  'manually and pass --source-zip. '+str(error)) from error
                retry_after = error.headers.get('Retry-After','') if isinstance(error,urllib.error.HTTPError) else ''
                if retry_after.isdigit() and int(retry_after)>60:
                    raise OSError(f'Zenodo requested a pause of {retry_after} seconds. Retry later; '
                                  'completed members are preserved.') from error
                delay = max(min(2**(attempt+1),30),int(retry_after) if retry_after.isdigit() else 0)
                print(f'Download retry in {delay}s: {error}',flush=True)
                time.sleep(delay)

    def member(self,item):
        # Most local headers fit this allowance. If the ZIP extra fields are
        # longer, request the missing tail explicitly rather than truncating it.
        start = int(item['offset'])
        length = int(item['compressed'])+30+len(item['name'].encode('utf-8'))+256
        block = self.read_range(start,min(length,self.size-start))
        if len(block)<30 or block[:4] != b'PK\x03\x04':
            raise ValueError(f'Invalid ZIP local header: {item["name"]}')
        flags,method = struct.unpack_from('<HH',block,6)
        if flags & 1:
            raise ValueError('Encrypted ZIP members are not supported')
        name_length,extra_length = struct.unpack_from('<HH',block,26)
        data_start = 30+name_length+extra_length
        needed = data_start+int(item['compressed'])
        if len(block)<needed:
            block += self.read_range(start+len(block),needed-len(block))
        encoding = 'utf-8' if flags & 0x800 else 'cp437'
        if block[30:30+name_length].decode(encoding) != item['name']:
            raise ValueError(f'Source ZIP filename mismatch: {item["name"]}')
        compressed = block[data_start:needed]
        if method == ZIP_DEFLATED:
            raw = zlib.decompress(compressed,-15)
        elif method == 0:
            raw = compressed
        else:
            raise ValueError(f'Unsupported ZIP compression: {method}')
        return raw


def verified_members(archive,rows,complete=False):
    expected = {r['member']:r for r in rows}
    with ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or not set(names)<=set(expected):
            raise ValueError('Subset ZIP has duplicate or unexpected members')
        if complete and set(names) != set(expected):
            raise ValueError('Subset ZIP does not contain the complete 356-file selection')
        for name in names:
            validate_member(z.read(name),expected[name])
    return set(names)


def build_subset(destination,rows,read_member):
    """Checkpoint after every verified member, without keeping a raw-file cache."""
    destination = Path(destination)
    if destination.exists():
        verified_members(destination,rows,complete=True)
        print(f'Existing {destination.name} is complete and verified.',flush=True)
        return
    pending = destination.with_suffix(destination.suffix+'.partial')
    if pending.exists():
        try:
            present = verified_members(pending,rows)
        except (BadZipFile,ValueError) as error:
            raise ValueError(f'Cannot resume {pending}: {error}. Move that partial file aside to restart.') from error
    else:
        present = set()
    print(f'Preparing {len(rows)} files; {len(present)} already verified.',flush=True)
    for index,row in enumerate(rows,1):
        if row['member'] in present:
            continue
        raw = read_member(row)
        validate_member(raw,row)
        # A closed ZIP is a valid checkpoint even after a later network failure.
        info = ZipInfo(row['member'])
        info.compress_type = ZIP_DEFLATED
        with ZipFile(pending,'a',compression=ZIP_DEFLATED,compresslevel=6) as z:
            z.writestr(info,raw,compress_type=ZIP_DEFLATED,compresslevel=6)
        print(f'Verified and saved {index}/{len(rows)}: {Path(row["member"]).name}',flush=True)
    verified_members(pending,rows,complete=True)
    pending.replace(destination)


def install_metadata(metadata,dataset,source,rows):
    for filename in ['download_manifest.csv','selected_zip_inventory.json','source.json',
                     'PROTOCOL.md','REVIEW_AMENDMENT_PROTOCOL.md','ATTRIBUTION.md','zenodo_record.json']:
        target = dataset/filename
        if (metadata/filename).resolve() != target.resolve():
            shutil.copyfile(metadata/filename,target)
    manifest = dict(archive=ARCHIVE,sha256=digest_file(dataset/ARCHIVE),files=len(rows),
                    uncompressed_bytes=sum(int(r['bytes']) for r in rows),
                    source_doi=source['doi'],source_url=source['url'],
                    note='Locally prepared subset; original selected CSV bytes are unchanged. '
                         'This archive checksum is distinct from the original complete Zenodo ZIP.')
    (dataset/'archive_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset-dir',type=Path,default=PROJECT.parent/'PHYTMO',
                        help='Output directory (default: PHYTMO alongside trajectory-comparison).')
    parser.add_argument('--metadata-dir',type=Path,default=METADATA,
                        help='Small manifests and protocols (default: tools/phytmo).')
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--source-zip',type=Path,help='Import a manually downloaded complete PHYTMO.zip (or an existing subset ZIP).')
    inputs.add_argument('--source-dir',type=Path,help='Import original files from a directory containing optical interp/.')
    parser.add_argument('--plan',action='store_true',help='Show selection, download source and destination without downloading.')
    parser.add_argument('--verify-only',action='store_true',help='Verify an existing local subset without downloading or changing it.')
    parser.add_argument('--timeout',type=int,default=45,help='HTTP request timeout in seconds (default: 45).')
    parser.add_argument('--retries',type=int,default=5,help='Transient HTTP retries per range (default: 5).')
    args = parser.parse_args(argv)
    if args.timeout<=0 or args.retries<0:
        parser.error('--timeout must be positive and --retries nonnegative')
    metadata,dataset = args.metadata_dir.expanduser().resolve(),args.dataset_dir.expanduser().resolve()
    try:
        source,rows,index = read_metadata(metadata)
        if args.plan:
            print(json.dumps(dict(source=source['record_url'],download_url=source['url'],
                selected_files=len(rows),source_archive_bytes=source['archive_size'],
                selected_remote_compressed_bytes=sum(r['compressed'] for r in index.values()),
                selected_uncompressed_bytes=sum(int(r['bytes']) for r in rows),
                dataset_dir=str(dataset),archive=str(dataset/ARCHIVE)),indent=2))
            return 0
        if args.verify_only:
            verified_members(dataset/ARCHIVE,rows,complete=True)
            archive_record = json.loads((dataset/'archive_manifest.json').read_text())
            if digest_file(dataset/ARCHIVE) != archive_record['sha256']:
                raise ValueError('Local subset archive checksum mismatch')
            print(f'Verified all {len(rows)} original files and the local archive checksum.')
            return 0
        dataset.mkdir(parents=True,exist_ok=True)
        destination = dataset/ARCHIVE
        if args.source_zip:
            with ZipFile(args.source_zip.expanduser()) as archive:
                build_subset(destination,rows,lambda row:archive.read(row['member']))
        elif args.source_dir:
            root = args.source_dir.expanduser().resolve()
            build_subset(destination,rows,lambda row:(root/row['member']).read_bytes())
        else:
            remote = RemoteArchive(source,args.timeout,args.retries)
            build_subset(destination,rows,lambda row:remote.member(index[row['member']]))
        install_metadata(metadata,dataset,source,rows)
        print(f'Dataset ready: {dataset}\nOriginal files: {len(rows)}\n'
              f'Analyse with: poetry run trajectory-comparison phytmo analyse --dataset-dir "{dataset}"')
        return 0
    except (OSError,ValueError,KeyError,BadZipFile,zlib.error,UnicodeError) as error:
        parser.exit(2,f'PHYTMO preparation failed: {error}\n')


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('\nPreparation interrupted. Rerun the same command to resume completed members.',file=sys.stderr)
        raise SystemExit(130)
