"""The definition of the seed."""
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin

from datoso.seed import (
    DatInfo,
    DownloadError,
    FetchContext,
    NameContext,
    NameParts,
    SeedDefinition,
    SeedFetchError,
    SeedOption,
    SeedSettings,
    Source,
    last_group,
    remove_extra_spaces,
)

from datoso_seed_pleasuredome import __description__, __version__

SITE = 'https://pleasuredome.github.io/pleasuredome'
SETS = {  # its name in the settings: (folder, page)
    'mame': ('MAME', 'mame'),
    'mame_reference': ('Reference', 'mame/mame-reference-sets'),
    'hbmame': ('HBMAME', 'nonmame/hbmame'),
    'fruitmachines': ('FruitMachines', 'nonmame/fruitmachines'),
    'demul': ('Demul', 'nonmame/demul'),
    'fbneo': ('FinalBurnNeo', 'nonmame/fbneo'),
    'kawaks': ('Kawaks', 'nonmame/kawaks'),
    'pinball': ('Pinball', 'nonmame/pinball'),
    'pinmame': ('PinMAME', 'nonmame/pinmame'),
    'raine': ('Raine', 'nonmame/raine'),
}
DEFAULT_SETS = 'mame,hbmame,fruitmachines'
ALL = 'all'
FOLDERS = 'folders'  # sub-folder of a set with its zips of many DATs, each one a folder DAT

VERSION = re.compile(r'0\.\d+(?:\.\d+)*')
PLACEHOLDER = re.compile(r'^-insert .*-$')  # template values of dir2dat
DEMUL_VERSION = re.compile(r'(\d+\.\d+)_(\d{2})(\d{2})(\d{2})')
FRUIT_DATE = re.compile(r'\s*\((\d{8})\)$')
PINBALLS = ('Future Pinball', 'Visual Pinball')
REFERENCE = re.compile(r'MAME (0\.\w+) (.+)')
REFERENCES = ('0.37b5', '0.78', '0.94', '0.106', '0.139', '0.160', '0.174')  # only to import DATs
FBNEO = 'FinalBurn Neo - '
FBNEO_NAMES = {  # the files of the debug build, whose headers only have this short name: the names of the release
    'arcade': 'Arcade Games', 'astrocade': 'Astrocade Home Computer Games', 'channelf': 'Fairchild Channel F Games',
    'coleco': 'ColecoVision Games', 'fds': 'FDS Games', 'gamegear': 'Game Gear Games', 'gba': 'GBA Games',
    'megadrive': 'Megadrive Games', 'msx': 'MSX 1 Games', 'nes': 'NES Games', 'ngp': 'Neo Geo Pocket Games',
    'pce': 'PC-Engine Games', 'sg1000': 'Sega SG-1000 Games', 'sgx': 'SuprGrafx Games', 'sms': 'Master System Games',
    'snes': 'SNES Games', 'spectrum': 'ZX Spectrum Games', 'tg16': 'TurboGrafx 16 Games',
}
FRUIT_KINDS = ('Layouts', 'MPU5 Hexfiles', 'Snapshots', 'Rollback', 'SWP Machine Roms')


def file_version(text: str) -> str | None:
    """Return the last MAME version in a file name."""
    return next(reversed(VERSION.findall(text)), None)


def name_as(company: str) -> Callable[[DatInfo, NameContext], NameParts]:
    """Return the namer of a set whose DATs go into ``Arcade/<company>/<name without the version>``."""
    def name(dat: DatInfo, _ctx: NameContext) -> NameParts:
        file, header = dat.file.name, {key: value for key, value in dat.header.items()
                                       if not PLACEHOLDER.match(str(value))}
        version, date = header.get('version') or file_version(file), header.get('date')
        if company == 'Demul':
            found = DEMUL_VERSION.search(file)
            version, date = (found[0], '20{}-{}-{}'.format(*found.groups()[1:])) if found else (version, None)
        title, update = dat.name or '', 'Update' in file
        if not update and version:
            title = remove_extra_spaces(title.replace(version, ''))
        if 'dir2dat' in file and 'dir2dat' not in title:
            title = f'{title} (dir2dat)'
        return NameParts(company=company, system=title, system_type='Arcade', suffixes=('Update',) if update else (),
                         name=title, version=version, date=date)
    return name


