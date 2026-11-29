"""Fetch and download DAT files."""
import json
import logging
import os
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from enum import Enum
from html.parser import HTMLParser
from pathlib import Path
from typing import ClassVar
from urllib.parse import unquote, urljoin

import dateutil.parser
from datoso.configuration import config
from datoso.configuration.folder_helper import Folders
from datoso.helpers.download import DownloadProgress, downloader
from datoso.helpers.file_utils import move_path

from datoso_seed_pleasuredome import __prefix__

logger = logging.getLogger(__name__)

# ruff: noqa: ERA001

# TODO(laromicas): Auto add sets from the website https://pleasuredome.github.io/pleasuredome/nonmame/index.html

MAME_URL = 'https://pleasuredome.github.io/pleasuredome/mame/index.html'

class MyHTMLParser(HTMLParser):
    """A custom HTML parser for parsing Pleasuredome HTML."""

    dats: list = None
    rootpath = None

    def handle_starttag(self, tag: str, attrs: list) -> None:
        """Handle the start tag of an HTML element, capture the zip hrefs."""
        if self.dats is None:
            self.dats = []
        if tag == 'a':
            taga = dict(attrs)
            if 'href' in taga:
                href = taga['href']
                if href.endswith('.zip'):
                    self.dats.append(urljoin(self.rootpath, href).replace(' ', '%20'))


def link_name(link: str) -> str:
    """File name of a download link, unquoted."""
    return unquote(Path(link).name)


def fbneo_links(link: str) -> bool:
    """Keep the 'ROMs (split)' DATs of the configured FBNeo set (PLEASUREDOME.fbneo_set: release or debug)."""
    name = link_name(link)
    debug = (config.get('PLEASUREDOME', 'fbneo_set') or 'release') == 'debug'
    return name.endswith('ROMs (split).zip') and ('debug' in name) == debug  # 'debug.zip' is the emulator itself


def no_dir2dat(link: str) -> bool:
    """Skip dir2dat DATs."""
    return 'dir2dat' not in link_name(link)


class PDSET(Enum):
    """Pleasuredome DAT Enum."""

    MAME: ClassVar = {
            'url': 'https://pleasuredome.github.io/pleasuredome/mame/index.html',
            'configVar': 'mame',
            'actions': [
                'extract_mame_dats',
            ],
        }
    Reference: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/mame/mame-reference-sets/index.html',
        'configVar': 'mame_reference',
    }
    HBMAME: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/hbmame/index.html',
        'configVar': 'hbmame',
        'actions': [
            'extract_mame_dats',
        ],
    }
    FruitMachines: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/fruitmachines/index.html',
        'configVar': 'fruitmachines',
        'actions': [
            'write_metadata_fruit',
            'extract_fruit_dats',
        ],
    }
    Demul: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/demul/index.html',
        'configVar': 'demul',
        'links': no_dir2dat,
        'actions': [
            'extract_fruit_dats',
        ],
    }
    FinalBurnNeo: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/fbneo/index.html',
        'configVar': 'fbneo',
        'links': fbneo_links,
        'actions': [
            'extract_fruit_dats',
        ],
    }
    Kawaks: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/kawaks/index.html',
        'configVar': 'kawaks',
        'actions': [
            'extract_fruit_dats',
        ],
    }
    Pinball: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/pinball/index.html',
        'configVar': 'pinball',
        'actions': [
            'extract_mame_dats',
        ],
    }
    PinMAME: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/pinmame/index.html',
        'configVar': 'pinmame',
        'actions': [
            'extract_fruit_dats',
        ],
    }
    Raine: ClassVar = {
        'url': 'https://pleasuredome.github.io/pleasuredome/nonmame/raine/index.html',
        'configVar': 'raine',
        'actions': [
            'extract_fruit_dats',
        ],
    }