def name_folder_as(system: str) -> Callable[[DatInfo, NameContext], NameParts]:
    """Return the namer of a set's folder DATs (software lists, EXTRAs): ``Arcade/<system>/<folder>``."""
    def name(dat: DatInfo, _ctx: NameContext) -> NameParts:
        version, title, update = file_version(dat.name or ''), dat.name or '', 'Update' in (dat.name or '')
        if not update and version:
            title = remove_extra_spaces(title.replace(version, ''))
        return NameParts(system=system, system_type='Arcade', suffixes=('Update',) if update else (),
                         name=title, version=version)
    return name


def name_reference(dat: DatInfo, _ctx: NameContext) -> NameParts:
    """Name a DAT of an old MAME version after its file: every version has its own DATs, and none replaces another."""
    file = dat.file.stem
    found = REFERENCE.fullmatch(file)
    system, kind = (f'MAME {found[1]}', found[2]) if found else (file.removeprefix('MAME Reference Sets '), None)
    return NameParts(company='MAME Reference Sets', system=system, system_type='Arcade',
                     suffixes=(kind,) if kind else (), name=file, version=found[1] if found else None)


def name_pinball(dat: DatInfo, _ctx: NameContext) -> NameParts:
    """Name a pinball DAT: ``Pinball/<program>/<name without the date>``."""
    title = (dat.name or '').split('(')[0].strip()
    return NameParts(system=next((one for one in PINBALLS if one in title), 'Pinball'), system_type='Pinball',
                     suffixes=(title,), name=title, date=dat.header.get('date'))


def name_fbneo(dat: DatInfo, _ctx: NameContext) -> NameParts:
    """Name an FBNeo DAT, in the same place as the seed fbneo: the file has FBNeo's short name of the system."""
    name = FBNEO + FBNEO_NAMES[dat.name] if dat.name in FBNEO_NAMES else dat.name
    return NameParts(prefix='Emulators', company='FinalBurnNeo/roms', system=dat.file.stem, name=name,
                     version=dat.header.get('version'))


def name_fruit(dat: DatInfo, _ctx: NameContext) -> NameParts:
    """Name a Fruit Machines DAT after its file (the headers only say ``Amber``, ``MFME``…)."""
    file = dat.file.stem
    kind = next((one for one in FRUIT_KINDS if one in file), 'Roms')
    if kind == 'Rollback':
        kind = next((f'Rollback/{year}' for year in ('2009', '2018') if year in file), kind)
    date = FRUIT_DATE.search(file)
    return NameParts(company='Fruit', system='FruitMachines', system_type='Arcade', suffixes=(kind,),
                     name=FRUIT_DATE.sub('', file), date=date[1] if date else last_group(file))


class _Links(HTMLParser):
    """Collects the links to zips of a page."""

    def __init__(self, page: str) -> None:
        super().__init__()
        self.page, self.links = page, []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Take the link of an ``<a>``."""
        href = dict(attrs).get('href') or ''
        if tag == 'a' and href.endswith('.zip'):
            self.links.append(urljoin(self.page, href).replace(' ', '%20'))


def file_name(link: str) -> str:
    """Return the file name of a link."""
    return unquote(link.rsplit('/', 1)[-1])


def wanted(one: str, name: str, *, debug: bool) -> bool:
    """Whether a zip of a set is downloaded."""
    if one == 'demul':
        return 'dir2dat' not in name
    if one == 'mame_reference':  # the others are the raw output of the emulators
        return name.startswith('MAME ')
    if one == 'fbneo':  # the others are the emulator
        return name.endswith('ROMs (split).zip') and ('debug' in name) == debug
    return True


def fetch(ctx: FetchContext) -> None:
    """Download the zips of the selected sets."""
    names = [one.strip() for one in (ctx.settings.get('download') or DEFAULT_SETS).split(',')]
    if unknown := [one for one in names if one and one not in (*SETS, ALL)]:
        ctx.log.warning('There is no set %s', ', '.join(unknown))
    sets = chosen(ctx.settings)
    if not sets:
        msg = f'PLEASUREDOME.download has none of the sets: {", ".join(SETS)}'
        raise SeedFetchError(msg)
    for one in sets:
        folder, _ = SETS[one]
        ctx.covered(folder)
        try:
            _fetch_set(ctx, one)
        except (DownloadError, SeedFetchError) as exc:
            ctx.failed(folder, exc)


def _fetch_set(ctx: FetchContext, one: str) -> None:
    folder, path = SETS[one]
    page = _Links(f'{SITE}/{path}/index.html')
    page.feed(ctx.read(page.page).decode('utf-8', 'replace'))
    debug = (ctx.settings.get('fbneo_set') or 'release') == 'debug'
    links = [link for link in dict.fromkeys(page.links) if wanted(one, file_name(link), debug=debug)]
    if not links:
        msg = f'{page.page} has no link to download'
        raise SeedFetchError(msg)

    def download(link: str) -> Path | DownloadError:
        try:
            return ctx.download(link, group=folder)
        except DownloadError as exc:
            return exc
    with ThreadPoolExecutor(max_workers=ctx.workers) as pool:
        files = list(pool.map(download, links))
    errors = [file for file in files if isinstance(file, DownloadError)]
    good = [file for file in files if not isinstance(file, DownloadError)]
    if not errors and ctx.unchanged(good, folder):
        return
    for file in good:
        try:
            ctx.extract(file, f'{folder}/{FOLDERS}/{file.stem}' if _is_folder(one, file.name) else folder)
        except SeedFetchError as exc:
            errors.append(exc)
    if len(errors) == len(files):
        raise errors[0]
    for error in errors:
        ctx.failed(folder, error, keep_new=True)


def _is_folder(one: str, file: str) -> bool:
    return one in ('mame', 'hbmame') and (('Software List' in file and 'dir2dat' not in file) or 'EXTRA' in file)


SOURCES = (
    Source('MAME', name_as('MAME')),
    Source(f'MAME/{FOLDERS}', name_folder_as('MAME'), kind='folder'),
    Source('Reference', name_reference),
    Source('HBMAME', name_as('HBMAME')),
    Source(f'HBMAME/{FOLDERS}', name_folder_as('HBMAME'), kind='folder'),
    Source('FruitMachines', name_fruit),
    Source('Demul', name_as('Demul')),
    Source('FinalBurnNeo', name_fbneo),
    Source('Kawaks', name_as('Kawaks')),
    Source('Pinball', name_pinball),
    Source('PinMAME', name_as('PinMAME')),
    Source('Raine', name_as('Raine')),
)


def chosen(settings: SeedSettings) -> list[str]:
    """Return the sets of ``PLEASUREDOME.download``."""
    names = {one.strip() for one in (settings.get('download') or DEFAULT_SETS).split(',')}
    return [one for one in SETS if one in names or ALL in names]


def sources(settings: SeedSettings) -> tuple[Source, ...]:
    """Return the sources; the sets that the user did not choose are not processed."""
    folders = {SETS[one][0] for one in chosen(settings)}
    return tuple(replace(source, process=source.folder.split('/')[0] in folders) for source in SOURCES)


def _rule(name: str, source: str, *conditions: tuple[str, str, str], priority: int = 50) -> dict:
    return {'name': name, 'priority': priority, 'source': source,
            'rules': [{'key': key, 'operator': operator, 'value': value} for key, operator, value in conditions]}


SEED = SeedDefinition(
    name='pleasuredome', prefix='pleasuredome', description=__description__, version=__version__,
    fetch=fetch,
    sources=sources,
    rules=(
        _rule('PinMAME', 'PinMAME', ('name', 'starts_with', 'PinMAME'), ('author', 'eq', 'Pleasuredome'), priority=70),
        _rule('HBMAME', 'HBMAME', ('name', 'contains', 'HBMAME'), priority=70),
        _rule('MAME', 'MAME', ('name', 'starts_with', 'MAME ')),
        _rule('MAME Reference Sets', 'Reference', ('name', 'starts_with', 'MAME Reference Sets'), priority=70),
        *(_rule(f'MAME {version}', 'Reference', ('name', 'starts_with', 'MAME '), ('version', 'eq', version),
                priority=70) for version in REFERENCES),
        _rule('Demul', 'Demul', ('name', 'starts_with', 'Demul ')),
        *(_rule(one, one, ('name', 'starts_with', f'{one} '), ('author', 'eq', 'Pleasuredome'))
          for one in ('Kawaks', 'Raine')),
        *(_rule(text, 'FruitMachines', ('name', 'contains', text))
          for text in ('Fruit Machine', 'FruitMachine', 'SWP Machine')),
        *(_rule(text, 'Pinball', ('name', 'starts_with', text), priority=70) for text in PINBALLS),
    ),
    options=(
        SeedOption('-do', '--download', kind=list, choices=(*SETS, ALL), config='download',
                   help='Sets to download and process'),
        SeedOption('--fbneo-set', choices=('release', 'debug'), config='fbneo_set',
                   help='FBNeo DATs to download with -do fbneo: the release or the (newer) debug build'),
    ),
    backup='files',
)