class PleasureDomeHelper:
    """Helper class for Pleasuredome."""

    def __init__(self, folder_helper: Folders) -> None:
        """Initialize PleasureDomeHelper."""
        self.folder_helper = folder_helper

    def get_dat_links(self, name: str, mame_url: str) -> list:
        """Get DAT links from Pleasuredome."""
        logger.info('Fetching %s DAT files', name)
        if not mame_url.startswith(('http', 'https')):
            msg = 'Invalid URL'
            raise ValueError(msg)
        red = urllib.request.urlopen(mame_url) # noqa: S310
        pleasurehtml = red.read()

        parser = MyHTMLParser()
        parser.dats = []
        parser.rootpath = mame_url
        parser.folder_helper = self.folder_helper
        parser.feed(str(pleasurehtml))
        return parser.dats

    def download_dat(self, href: str, folder: str, progress: DownloadProgress) -> None:
        """Download a DAT file."""
        filename = Path(href).name.replace('%20', ' ')
        downloader(url=href, destination=self.folder_helper.dats / folder / filename, progress=progress)

    def extract_date(self, filename: str) -> datetime:
        """Extract date from filename."""
        datetext = Path(filename).stem.replace('%20', ' ').split('-')[1]
        return dateutil.parser.parse(datetext)

    def write_metadata_fruit(self, name: str, files: list) -> None:
        """Write metadata for FruitMachines."""
        path = self.folder_helper.dats / name
        for file in files:
            if 'FruitMachines' in file and file.endswith('.zip'):
                date = self.extract_date(file)
            with open(path / 'metadata.txt', 'w', encoding='utf-8') as f:
                metadata = {
                    'name': 'FruitMachines',
                    'date': date.strftime('%Y-%m-%d'),
                    'zipfile': file,
                    # 'folder': Path(file).stem,
                    'folder': 'FruitMachines',
                }
                json.dump(metadata, f, indent=4)

    def backup_file(self, path: str, file: str) -> None:
        """Backup a file."""
        path.mkdir(parents=True, exist_ok=True)
        move_path(file, path)

    def extract_fruit_dats(self, name: str, files: str) -> None:
        """Extract FruitMachines DATs."""
        path = self.folder_helper.dats / name
        for file in files:
            filepath = path / file
            with zipfile.ZipFile(filepath, 'r') as zip_ref:
                zip_ref.extractall(path)
            # filepath.unlink()
            self.backup_file(self.folder_helper.backup /name, filepath)

    def extract_mame_dats(self, name: str, files: list) -> None:
        """Extract MAME DATs."""
        path = self.folder_helper.dats / name
        for file in files:
            filepath = path / file
            filename = str(filepath)
            if ('Software List' in filename and 'dir2dat' not in filename) \
                or 'EXTRA' in filename:
                new_path = path / filepath.stem
                new_path.mkdir(parents=True, exist_ok=True)
                try:
                    with zipfile.ZipFile(filepath, 'r') as zip_ref:
                        zip_ref.extractall(new_path)
                    # filepath.unlink()
                    self.backup_file(self.folder_helper.backup /name, filepath)
                except zipfile.BadZipFile:
                    logger.exception('Error extracting %s', filename)
            else:
                try:
                    with zipfile.ZipFile(filepath, 'r') as zip_ref:
                        zip_ref.extractall(path)
                    # filepath.unlink()
                    self.backup_file(self.folder_helper.backup /name, filepath)
                except zipfile.BadZipFile:
                    logger.exception('Error extracting %s', filename)

    def download_dats(self) -> None:
        """Download DAT files."""
        sets_to_download = selected_sets()
        for pdset in PDSET:
            if pdset.value['configVar'] not in sets_to_download:
                continue
            name = pdset.name
            url = pdset.value['url']
            keep = pdset.value.get('links')
            links = [link for link in self.get_dat_links(name, url) if keep is None or keep(link)]

            logger.info('Downloading %s DAT files', name)
            with DownloadProgress(total=len(links), description=f'{name}: {len(links)} DAT file(s)') as progress, \
                    ThreadPoolExecutor(max_workers=10) as executor:
                futures = [
                    executor.submit(self.download_dat, href, name, progress) for href in links
                ]
                for future in futures:
                    future.result()

            path = self.folder_helper.dats / name
            files = os.listdir(path)
            for action in pdset.value.get('actions', []):
                func = getattr(self, action)
                func(name, files)


def selected_sets() -> list[str]:
    """The sets in PLEASUREDOME.download (their configVar names, e.g. 'fbneo')."""
    value = config.get('PLEASUREDOME', 'download') or 'mame,hbmame,fruitmachines'
    return [item.strip() for item in value.split(',') if item.strip()]


def fetch() -> None:
    """Fetch and download DAT files."""
    folder_helper = Folders(seed=__prefix__, extras=[x.name for x in PDSET])
    folder_helper.clean_dats()
    folder_helper.create_all()
    pleasure_dome = PleasureDomeHelper(folder_helper)
    pleasure_dome.download_dats()
